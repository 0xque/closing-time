"""Retain source GLB data and omit only the reviewed, covered triangles."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models"
EXPECTED = {
    "shell": "0dce8855ec56fa6d7afb88e64adc58f8ef5e62af8bcd4367cea8655dcb54cbcb",
    "cooler_aisle": "3c2a8d679434ea0c63e31b714029c06c3cb1478b9321d6b66e938a36b216efd9",
}


def read_glb(raw):
    magic, version, length, json_size, json_type = struct.unpack_from("<4s4I", raw)
    bin_size, bin_type = struct.unpack_from("<2I", raw, 20 + json_size)
    assert (magic, version, length, json_type, bin_type) == (
        b"glTF", 2, len(raw), 0x4E4F534A, 0x004E4942
    )
    assert 28 + json_size + bin_size == length
    return json.loads(raw[20:20 + json_size]), bytearray(raw[28 + json_size:])


def write_glb(doc, binary):
    data = json.dumps(doc, separators=(",", ":")).encode()
    data += b" " * (-len(data) % 4)
    return (
        struct.pack("<4s4I", b"glTF", 2, 28 + len(data) + len(binary), len(data), 0x4E4F534A)
        + data + struct.pack("<2I", len(binary), 0x004E4942) + binary
    )


def accessor(doc, index):
    item = doc["accessors"][index]
    view = doc["bufferViews"][item["bufferView"]]
    assert view["buffer"] == 0 and "sparse" not in item
    offset = view.get("byteOffset", 0) + item.get("byteOffset", 0)
    code = {5123: "H", 5125: "I", 5126: "f"}[item["componentType"]]
    record = struct.Struct("<" + code * {"SCALAR": 1, "VEC3": 3}[item["type"]])
    return item, offset, view.get("byteStride", record.size), record


def values(doc, binary, index):
    item, start, stride, record = accessor(doc, index)
    return [record.unpack_from(binary, start + i * stride) for i in range(item["count"])]


def triangles(doc, binary, primitive):
    positions = values(doc, binary, primitive["attributes"]["POSITION"])
    normals = values(doc, binary, primitive["attributes"]["NORMAL"])
    indices = [value for value, in values(doc, binary, primitive["indices"])]
    assert len(indices) % 3 == 0
    return [(tuple(positions[i] for i in ids), tuple(normals[i] for i in ids))
            for ids in zip(indices[::3], indices[1::3], indices[2::3])]


def on_plane(triangle, axis, plane, sign):
    points, normals = triangle
    return (all(abs(p[axis] - plane) < 0.00001 for p in points)
            and all(n[axis] * sign > 0.999 for n in normals))


def omit(doc, binary, primitive, removed):
    index = primitive["indices"]
    item, start, stride, record = accessor(doc, index)
    assert stride == record.size and item["count"] % 3 == 0
    assert sum(p["indices"] == index for mesh in doc["meshes"] for p in mesh["primitives"]) == 1
    original = values(doc, binary, index)
    kept = [value for i, value in enumerate(original) if i // 3 not in removed]
    assert len(original) - len(kept) == 3 * len(removed)
    for i, value in enumerate(kept):
        record.pack_into(binary, start + i * stride, *value)
    item["count"] = len(kept)
    for key, operation in (("min", min), ("max", max)):
        if key in item:
            item[key] = list(operation(kept))
    assert values(doc, binary, index) == kept
    return len(original) // 3, len(kept) // 3


def mask_shell(doc, binary):
    rows = json.loads(Path(__file__).with_name("interior_selection.json").read_text())
    assert len(doc["meshes"]) == 1
    for primitive in doc["meshes"][0]["primitives"]:
        name = doc["materials"][primitive["material"]]["name"]
        if name not in ("plaster", "brick"):
            continue
        faces = triangles(doc, binary, primitive)
        removed = set()
        for row in rows:
            if row["surface"] != name:
                continue
            axis = "xyz".index(row["axis"])
            for ordinal in row["triangle_ordinals"]:
                assert ordinal not in removed
                assert on_plane(faces[ordinal], axis, row["plane"], row["normal_sign"])
                removed.add(ordinal)
        counts = omit(doc, binary, primitive, removed)
        assert counts == {"plaster": (204, 114), "brick": (36, 30)}[name]
        print(f"Shell {name}: {counts[0]} → {counts[1]} triangles")


def mask_cooler(doc, binary):
    node, = (node for node in doc["nodes"] if node["name"] == "AisleSurround")
    assert node["mesh"] == 4 and not {"translation", "rotation", "scale", "matrix"} & node.keys()
    primitive, = doc["meshes"][4]["primitives"]
    faces = triangles(doc, binary, primitive)
    removed = set()
    # Source bounds fall strictly inside the sales floor and rear wall mounts.
    for name, axis, plane, bounds, count in [
        ("floor", 1, 0.004, ((-9, 3.5), (-6, 6)), 176),
        ("plaster", 2, -5.873, ((-9, 3.5), (0, 3.2)), 44),
        ("brick", 2, -5.871, ((-9, 3.5), (0, 3.2)), 66),
    ]:
        projected_axes = [dimension for dimension in range(3) if dimension != axis]
        covered = {
            i for i, face in enumerate(faces) if on_plane(face, axis, plane, 1)
            and all(low < point[dim] < high for point in face[0]
                    for dim, (low, high) in zip(projected_axes, bounds))
        }
        assert len(covered) == count and not removed & covered
        removed.update(covered)
        print(f"Cooler {name}: omit {len(covered)} triangles")
    assert omit(doc, binary, primitive, removed) == (434, 148)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path, help="Directory containing the unmasked source GLBs")
    parser.add_argument("--write", action="store_true", help="Write the masked GLBs instead of comparing")
    args = parser.parse_args()
    for name, mask in [("shell", mask_shell), ("cooler_aisle", mask_cooler)]:
        source = (args.originals / f"{name}.glb").read_bytes()
        assert hashlib.sha256(source).hexdigest() == EXPECTED[name], f"Unexpected original: {name}"
        doc, binary = read_glb(source)
        mask(doc, binary)
        result = write_glb(doc, binary)
        target = MODELS / f"{name}.glb"
        if args.write:
            target.write_bytes(result)
        else:
            assert target.read_bytes() == result, f"Generated bytes differ: {target}"
        print(f"{target.name} {hashlib.sha256(result).hexdigest()}")


if __name__ == "__main__":
    main()
