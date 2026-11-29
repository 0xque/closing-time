"""Validate delivered GLBs and compare their complete motion payload to the donor."""
import hashlib
import io
import json
import numpy as np
from PIL import Image
from rig import donor, GLB, OUT, REVIEW

orig=donor()
for name in ['mara','ben']:
    path=OUT/(name+'.glb')
    g=GLB(path)
    d=g.doc
    assert d['nodes'][1:]==orig.doc['nodes'][1:]
    assert d['skins'][0]['joints']==orig.doc['skins'][0]['joints']
    assert d['skins'][0]['skeleton']==orig.doc['skins'][0]['skeleton']
    assert d['nodes'][0]==dict(name=name.title()+'_Mesh',mesh=0,skin=0)
    assert d['scenes'][0]['nodes']==[0,1]
    assert d['animations']==orig.doc['animations']
    assert d['accessors'][6:]==orig.doc['accessors'][6:]
    assert g.views[6]==orig.views[6] and g.views[8:]==orig.views[8:]
    assert len(d['meshes'])==len(d['materials'])==len(d['images'])==1
    assert len(d['meshes'][0]['primitives'])==1
    image=Image.open(io.BytesIO(g.views[7]))
    assert image.size==(512,512)
    assert all(d['samplers'][0][key]==9728 for key in ('minFilter','magFilter'))
    p,n,uv,j,w,idx=[g.array(i) for i in range(6)]
    assert np.isfinite(p).all() and np.isfinite(n).all() and np.isfinite(w).all()
    assert np.max(abs(np.linalg.norm(n,axis=1)-1))<.001
    assert idx.max()<len(p) and uv.min()>=0 and uv.max()<=1
    assert np.max(abs(w.sum(axis=1)-1))<.0001 and w.min()>=0 and j.max()<17
    tri=p[idx.reshape(-1,3)]
    area=np.linalg.norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0]),axis=1)/2
    assert area.min()>1e-12 and 1500<=len(tri)<=3000
    pivots={}
    for i,node in enumerate(d['nodes'][1:],1):
        here=np.array(node['translation'])
        for parent in d['nodes'][1:]:
            if i in parent.get('children',[]): here+=pivots[parent['name']]
        pivots[node['name']]=here.tolist()
    clips={}
    for a in d['animations']:
        h=hashlib.sha256()
        for s in a['samplers']:
            for key in ['input','output']:
                h.update(g.views[d['accessors'][s[key]]['bufferView']])
        clips[a['name']]=h.hexdigest()
    result=dict(model=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),bytes=path.stat().st_size,
                triangles=len(tri),vertices=len(p),bounds_min_m=p.min(axis=0).tolist(),
                bounds_max_m=p.max(axis=0).tolist(),size_xyz_m=np.ptp(p,axis=0).tolist(),
                min_triangle_area_m2=float(area.min()),max_weight_sum_error=float(np.max(abs(w.sum(axis=1)-1))),
                atlas_px=image.size,base_color_filter='NEAREST / NEAREST',mesh_surfaces=1,
                axes='right-handed, Y up, +Z front',joint_pivots_model_m=pivots,
                inverse_bind_matrices_sha256=hashlib.sha256(g.views[6]).hexdigest(),
                animation_definitions_equal=True,animation_sampler_payload_sha256=clips)
    (REVIEW/(name+'-qa.json')).write_text(json.dumps(result,indent=2)+'\n')
    print(name,'PASS',len(tri),np.ptp(p,axis=0),len(clips),'identical clips')
