"""Re-face the shell's interior wall rectangles. Run separately from the exterior kit."""
import json
import struct
import sys
from collections import defaultdict
from itertools import pairwise
from pathlib import Path

sys.dont_write_bytecode = True
import numpy as np
from PIL import Image, ImageDraw

from generate import OUT, ROOT, mesh
from paint import field, surface

# Coordinates are in shell mesh space. Translation is solely in Y.
# The short Z-normal partition returns are door jambs. Exterior returns retain plaster.
PLANES = {
    "plaster": {
        (0, 1): [-8.89, 3.565, 5.06], (0, -1): [8.89, 3.435, 4.94],
        (2, 1): [-5.89, -5.1, -.65, -3.7, .6, -2.475, -.7, 5.1, -3.675, -2.385],
        (2, -1): [5.875, -3.95, .6, -4.9, -.6, -3.725, -2.4, -4.925, -2.515],
    },
    "brick": {(2, -1): [5.875, 5.9]},
}


def read_faces():
    raw = (ROOT / "assets/models/shell.glb").read_bytes()
    length = struct.unpack_from("<I", raw, 12)[0]
    doc = json.loads(raw[20:20 + length])
    buffer = raw[28 + length:]
    node, = doc["nodes"]
    assert set(node) == {"name", "mesh", "translation"}
    tx, ty, tz = node["translation"]
    assert (tx, tz) == (0, 0)

    def read(index):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        form = {5123: "H", 5125: "I", 5126: "f"}[a["componentType"]]
        record = struct.Struct("<" + form * {"SCALAR": 1, "VEC3": 3}[a["type"]])
        offset = v.get("byteOffset", 0) + a.get("byteOffset", 0)
        stride = v.get("byteStride", record.size)
        return [record.unpack_from(buffer, offset + i * stride) for i in range(a["count"])]

    planes = defaultdict(list)
    manifest = defaultdict(list)
    for p in doc["meshes"][node["mesh"]]["primitives"]:
        material = doc["materials"][p["material"]]["name"]
        if material not in PLANES:
            continue
        normals = read(p["attributes"]["NORMAL"])
        points = read(p["attributes"]["POSITION"])
        ids = read(p["indices"])
        rects = defaultdict(list)
        for i in range(0, len(ids), 3):
            tri = [j[0] for j in ids[i:i + 3]]
            n = normals[tri[0]]
            axis = max(range(3), key=lambda k: abs(n[k]))
            sign = round(n[axis])
            plane = round(points[tri[0]][axis], 3)
            if plane not in PLANES[material].get((axis, sign), []):
                continue
            uv = [(round(points[j][2-axis], 3), round(points[j][1] + ty, 3)) for j in tri]
            us, vs = zip(*uv)
            rects[(axis, sign, plane, min(us), max(us), min(vs), max(vs))].append(set(uv))
            manifest[(material, axis, sign, plane)].append(i // 3)
        for (axis, sign, plane, u0, u1, y0, y1), tris in rects.items():
            assert len(tris) == 2 and len(tris[0] | tris[1]) == 4
            planes[axis, sign, plane].append((u0, u1, y0, y1))
    return planes, manifest


def paint_materials():
    # Eight block courses, four blocks across. The grout and its broken edge
    # share a 1.6 m repeat. All noise fields wrap across the image edges.
    rng = np.random.default_rng(1987)
    y, x = np.indices((256, 256))
    row = y // 32
    offset = x + row % 2 * 32
    unit = rng.uniform(-4, 4, (8, 4))[row, offset // 64 % 4]
    grit = field(rng, 20) * 2.4 + field(rng, 76) * 2.6 + rng.normal(0, 1.7, x.shape)
    joint = (y % 32 == 0) | (offset % 64 == 0)
    lip = (y % 32 == 31) | (offset % 64 == 63)
    inset = (y % 32 == 1) | (offset % 64 == 1)
    tone = unit + grit + lip * 3.5 - inset * 5
    tone -= (rng.random(x.shape) < .035) * rng.uniform(4, 13, x.shape)
    tone[joint] = -21 + grit[joint] * .72
    surface((174, 159, 135), tone).save(OUT / "putty_block.png")

    # Trim sheet at 320 texels per metre. Six rows of salt-glazed tile occupy its
    # first 192 pixels. The last rows are separate clean and rubbed base trims.
    row = y // 32
    offset = x + row % 2 * 32
    unit = rng.uniform(-4, 4, (8, 4))[row, offset // 64 % 4]
    grain = field(rng, 31) * 2.2 + rng.normal(0, 1.3, x.shape)
    tile = np.array(surface((135, 92, 71), unit + grain))
    joint = (offset % 64 == 0) | (y % 32 == 0)
    tile[joint] = np.array(surface((101, 86, 73), grain * .7))[joint]
    tile[((offset % 64 == 1) | (y % 32 == 1)) & ~joint] -= 6
    tile[((offset % 64 == 63) | (y % 32 == 63)) & ~joint] += 4
    for start in (192, 224):
        height = np.arange(32)
        edge = np.interp(height, [0, 2, 4, 7, 26, 30, 31], [-13, 11, 7, 0, -1, -6, -12])
        tile[start:start + 32] = np.array(surface((82, 76, 65), grain + field(rng, 9)))[:32] + edge[:, None, None]
    trim = Image.fromarray(tile)
    pen = ImageDraw.Draw(trim)
    for _ in range(20):
        u = int(rng.integers(24, 225))
        v = int(rng.integers(230, 248))
        pen.line((u, v, u + int(rng.integers(2, 9)), v - int(rng.integers(0, 3))),
                 fill=(100, 93, 79))
    trim.save(OUT / "service_tile_trim.png")


def zone(x, z):
    if x < 3.5:
        return "sales"
    if x > 5 and z < -2.45:
        return "office"
    return "service"


def build():
    planes, manifest = read_faces()
    models = [mesh.Mesh(name, i) for i, name in enumerate(("Putty block", "Oxide tile", "Service base"))]
    mesh.REGIONS = {"full": (0, 0, 256, 256)}
    for (axis, sign, plane), rectangles in sorted(planes.items()):
        # Unite coplanar room walls and lintels, including the brick/header
        # overlap above the staff frontage. Drop end caps enclosed by neighbours.
        opposite = planes.get((axis, -sign, plane), [])
        bounds = rectangles + opposite
        us = {a for r in bounds for a in r[:2]}
        ys = {a for r in bounds for a in r[2:]}
        wear = []
        if axis == 0 and plane == 4.94:
            wear = [(-3.725, -3.45), (2.58, 3.0)]
        us.update(a for span in wear for a in span)
        us.update([-2.45] if axis == 0 else [3.5, 5])
        ys.update([.1, .2, .4, .6, .8])


        def covered(ranges, u, y):
            return any(lo < u < hi and bot < y < top for lo, hi, bot, top in ranges)

        # First join vertical cells that share a continuous UV mapping, then
        # extend each run horizontally across matching spans.
        spans = defaultdict(list)
        for a, b in pairwise(sorted(us)):
            u = (a + b) / 2
            x, z = (plane, u) if axis == 0 else (u, plane)
            room = zone(x, z)
            top = {"sales": .2, "service": .4, "office": .8}[room]
            column = []
            for c, d in pairwise(sorted(ys)):
                y = (c + d) / 2
                if not covered(rectangles, u, y) or covered(opposite, u, y):
                    continue
                if y > top:
                    mapping = (0, 0)
                elif room != "sales" and y < .1:
                    rubbed = any(l <= u <= r for l, r in wear)
                    mapping = (2, 224 if rubbed else 192)
                else:
                    mapping = (1, int(y / .6) * .6)
                if column and column[-1][1] == c and column[-1][2] == mapping:
                    column[-1] = (column[-1][0], d, mapping)
                else:
                    column.append((c, d, mapping))
            for key in column:
                runs = spans[key]
                if runs and runs[-1][1] == a:
                    runs[-1] = (runs[-1][0], b)
                else:
                    runs.append((a, b))

        for (c, d, (mat, origin)), runs in spans.items():
            for a, b in runs:
                corners = [(a, c), (b, c), (b, d), (a, d)]
                if (axis == 0 and sign > 0) or (axis == 2 and sign < 0):
                    corners.reverse()
                vertices = [(plane, h, s) if axis == 0 else (s, h, plane) for s, h in corners]
                model = models[mat]
                model.face(vertices, "full")
                if mat == 0:
                    uv = [(s / 1.6, -h / 1.6) for s, h in corners]
                elif mat == 1:
                    uv = [(s / .8, (.6 - h + origin) / .8 * 191 / 192 + .5 / 256)
                          for s, h in corners]
                else:
                    uv = [(s / .45, (origin + .5 + (1 - h / .1) * 31) / 256) for s, h in corners]
                model.uvs[-4:] = uv

    scene = mesh.Scene()
    scene.data["asset"]["generator"] = "Marlow interior masonry"
    scene.data["images"] = [{"uri": name + ".png"} for name in ("putty_block", "service_tile_trim")]
    scene.data["textures"] = [{"source": i, "sampler": 0} for i in range(2)]
    scene.data["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}]
    scene.data["materials"] = [
        {"name": m.name, "pbrMetallicRoughness": {"baseColorTexture": {"index": min(i, 1)},
          "roughnessFactor": (.93, .78, .85)[i], "metallicFactor": 0}} for i, m in enumerate(models)]
    primitives = [scene.data["meshes"][scene.mesh(m)]["primitives"][0] for m in models]
    scene.data["meshes"] = [{"name": "InteriorWalls", "primitives": primitives}]
    scene.node("InteriorWalls", 0)
    for accessor in scene.data["accessors"]:
        if accessor["type"] != "SCALAR":
            scene.data["bufferViews"][accessor["bufferView"]]["byteStride"] = 8 if accessor["type"] == "VEC2" else 12
    scene.save(OUT / "interior_walls.glb")
    rows = [dict(surface=name, axis="xyz"[axis], normal_sign=sign, plane=plane, triangle_ordinals=ordinals)
            for (name, axis, sign, plane), ordinals in sorted(manifest.items())]
    Path(__file__).with_name("interior_selection.json").write_text(json.dumps(rows, indent=2) + "\n")


if __name__ == "__main__":
    paint_materials()
    build()
