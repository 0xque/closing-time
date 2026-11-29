"""Build one original office prop. Coordinates are metres, Y up and +Z front."""
from pathlib import Path
import argparse
import math
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"tools/cooler"))
import mesh
from mesh import Mesh, Scene
from paint import paint
OUT=ROOT/"assets/models/market_staff"
mesh.SIZE=256

def profile(m,rings,paints,cap,front=None,side=None):
    """Join convex rings ordered CCW when seen from the last cap."""
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        for i in range(len(a)):
            k=(i+1)%len(a)
            texture=front if i==0 and front else side if i in (1,3) and side else paints[j]
            m.face([a[i],a[k],b[k],b[i]],texture)
    for ring in (rings[0][::-1],rings[-1]):
        # Project cap UVs along its two widest independent axes.
        axes=sorted(range(3),key=lambda i:max(p[i] for p in ring)-min(p[i] for p in ring),reverse=True)[:2]
        def uv(p,i):
            v=[q[i] for q in ring]
            return (p[i]-min(v))/(max(v)-min(v))
        m.face(ring,cap,[(uv(p,axes[0]),uv(p,axes[1])) for p in ring])

def padded_ring(w,d,y,c,z=0):
    x=w/2; h=d/2
    return [(a,y,b+z) for a,b in [(-x+c,h),(x-c,h),(x,h-c),(x,-h+c),(x-c,-h),(-x+c,-h),(-x,-h+c),(-x,h-c)]]

def desk(m):
    m.box((0,.735,0),(1.55,.065,.78),"trim",top="laminate")
    m.box((0,.529,-.329),(1.40,.32,.032),"steel")
    for x in [-.686,.686]:
        m.box((x,.365,-.012),(.056,.675,.646),"steel")
        m.box((x,.022,-.012),(.060,.044,.638),"foot")
    m.box((-.475,.368,-.015),(.374,.618,.63),"iron")
    for y,h in [(.228,.288),(.465,.166),(.611,.113)]:
        m.box((-.475,y,.308),(.358,h,.027),"steel")
        for x in [-.539,-.411]:
            m.box((x,y+h*.19,.335),(.013,.018,.033),"iron")
        m.box((-.475,y+h*.19,.35),(.141,.018,.013),"nickel")
    m.box((.17,.674,.13),(.91,.057,.42),"steel")
    m.box((.17,.669,.342),(.16,.014,.006),"iron")

def chair(m):
    for i in range(5):
        a=math.tau*i/5
        def radial(x,y,z): return (x*math.cos(a)+z*math.sin(a),y,z*math.cos(a)-x*math.sin(a))
        rings=[]
        for z,y,w,h in [(0,.108,.063,.047),(.18,.073,.043,.035),(.229,.058,.038,.03)]:
            rings.append([radial(x,y+dy,z) for x,dy in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]])
        profile(m,rings,["iron","iron"],"iron")
        # Broad wheel on a transverse axle. A single rubber tread per spoke.
        rings=[[radial(x,.032+.032*math.cos(j*math.tau/8),.225+.032*math.sin(j*math.tau/8)) for j in range(8)] for x in [-.026,.026]]
        profile(m,rings,["foot"],"coal")
    m.lathe([(.057,.078),(.057,.16),(.042,.167),(.042,.29),(.026,.296),(.026,.409)],["iron","iron","foot","iron","nickel"],8)
    m.box((0,.417,0),(.23,.04,.22),"iron")
    m.box((0,.54,-.175),(.058,.25,.045),"iron")
    profile(m,[padded_ring(.395,.38,.428,.052),padded_ring(.43,.42,.458,.057),padded_ring(.408,.397,.509,.052)],["binding","cloth"],"cloth")
    # Upright back pad with a raked pressed shell and exposed stitched front panel.
    rings=[]
    for z,w,h in [(-.204,.37,.312),(-.186,.41,.368),(-.143,.382,.342)]:
        rings.append([(x,.73+dy,z-dy*.135) for x,_,dy in padded_ring(w,h,0,.046)[::-1]])
    profile(m,rings,["coal","binding"],"cloth")

def wedge(m,w,d,hfront,hrear,base,paint,top):
    def ring(f,b):
        return [(-w/2,f,d/2),(w/2,f,d/2),(w/2,b,-d/2),(-w/2,b,-d/2)]
    lo,hi=ring(base,base),ring(hfront,hrear)
    for i in range(4): m.face([lo[i],lo[(i+1)%4],hi[(i+1)%4],hi[i]],paint)
    m.face(lo[::-1],paint); m.face(hi,top)
    return lambda z: hfront+(hrear-hfront)*(.5-z/d)

