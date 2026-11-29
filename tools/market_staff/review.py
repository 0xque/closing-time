"""Reopen a single finished GLB in Blender, validate it and photograph the import."""
import hashlib
import json
import sys
from pathlib import Path
import bpy
from mathutils import Vector

root=Path(__file__).resolve().parents[2]
out=root/"local/review/market-staff"
out.mkdir(parents=True,exist_ok=True)
name=sys.argv[sys.argv.index("--")+1]
file=root/"assets/models/market_staff"/(name+".glb")
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=str(file))
s=bpy.context.scene
objects=[o for o in s.objects if o.type=="MESH"]
points=[]
count=0
for o in objects:
    m=o.data
    m.calc_loop_triangles()
    count+=len(m.loop_triangles)
    for tri in m.loop_triangles:
        assert tri.area>1e-12, (o.name,tri.index)
        for li in tri.loops:
            assert tri.normal.dot(m.corner_normals[li].vector)>.99,(o.name,tri.index)
    for v in m.vertices:
        x,y,z=o.matrix_world@v.co
        points.append((x,z,-y))
    assert m.uv_layers.active
    for mat in m.materials:
        bs=next(n for n in mat.node_tree.nodes if n.type=="BSDF_PRINCIPLED")
        assert bs.inputs["Roughness"].default_value>.8 and bs.inputs["Metallic"].default_value==0
assert 100<=count<=700,count
atlas=next(i for i in bpy.data.images if 'staff_atlas' in i.name)
assert tuple(atlas.size)==(256,256)
if name=="crt":
    assert bpy.data.objects["OriginalCRTGlass"].type=="MESH"
lo,hi=[[round(fn(col),6) for col in zip(*points)] for fn in (min,max)]
summary=dict(model=str(file.relative_to(root)),sha256=hashlib.sha256(file.read_bytes()).hexdigest(),triangles=count,bounds_Y_up=[lo,hi],meshes=[o.name for o in objects],materials=[m.name for m in bpy.data.materials],atlas=atlas.name)
target=Vector(((lo[0]+hi[0])/2,-(lo[2]+hi[2])/2,(lo[1]+hi[1])/2))
width=max(hi[i]-lo[i] for i in range(3))*(1.53 if name=="chair" else 1.39)
direction={"desk":(.59,-1.45,.69),"chair":(.87,-1.5,.70),"phone":(-.67,-1.3,1.64),"crt":(.94,-1.5,.58),"keyboard":(.34,-1.15,1.65)}[name]
def aim(o): o.rotation_euler=(target-o.location).to_track_quat("-Z","Y").to_euler()
bpy.ops.object.camera_add(location=target+Vector(direction)*width)
cam=bpy.context.object
aim(cam)
cam.data.type="ORTHO"
cam.data.ortho_scale=width
cam.data.clip_start=.001
s.camera=cam
bpy.ops.mesh.primitive_plane_add(size=width*200,location=(0,0,lo[1]-.0003))
floor=bpy.data.materials.new("Review floor")
floor.use_nodes=True
floor_shader=floor.node_tree.nodes.get("Principled BSDF")
floor_shader.inputs["Base Color"].default_value=(.038,.043,.041,1)
floor_shader.inputs["Roughness"].default_value=1
bpy.context.object.data.materials.append(floor)
s.world=bpy.data.worlds.new("Studio")
s.world.use_nodes=True
sky=s.world.node_tree.nodes.get("Background")
sky.inputs["Color"].default_value=(.55,.56,.58,1)
sky.inputs["Strength"].default_value=.32
s.view_settings.view_transform="AgX"
s.view_settings.look="AgX - Medium High Contrast"
s.view_settings.exposure=-.55
for pos,power,size in [((-.9,-1.2,1.8),95,1.1),((1.2,.6,1.4),95,1.0),((1,-1,.7),25,1.0)]:
    bpy.ops.object.light_add(type="AREA",location=target+Vector(pos)*width)
    lamp=bpy.context.object
    aim(lamp)
    lamp.data.energy=power*width**2
    lamp.data.size=size*width
s.render.engine="CYCLES"
s.cycles.samples=12
s.cycles.use_denoising=True
s.render.resolution_x=800
s.render.resolution_y=680
s.render.resolution_percentage=100
s.render.filepath=str(out/(name+".png"))
bpy.ops.render.render(write_still=True)
(out/(name+".json")).write_text(json.dumps(summary,indent=2)+"\n")
print("REIMPORTED",summary)
