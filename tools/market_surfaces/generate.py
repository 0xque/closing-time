"""Build the market surface kit in Godot metres (+Y up, +Z faces the lot)."""
from math import cos, sin, tau, ceil
from pathlib import Path
import sys

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/cooler"))
import mesh
from paint import LETTERS, lettering, paint

OUT = ROOT / "assets/models/market_surfaces"
REGIONS = {
    "curb": (0, 0, 256, 48), "post": (0, 48, 256, 64),
    "slats": (0, 112, 256, 64), "rail": (0, 176, 256, 32),
    "rubber": (0, 208, 256, 32), "lip": (0, 240, 256, 16),
    "full": (0, 0, 256, 256),
}


def save(model, texture="approach_trim", roughness=.84, enamel=False):
    scene = mesh.Scene()
    data = scene.data
    data["asset"]["generator"] = "Marlow market surface kit"
    data["images"][0]["uri"] = texture + ".png"
    data["samplers"][0].update(minFilter=9985, wrapS=10497, wrapT=10497)
    data["materials"] = [{"name": model.name, "pbrMetallicRoughness": {
        "baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": roughness}}]
    if enamel:
        data["materials"][0].update(emissiveTexture={"index": 0}, emissiveFactor=[.17, .14, .10])
    scene.node(model.name, scene.mesh(model))
    for accessor in data["accessors"]:
        if accessor["type"] != "SCALAR":
            data["bufferViews"][accessor["bufferView"]]["byteStride"] = 8 if accessor["type"] == "VEC2" else 12
    scene.save(OUT / (model.name + ".glb"))


def floor(name, width, depth, texture, x_phase=0):
    model = mesh.Mesh(name)
    # One-metre lighting grid, continuous UVs across every face.
    nx, nz = ceil(width), ceil(depth)
    for iz in range(nz):
        for ix in range(nx):
            x, z = width * ix / nx, depth * iz / nz
            end_x, end_z = width * (ix + 1) / nx, depth * (iz + 1) / nz
            corners = [(x, end_z), (end_x, end_z), (end_x, z), (x, z)]
            model.face([(a, 0, b) for a, b in corners], "full")
            model.uvs[-4:] = [((a + x_phase) / 1.5, b / 1.5) for a, b in corners]
    save(model, texture, .94)


def side_wall():
    model = mesh.Mesh("side_masonry")
    for i in range(12):
        x = i - 6
        model.front(x, 0, x + 1, 3.2, 0, "full")
        model.uvs[-4:] = [(i/1.92, 3.2/1.2), ((i+1)/1.92, 3.2/1.2),
                          ((i+1)/1.92, 0), (i/1.92, 0)]
    save(model, "kiln_brick", .94)


def wheel_stop():
    model = mesh.Mesh("wheel_stop")
    # Tapered nose and shoulders, with a flat seat for the recessed anchor pins.
    profile = [(-.08, 0), (.08, 0), (.08, .06), (.049, .164),
               (.032, .19), (-.032, .19), (-.049, .164), (-.08, .06)]
    left = [(-.8 + .035 * y / .19, y, z) for z, y in profile]
    right = [(-x, y, z) for x, y, z in left]
    for i in range(len(profile)):
        j = (i + 1) % len(profile)
        model.face([left[i], right[i], right[j], left[j]], "curb")
    for ring in (left, list(reversed(right))):
        model.face(ring, "curb", [((z + .08) / .16, 1 - y / .19) for x, y, z in ring])
    for x in [-.58, .58]:
        model.floor(x-.022, -.017, x+.022, .017, .1903, "rail")
    save(model)


def bollard():
    model = mesh.Mesh("bollard")
    model.box((0, .013, 0), (.174, .026, .174), "rail")
    rings = [(.076, .025), (.076, .094), (.068, .105), (.068, .789), (.061, .808)]
    def ring(r, y):
        return [(r*sin(i*tau/8), y, r*cos(i*tau/8)) for i in range(8)]
    for (r1,y1), (r2,y2) in zip(rings, rings[1:]):
        low, high = ring(r1,y1), ring(r2,y2)
        for i in range(8):
            j = (i + 1) % 8
            model.face([low[i],low[j],high[j],high[i]], "post",
                       [(i/8,1-y1/.808),((i+1)/8,1-y1/.808),((i+1)/8,1-y2/.808),(i/8,1-y2/.808)])
    top = ring(*rings[-1])
    model.face(top, "post", [(x/.14+.5,z/.14+.5) for x,y,z in top])
    save(model)


