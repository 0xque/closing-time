"""Run with Python and Pillow from any directory. Units are Godot metres, Y up."""
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/cooler"))
import mesh
from mesh import Mesh, Scene
from paint import paint

OUT = ROOT / "assets/models/market_fixtures"
ATLAS = "market_fixture_atlas.png"


def shell(m, levels, sides, cap):
    """Clipped rectangles, described by centre, footprint and corner cut per level."""
    rings = []
    for x,y,z,w,d,c in levels:
        a,b = w/2,d/2
        ring = [(-a+c,b),(a-c,b),(a,b-c),(a,-b+c),(a-c,-b),(-a+c,-b),(-a,-b+c),(-a,b-c)]
        rings.append([(x+u,y,z+v) for u,v in ring])
    for low,high,ink in zip(rings,rings[1:],sides):
        for i in range(8):
            j=(i+1)%8
            m.face([low[i],low[j],high[j],high[i]],ink[i] if isinstance(ink,list) else ink)
    for r in (rings[0][::-1], rings[-1]):
        xs,_,zs=zip(*r)
        m.face(r,cap,[((x-min(xs))/(max(xs)-min(xs)),(z-min(zs))/(max(zs)-min(zs))) for x,_,z in r])


def counter():
    m=Mesh("Lane one • conveyor and packing bench")
    # Recessed plinth and customer-side panels. The packing cubby opens toward staff.
    m.box((0,.065,0),(3.96,.13,.71),"iron")
    m.box((0,.49,-.345),(4.1,.76,.11),"oxblood")
    for x,w in [(-2.005,.09),(-.99,.09),(.53,2.99)]:
        m.box((x,.49,.035),(w,.76,.73),"oxblood")
    m.box((-1.50,.18,.05),(.94,.07,.69),"steel")
    m.box((-1.50,.51,.01),(.94,.038,.65),"enamel")
    for x in (-.48,.52,1.52):
        m.box((x,.48,.403),(.969,.68,.012),"oxblood")
        m.box((x+.34,.75,.417),(.15,.025,.024),"iron")
    for x in (-1.96,-.97,.02,1.01,2.005):
        m.box((x,.48,-.402),(.022,.71,.014),"steel")
    m.box((0,.22,-.417),(4.10,.063,.034),"iron")
    m.face([(.84,.43,-.405),(.21,.43,-.405),(.21,.75,-.405),(.84,.75,-.405)],"badge")
    shell(m,[(0,.86,0,4.17,.89,.05),(0,.891,0,4.25,.96,.06),
             (0,.932,0,4.25,.96,.06),(0,.949,0,4.23,.94,.056)],["iron","steel","enamel"],"stone")
    # Flush work surfaces. The central work zone stays continuously supported.
    for x,w,ink in [(-1.51,1.16,"steel"),(-.37,1.11,"stone"),(1.125,1.85,"belt")]:
        shell(m,[(x,.949,0,w,.865,.023),(x,.955,0,w,.865,.023)],["iron"],ink)
    for x in (.242,2.007):
        m.box((x,.953,0),(.019,.004,.82),"steel")
    return m


def drawer():
    m=Mesh("Till pedestal • locking cash drawer and thermal printer")
    shell(m,[(0,0,0,.39,.30,.012),(0,.018,0,.42,.32,.015),
             (0,.097,0,.42,.32,.015),(0,.11,0,.406,.312,.012)],["iron","enamel","steel"],"enamel")
    m.box((0,.061,.161),(.384,.066,.012),"iron")
    m.box((0,.064,.169),(.369,.047,.009),"steel")
    m.box((-.043,.071,.175),(.15,.009,.007),"iron")
    m.box((.138,.063,.175),(.022,.019,.008),"enamel")
    m.box((.138,.064,.180),(.003,.010,.003),"iron")
    # Separate printer feet sit on the same countertop as the till.
    shell(m,[(.319,0,.021,.155,.21,.008),(.319,.018,.021,.168,.222,.012),
             (.319,.101,.016,.168,.228,.015),(.319,.161,-.004,.153,.168,.022)],
          ["iron","enamel","enamel"],"enamel")
    m.box((.316,.163,.012),(.118,.004,.019),"iron")
    # Bent strip, with thickness and two printed sides.
    for lo,hi in [((.164,.012),(.188,.001)),((.188,.001),(.206,-.020))]:
        y,z=lo; Y,Z=hi
        a,b,c,d=[(.277,y,z),(.355,y,z),(.355,Y,Z),(.277,Y,Z)]
        m.face([a,b,c,d],"receipt")
        m.face([d,c,b,a],"stone")
    m.front(.26,.03,.372,.074,.133,"hardware")
    return m


