"""blender -b -t 2 -P tools/evidence/render_sheet.py -- ../review/model-sheet.png"""
import json
import math
import sys
import tempfile
from pathlib import Path

import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[2]
MODELS = ROOT / "assets/models/evidence"
OUTPUT = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
records = json.loads((ROOT / "gameplay/story/data/production_story.json").read_text())["evidence"]
titles = {record["id"]: record["title"] for record in records}
views = [
    ("evan_notebook", "Closed", .262),
    ("evan_notebook", "Open", .29),
    ("ledger_copy", "Closed", .39),
    ("training_binder", "Back sleeve", .53),
]


def light(scene, pos, energy, size):
    data = bpy.data.lights.new("Softbox", "AREA")
    data.energy = energy
    data.shape = "DISK"
    data.size = size
    lamp = bpy.data.objects.new("Softbox", data)
    scene.collection.objects.link(lamp)
    lamp.location = pos
    lamp.rotation_euler = (-lamp.location).to_track_quat("-Z", "Y").to_euler()


def photograph(key, state, frame_width, path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(MODELS / (key + ".glb")))
    meshes = [o for o in scene.objects if o.type == "MESH"]
    for obj in meshes:
        obj.data.calc_loop_triangles()
    triangles = sum(len(o.data.loop_triangles) for o in meshes)
    print("REOPENED", key, triangles, "triangles", len(meshes), "mesh objects")
    if state == "Open":
        bpy.data.objects["CoverHinge"].rotation_mode = "XYZ"
        bpy.data.objects["CoverHinge"].rotation_euler.y = math.radians(-176)
    if state == "Back sleeve":
        bpy.data.objects["FoldedCopy"].location.y = .061
    bpy.context.view_layer.update()
    corners = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    target = Vector([(min(p[i] for p in corners)+max(p[i] for p in corners))/2 for i in range(3)])
    bpy.ops.object.camera_add(location=target+Vector((.12,-.44,.59)))
    camera = bpy.context.object
    camera.rotation_euler = (target-camera.location).to_track_quat("-Z", "Y").to_euler()
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = frame_width
    camera.data.clip_start = .01
    scene.camera = camera
    bpy.ops.mesh.primitive_plane_add(size=200, location=(0,0,-.0015))
    ground = bpy.data.materials.new("Neutral studio ground")
    ground.diffuse_color = (.153,.156,.145,1)
    bpy.context.object.data.materials.append(ground)
    scene.world = bpy.data.worlds.new("Studio fill")
    scene.world.color = (.15,.16,.17)
    light(scene,(-.38,-.32,.65),9,.48)
    light(scene,(.39,.19,.49),2,.35)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 20
    scene.cycles.use_denoising = False
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.resolution_x,scene.render.resolution_y = 760,520
    scene.render.resolution_percentage = 100
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    return triangles


sheet = Image.new("RGB",(1520,1168),(36,38,36))
draw = ImageDraw.Draw(sheet)
face = ImageFont.load_default(size=25)
small = ImageFont.load_default(size=17)
with tempfile.TemporaryDirectory() as temp:
    for index,(key,state,width) in enumerate(views):
        photo = Path(temp)/"photo.png"
        tris = photograph(key,state,width,photo)
        x,y = index%2*760,index//2*584
        with Image.open(photo) as frame:
            sheet.paste(frame.convert("RGB"),(x,y))
        draw.text((x+22,y+535),titles[key]+"  /  "+state,fill=(232,226,209),font=face)
        draw.text((x+738,y+542),f"{tris} tris",fill=(189,185,170),font=small,anchor="ra")
sheet.save(OUTPUT)