def shutter():
    model = mesh.Mesh("loading_shutter")
    # The recessed curtain sits behind the folded guide channels and hood.
    for i in range(27):
        y = .075 + i * .084
        # Hem, outward roll, broad crown and return to the next interlock.
        profile = [(0,.019), (.004,.019), (.009,.034), (.017,.037),
                   (.060,.032), (.073,.028), (.084,.019)]
        for (a,z1),(b,z2) in zip(profile,profile[1:]):
            band = round(7 * i / 26)
            v1 = (band * 8 + 7 - 7 * a / .084) / 63
            v2 = (band * 8 + 7 - 7 * b / .084) / 63
            u = (i % 5) * .045
            model.face([(-1.18,y+a,z1),(1.18,y+a,z1),(1.18,y+b,z2),(-1.18,y+b,z2)],
                       "slats", [(u,v1),(.81+u,v1),(.81+u,v2),(u,v2)])
    for x in [-1.205,1.205]:
        model.box((x,1.20,.047),(.092,2.40,.094),"rail")
        model.box((x,1.20,.099),(.054,2.40,.014),"lip")
    model.box((0,.040,.037),(2.36,.080,.064),"rail")
    model.box((0,2.405,.069),(2.54,.145,.138),"rail")
    model.box((0,2.474,.076),(2.58,.022,.15),"lip")
    save(model)


def lettering_faces():
    model = mesh.Mesh("sign_faces")
    for i, char in enumerate("MARLOW'S  MARKET"):
        if char == " ":
            continue
        x = (i - 7.5)*.72 + (.25 if i < 8 else -.25)
        y = (i%3 - 1)*.019
        model.front(x-.310, y-.319, x+.310, y+.319, 0, char)
    save(model, "enamel_print", .75, enamel=True)
    card = mesh.Mesh("coffee_face")
    card.front(-.955,-.20,.955,.20,0,"coffee")
    save(card, "enamel_print", .84, enamel=True)


def scraper():
    model = mesh.Mesh("entry_scraper")
    model.box((0,.004,0),(1.92,.008,.72),"rail")
    # Divide the ribbed surface along the traffic direction; 24 ribs span 72 cm.
    for i in range(3):
        z = -.345 + i*.23
        model.floor(-.946,z,.946,z+.23,.009,"rubber")
    save(model)


def finish(name, texture, scale):
    resource = f'''[gd_resource type="StandardMaterial3D" format=3]

[ext_resource type="Texture2D" path="res://assets/models/market_surfaces/{texture}.png" id="1"]

[resource]
resource_name = "{name}"
albedo_texture = ExtResource("1")
roughness = 0.94
metallic_specular = 0.20
texture_filter = 3
uv1_triplanar = true
uv1_world_triplanar = true
uv1_scale = Vector3({scale[0]}, {scale[1]}, {scale[2]})
'''
    (OUT / (name + ".tres")).write_text(resource)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    mesh.SIZE, mesh.REGIONS = 256, REGIONS
    mesh.REGIONS.update({c: (i%4*64, i//4*64, 64, 64) for i,c in enumerate(LETTERS)})
    mesh.REGIONS["coffee"] = (0, 192, 256, 64)
    paint(OUT)
    lettering(OUT)
    lettering_faces()
    floor("sales_floor", 12.5, 12, "sales_linoleum")
    floor("staff_floor", 5.5, 12, "staff_quarry", x_phase=12.5)
    side_wall()
    wheel_stop()
    bollard()
    shutter()
    scraper()
    finish("red_masonry", "kiln_brick", (.52083333, .83333333, .52083333))
    finish("canopy_concrete", "cast_concrete", (1.25, 1.25, 1.25))

    (OUT / "damp_asphalt.tres").write_text('''[gd_resource type="StandardMaterial3D" format=3]

[ext_resource type="Texture2D" path="res://assets/models/market_surfaces/lot_tar.png" id="1"]
[ext_resource type="Texture2D" path="res://assets/models/market_surfaces/lot_rough.png" id="2"]

[resource]
resource_name = "Damp parking asphalt"
albedo_texture = ExtResource("1")
roughness_texture = ExtResource("2")
roughness_texture_channel = 0
metallic_specular = 0.25
texture_filter = 3
''')
