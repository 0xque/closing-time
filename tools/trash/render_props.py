"""blender -b --factory-startup -noaudio -t 2 -P tools/trash/render_props.py"""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "local/review"
OUT.mkdir(parents=True, exist_ok=True)
for name, width, height in [("indoor_bin", 1.06, .374), ("tied_bag", .56, .19), ("steel_dumpster", 2.92, .68)]:
    if "--" in sys.argv and name not in sys.argv[sys.argv.index("--")+1:]:
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(ROOT / "assets/models/trash" / (name + ".glb")))
    meshes = [o for o in scene.objects if o.type == "MESH"]
    for o in meshes:
        o.data.calc_loop_triangles()
    print("REOPENED", name, sum(len(o.data.loop_triangles) for o in meshes), "triangles", flush=True)
    atlas = next(img for img in bpy.data.images if "trash_atlas" in img.name)
    assert tuple(atlas.size) == (256, 256)
    target = Vector((0,0,height))
    position = target + Vector((.65,-1.26,.52))*width
    bpy.ops.object.camera_add(location=position)
    cam = bpy.context.object
    cam.rotation_euler = (target-position).to_track_quat("-Z","Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = width
    cam.data.clip_start = .01
    scene.camera = cam
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.001))
    ground = bpy.data.materials.new("Warm studio floor")
    ground.use_nodes = True
    ground.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (.064,.059,.053,1)
    bpy.context.object.data.materials.append(ground)
    scene.world = bpy.data.worlds.new("Fill")
    scene.world.color = (.23,.23,.23)
    for xyz,energy,size in [((-.8,-1.3,1.9),95,1.3),((.85,.8,1.4),110,.85),((1.2,-.7,.8),30,.9)]:
        bpy.ops.object.light_add(type="AREA",location=target+Vector(xyz)*width)
        lamp=bpy.context.object
        lamp.rotation_euler=(target-lamp.location).to_track_quat("-Z","Y").to_euler()
        lamp.data.energy=energy*width**2
        lamp.data.size=size*width
    scene.render.engine="CYCLES"
    scene.cycles.device="CPU"
    scene.cycles.samples=12
    scene.cycles.use_denoising=True
    scene.render.threads_mode="FIXED"
    scene.render.threads=2
    scene.render.resolution_x=720
    scene.render.resolution_y=640
    scene.render.resolution_percentage=100
    scene.render.filepath=str(OUT/(name+".png"))
    bpy.ops.render.render(write_still=True)
