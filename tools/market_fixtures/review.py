"""blender -b --factory-startup -noaudio -t 2 -P tools/market_fixtures/review.py"""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[2]
ART = ROOT / "assets/models/market_fixtures"
OUT = ROOT / "local/review/market_fixtures"
OUT.mkdir(parents=True,exist_ok=True)
for name, direction in [
    ("lane_counter", (.52,1.24,.68)), ("till_drawer",(.53,-1.35,.76)),
    ("gondola_bay",(1.35,-.89,.52)), ("gondola_stocked",(1.35,-.89,.52)), ("ridge_oats",(.64,-1.45,.54)),
    ("harvest_soup",(.36,-1.42,.59)), ("kettle_chips",(.56,-1.42,.52))]:
    if "--" in sys.argv and name not in sys.argv[sys.argv.index("--")+1:]:
        continue
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene=bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(ART/(name+".glb")))
    models=[o for o in scene.objects if o.type=="MESH"]
    assert models
    triangles=0
    points=[]
    for model in models:
        model.data.calc_loop_triangles()
        triangles+=len(model.data.loop_triangles)
        assert len(model.material_slots)==1 and len(model.data.uv_layers)==1
        points.extend(model.matrix_world @ Vector(p) for p in model.bound_box)
    image,=[im for im in bpy.data.images if im.filepath.endswith("market_fixture_atlas.png")]
    assert tuple(image.size)==(256,256)
    low=Vector([min(p[i] for p in points) for i in range(3)])
    high=Vector([max(p[i] for p in points) for i in range(3)])
    assert abs(low.z)<.00001
    target=(low+high)*.5
    size=high-low
    scale=max(size)
    rotation=(-Vector(direction)).to_track_quat("-Z","Y")
    bpy.ops.object.camera_add(location=target+Vector(direction)*scale*2)
    cam=bpy.context.object
    cam.rotation_euler=rotation.to_euler()
    scene.camera=cam
    cam.data.type="ORTHO"
    cam.data.clip_start=.005
    corners=[rotation.inverted() @ (p-target) for p in points]
    aspect=1.4
    cam.data.ortho_scale=max(max(abs(p.x) for p in corners),aspect*max(abs(p.y) for p in corners))*2.19
    bpy.ops.mesh.primitive_plane_add(size=scale*200,location=(0,0,-.0005))
    mat=bpy.data.materials.new("Ground"); mat.use_nodes=True
    mat.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value=(.065,.059,.050,1)
    bpy.context.object.data.materials.append(mat)
    scene.world=bpy.data.worlds.new("Ambient"); scene.world.color=(.30,.30,.30)
    for direction,energy,width in [((-.7,-1.2,1.7),90,1.4),((.9,1.2,1.6),115,1.2)]:
        bpy.ops.object.light_add(type="AREA",location=target+Vector(direction)*scale)
        light=bpy.context.object
        light.rotation_euler=(target-light.location).to_track_quat("-Z","Y").to_euler()
        light.data.energy=energy*scale**2
        light.data.size=width*scale
    scene.render.engine="CYCLES"; scene.cycles.device="CPU"
    scene.cycles.samples=5; scene.cycles.use_denoising=True
    scene.render.resolution_x=616; scene.render.resolution_y=440
    scene.render.resolution_percentage=100
    render=OUT/(name+".png"); scene.render.filepath=str(render)
    bpy.ops.render.render(write_still=True)
    assert render.stat().st_size>1000
    dims=" × ".join(f"{v:.3f}" for v in (size.x,size.z,size.y))
    line=f"- `{name}.glb` — {triangles} triangles, {dims} m, one opaque material, 256 × 256 atlas. `{render.relative_to(ROOT)}`"
    report=OUT.parent/"FINAL.md"
    if report.exists():
        lines=report.read_text().splitlines()
        before=[entry for entry in lines if entry.startswith(f"- `{name}.glb`")]
        if before: report.write_text(report.read_text().replace(before[0],line))
        else:
            with report.open("a") as f: print(line,file=f)
    print(line,flush=True)