def bay():
    m=Mesh("Double sided slotted gondola bay")
    m.box((0,.071,0),(.79,.142,1.196),"iron")
    # Map the punched steel in nearly square patches, with shared edges between patches.
    m.box((0,.94,0),(.041,1.70,1.219),"enamel")
    for side in (-1,1):
        for column in range(5):
            for row in range(7):
                z=-.61+column*.244
                y=.09+row*1.7/7
                x=side*.021
                p=[(x,y,z+.244),(x,y,z),(x,y+1.7/7,z),(x,y+1.7/7,z+.244)]
                m.face(p if side>0 else p[::-1],"peg")
    for z in (-.59,.59):
        m.box((0,.90,z),(.060,1.80,.045),"steel")
    m.box((0,1.78,0),(.066,.04,1.225),"enamel")
    for height,reach in [(.193,.4535),(.583,.412),(.989,.38),(1.395,.35)]:
        m.box((0,height-.022,0),(2*reach,.044,1.225),"enamel",front="steel")
        for side in (-1,1):
            x=side*(reach-.010)
            m.box((x,height-.021,0),(.020,.047,1.225),"steel")
            m.box((x+side*.008,height-.021,0),(.006,.026,1.218),"iron")
            for z in (-.39,.18):
                # Tickets sit in the rail and face out into each aisle.
                outer=side*(reach+.0015)
                points=[(outer,height-.040,z+.058),(outer,height-.040,z-.058),
                        (outer,height-.002,z-.058),(outer,height-.002,z+.058)]
                m.face(points if side==1 else points[1::-1]+points[3:1:-1],"ticket")
            if height>.2:
                for z in (-.53,.53):
                    # Folded triangular cantilever under each shelf, capped on both faces.
                    a=(side*.027,height-.172,z); b=(side*.027,height-.044,z)
                    c=(side*(reach-.036),height-.044,z)
                    p=[a,b,c] if side<0 else [c,b,a]
                    q=[(u,v,w+.018) for u,v,w in p]
                    m.face(p[::-1],"steel",[(0,1),(1,0),(0,0)])
                    m.face(q,"steel",[(0,0),(1,0),(0,1)])
                    for i in range(3):
                        j=(i+1)%3
                        m.face([p[i],p[j],q[j],q[i]],"steel")
    return m


def oats():
    m=Mesh("Ridge oats • tuck-end carton")
    m.box((0,.142,0),(.192,.284,.078),"carton_side",front="bran",top="fold")
    m.box((0,.285,-.010),(.190,.002,.056),"fold")
    return m


def soup():
    m=Mesh("Harvest soup • rolled seam tin")
    profile=[(.049,0),(.053,.004),(.053,.010),(.050,.012),(.050,.127),
             (.053,.130),(.053,.136),(.049,.137),(.046,.133)]
    for i,(lo,hi) in enumerate(zip(profile,profile[1:])):
        for k in range(12):
            def vertex(ring, step):
                r,y=ring
                angle=(step-2)*math.tau/12
                return (r*math.sin(angle),y,r*math.cos(angle))
            points=[vertex(lo,k),vertex(lo,k+1),vertex(hi,k+1),vertex(hi,k)]
            if i==3:
                sector=k%6
                u,v=sector/4,(sector+1)/4
                if sector>=4: u,v=.01,.04
                m.face(points,"soup",[(u,1),(v,1),(v,0),(u,0)])
            else:
                m.face(points,"steel")
    for radius,y,flip in [(.049,0,True),(.046,.133,False)]:
        points=[(radius*math.sin(i*math.tau/12),y,radius*math.cos(i*math.tau/12)) for i in range(12)]
        # The upper lid faces +Y.
        if flip: points.reverse()
        m.face(points,"steel",[(.5+x/(2*radius),.5+z/(2*radius)) for x,_,z in points])
    m.box((0,.134,-.011),(.016,.002,.033),"iron")
    return m


def chips():
    m=Mesh("Salted kettle chips • gusseted pillow pouch")
    panel=["crisps_upper","fold","fold","fold","carton_side","fold","fold","fold"]
    shell(m,[(0,0,0,.142,.049,.012),(0,.027,0,.162,.076,.020),
             (.003,.113,0,.169,.087,.025),(-.003,.197,-.002,.153,.024,.009),
             (-.003,.213,-.002,.155,.013,.005)],["foil",["crisps_lower",*panel[1:]],panel,"foil"],"foil")
    return m


def fixture_scene():
    scene=Scene()
    scene.data["asset"]["generator"]="Marlow's Market fixture workshop"
    scene.data["images"]=[{"uri":ATLAS}]
    scene.data["materials"]=scene.data["materials"][:1]
    scene.data["materials"][0]["name"]="Market painted surfaces"
    return scene


def stocked_bay():
    scene=fixture_scene()
    root=scene.node("stocked_gondola",scene.mesh(bay()))
    cartons=scene.mesh(oats())
    cans=scene.mesh(soup())
    bags=scene.mesh(chips())
    # Small mixed facings; only the front row remains in places.
    for side in (-1,1):
        yaw=side*math.pi/2
        for kind,level,x,stations in [
            (cartons,.193,.26,[-.40,-.196,.09,.294]),
            (cans,.583,.30,[-.44,-.326,-.212,.14,.254,.368]),
            (bags,.989,.26,[-.38,-.166,.18]),
            (cartons,1.395,.22,[-.34,-.133,.22])]:
            positions=stations if side==1 else stations[1:]
            for index,z in enumerate(positions):
                scene.node(f"Stock_{side}_{kind}_{level}_{index}",kind,root,
                           (side*(x+.009*(index%2)),level,z),yaw+.035*((index%3)-1))
    return scene


if __name__ == "__main__":
    OUT.mkdir(parents=True,exist_ok=True)
    mesh.SIZE=256
    paint(OUT/ATLAS)
    for name,make in [("lane_counter",counter),("till_drawer",drawer),("gondola_bay",bay),
                      ("ridge_oats",oats),("harvest_soup",soup),("kettle_chips",chips)]:
        scene=fixture_scene()
        scene.node(name,scene.mesh(make()))
        scene.save(OUT/(name+".glb"))
    stocked_bay().save(OUT/"gondola_stocked.glb")