def phone(m):
    m.box((.007,.007,0),(.182,.014,.151),"foot")
    surface=wedge(m,.194,.17,.030,.058,.013,"lip","abs")
    m.face([(x,surface(z)+.0003,z) for x,z in [(-.025,.069),(.087,.069),(.087,-.074),(-.025,-.074)]],"dial")
    for z in [-.055,.052]: m.box((-.060,surface(z)+.007,z),(.052,.019,.035),"coal")
    rings=[]
    for z,w,lo,hi in [(-.08,.048,.058,.086),(-.068,.058,.057,.097),(-.045,.058,.058,.096),(-.031,.035,.073,.092),(.031,.032,.069,.087),(.049,.052,.041,.084),(.071,.058,.040,.081),(.081,.047,.043,.073)]:
        rings.append([(-.06+x,y,z) for x,y in [(-w/2+.004,lo),(w/2-.004,lo),(w/2,lo+.004),(w/2,hi-.004),(w/2-.004,hi),(-w/2+.004,hi),(-w/2,hi-.004),(-w/2,lo+.004)]])
    profile(m,rings,["coal"]*7,"coal")
    # Coiled handset lead tucked along the left edge. Rings follow the cable tangent.
    points=[(-.08,.053,.063),(-.094,.044,.072),(-.100,.024,.067)]
    for i in range(49):
        a=i*math.tau/8
        points.append((-.1+.0034*math.cos(a),.021+.0034*math.sin(a),.060-i*.00165))
    points.extend([(-.10,.021,-.028),(-.094,.028,-.037)])
    cable=[]
    import numpy as np
    for i,p in enumerate(points):
        t=np.subtract(points[min(i+1,len(points)-1)],points[max(0,i-1)])
        t=t/np.linalg.norm(t)
        u=np.cross(t,[1,0,0]); u=u/np.linalg.norm(u); v=np.cross(t,u)
        cable.append([tuple(p+.0014*(u*math.cos(j*math.tau/4)+v*math.sin(j*math.tau/4))) for j in range(4)])
    for a,b in zip(cable,cable[1:]):
        for j in range(4):
            k=(j+1)%4
            m.face([a[j],a[k],b[k]],"black",[(0,1),(1,1),(1,0)])
            m.face([a[j],b[k],b[j]],"black",[(0,1),(1,0),(0,0)])
    m.face(cable[0][::-1],"black")
    m.face(cable[-1],"black")

def crt(m):
    profile(m,[padded_ring(.21,.194,.001,.025),padded_ring(.231,.21,.025,.025),padded_ring(.185,.169,.046,.02)],["foot","coal"],"coal")
    def ring(z,w,h,y):
        return [(x,y+dy,z) for x,dy in [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]]
    profile(m,[ring(-.208,.21,.213,.190),ring(-.173,.247,.237,.196),ring(.085,.373,.303,.204)],["iron","coal"],"iron",side="vents")
    # Inset face surround returns into the CRT glass.
    rings=[ring(.084,.38,.31,.20),ring(.157,.39,.32,.20),ring(.189,.378,.311,.2),ring(.194,.321,.237,.212),ring(.190,.291,.206,.212)]
    for j,(a,b) in enumerate(zip(rings,rings[1:])):
        for i in range(4):
            m.face([a[i],a[(i+1)%4],b[(i+1)%4],b[i]],["iron","coal","coal","black"][j])
    m.face(rings[0][::-1],"iron")
    m.box((.143,.071,.194),(.035,.016,.009),"lip")
    m.box((.11,.071,.193),(.007,.004,.005),"led")
    for i in range(3): m.box((-.12+i*.022,.072,.193),(.015,.006,.005),"lip")

def keyboard(m):
    m.box((0,.005,-.002),(.377,.010,.133),"foot")
    wedge(m,.40,.15,.017,.035,.009,"lip","abs")
    # Recessed key banks follow the same incline as the housing. Keys are atlas relief.
    for x,w,z,d in [(-.107,.15,.04,.042),(.102,.15,-.03,.035)]:
        m.box((x,.006,z),(w,.012,d),"foot")
    slope=lambda z:.017+.018*(.5-z/.15)
    for x0,x1,z0,z1,u0,u1,v0,v1 in [
        (-.193,.080,-.067,-.041,0,175/252,0,18/92),
        (-.193,.080,-.038,.067,0,175/252,19/92,1),
        (.083,.129,-.038,.067,176/252,207/252,19/92,1),
        (.133,.193,-.067,.067,208/252,1,0,1)]:
        a=[(x,slope(z),z) for x,z in [(x0,z1),(x1,z1),(x1,z0),(x0,z0)]]
        b=[(x,y+.006,z) for x,y,z in a]
        for i in range(4): m.face([a[i],a[(i+1)%4],b[(i+1)%4],b[i]],"lip")
        m.face(b,"keys",[(u0,v1),(u1,v1),(u1,v0),(u0,v0)])

    # Raised, polished space bar mapped back to its own painted cap.
    for x0,x1,z0,z1,u0,u1 in [(-.113,.012,.048,.061,51/252,132/252),(.135,.163,.048,.061,210/252,229/252)]:
        a=[(x,slope(z)+.006,z) for x,z in [(x0,z1),(x1,z1),(x1,z0),(x0,z0)]]
        b=[(x,y+.002,z) for x,y,z in a]
        for i in range(4): m.face([a[i],a[(i+1)%4],b[(i+1)%4],b[i]],"lip")
        m.face(b,"keys",[(u0,85/92),(u1,85/92),(u1,74/92),(u0,74/92)])

def build(name):
    paint(OUT/"staff_atlas.png")
    s=Scene()
    s.data["asset"]["generator"]="Marlow staff room / generate.py"
    s.data["images"][0]["uri"]="staff_atlas.png"
    s.data["samplers"][0]["minFilter"]=9986
    s.data["materials"]=[{"name":"Staff finishes","pbrMetallicRoughness":{"baseColorTexture":{"index":0},"roughnessFactor":.94,"metallicFactor":0}}]
    m=Mesh(name)
    models[name](m)
    root=s.node("OfficeMonitor" if name=="crt" else name,s.mesh(m))
    if name=="crt":
        glass=Mesh("OriginalCRTGlass",1)
        glass.front(-.145,.1095,.145,.3145,.191,"glass")
        glass.uvs=[(0,1),(1,1),(1,0),(0,0)]
        s.data["materials"].append({"name":"Standby glass","pbrMetallicRoughness":{"baseColorFactor":[.032,.048,.041,1],"roughnessFactor":.83,"metallicFactor":0}})
        s.node("OriginalCRTGlass",s.mesh(glass),root)
    s.save(OUT/(name+".glb"))

models={"desk":desk,"chair":chair,"phone":phone,"crt":crt,"keyboard":keyboard}
if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("model",choices=models)
    build(p.parse_args().model)
