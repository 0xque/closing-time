"""Offline Cycles portraits of fresh GLB imports, including evaluated clip frames."""
import bpy
import json
import sys
import os
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[2]
out=root/'local/review/market-cast'
for name in sys.argv[sys.argv.index('--')+1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(root/'assets/models/characters/market_cast'/f'{name}.glb'))
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    mesh=next(o for o in scene.objects if o.type=='MESH')
    tracks=rig.animation_data.nla_tracks
    clips={t.name:t.strips[0].action for t in tracks}
    print('IMPORTED',name,[(c,list(a.frame_range)) for c,a in clips.items()],flush=True)
    for t in tracks: t.mute=True
    rig.animation_data.action=None
    for bone in rig.pose.bones: bone.matrix_basis.identity()
    target=Vector((0,0,.90))
    def aim(o,at=target):
        o.rotation_euler=(at-o.location).to_track_quat('-Z','Y').to_euler()
    bpy.ops.object.camera_add()
    cam=bpy.context.object
    scene.camera=cam
    cam.data.type='ORTHO'
    cam.data.ortho_scale=1.99
    bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.005))
    mat=bpy.data.materials.new('Review floor')
    mat.diffuse_color=(.09,.089,.086,1)
    bpy.context.object.data.materials.append(mat)
    scene.world=bpy.data.worlds.new('Overcast')
    scene.world.color=(.33,.33,.33)
    for loc,power,size in [((-2,-3,3.4),235,3),((2,-2,2.4),140,2.4),((0,2,3.1),200,2)]:
        bpy.ops.object.light_add(type='AREA',location=loc)
        light=bpy.context.object
        aim(light)
        light.data.energy=power
        light.data.shape='DISK'
        light.data.size=size
    scene.render.engine='CYCLES'
    scene.cycles.samples=5
    scene.cycles.use_denoising=True
    scene.render.resolution_x=350
    scene.render.resolution_y=580
    scene.render.resolution_percentage=100
    frame_dir=os.environ.get('CAST_MOTION_FRAMES')
    if frame_dir:
        scene.render.resolution_percentage=45
        scene.cycles.samples=3
        cam.location=target+Vector((.77,-1,.064))*4
        aim(cam)
        for clip in ('Idle','Walk','Pay'):
            action=clips[clip]
            rig.animation_data.action=action
            start,end=action.frame_range
            for index in range(10):
                frame=start+(end-start)*index/10
                scene.frame_set(int(frame),subframe=frame%1)
                scene.render.filepath=str(Path(frame_dir)/f'{name}-{clip}-{index}.png')
                bpy.ops.render.render(write_still=True)
        continue
    record={}
    for view,direction,clip,phase in [
        ('front',(0,-1,.055),None,0),('side',(1,0,.055),None,0),('back',(0,1,.055),None,0),
        ('idle',(.38,-1,.03),'Idle',.32),('walk',(.88,-1,.02),'Walk',.25),('pay',(-.69,-1,.045),'Pay',.5)]:
        if clip:
            action=clips[clip]
            rig.animation_data.action=action
            start,end=action.frame_range
            frame=start+(end-start)*phase
            scene.frame_set(int(frame),subframe=frame%1)
            record[view]=dict(action=action.name,frame=frame)
        cam.location=target+Vector(direction)*4
        aim(cam)
        scene.render.filepath=str(out/f'{name}-{view}.png')
        bpy.ops.render.render(write_still=True)
    (out/f'{name}-frames.json').write_text(json.dumps(record,indent=2)+'\n')
