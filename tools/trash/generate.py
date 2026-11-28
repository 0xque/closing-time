"""Generate Marlow's trash props in metres. Run with Python and Pillow."""
import math
import sys
from pathlib import Path
from random import Random

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/cooler"))
import atlas
import mesh
from atlas import patch, place, shade, text
from mesh import Mesh, Scene

OUT = ROOT / "assets/models/trash"
OUT.mkdir(parents=True, exist_ok=True)
atlas.IMAGE = Image.new("RGB", (256, 256))
mesh.SIZE = 256


def enamel(name, cell, base, shape=(1, 1), rust=True):
    tile, d, r = patch(name, cell, base, 5, 2, shape)
    w, h = tile.size
    for _ in range(w * h // 32):
        x, y = r.randrange(w), r.randrange(h)
        d.line((x, y, x + r.choice([0, 1, 2]), y + r.randrange(2, 8)),
               fill=shade(base, r.choice([-9, -6, 4, 9])))
    if rust:
        for _ in range(w * 3):
            x, y = r.randrange(w), r.randrange(h)
            if min(x, w-1-x, (h-y)*.45, y) > r.randrange(1, 9):
                continue
            d.line((x,y,x+r.randrange(1,5),y),fill=r.choice([(99,74,52),(111,92,71),(145,129,103)]))
        for x in (3, w-5):
            for y in (4, h-7):
                d.rectangle((x,y,x+1,y+1),fill=shade(base,-30))
                d.point((x,y), fill=shade(base,42))
    if name in ("putty","sage"):
        # Abraded skirt and rain runs follow gravity down each painted panel.
        for x in range(w):
            depth = int(2 + 1.5*math.sin(x*.17) + r.random()*3)
            d.line((x,h-depth,x,h-1),fill=shade(base,-r.randint(20,38)))
        for _ in range(w//2):
            x,y = r.randrange(w),r.choice([r.randrange(h//8),r.randrange(h//2,h)])
            for dy in range(r.randrange(3,15)):
                if y+dy < h:
                    c = tile.getpixel((x,y+dy))
                    d.point((x,y+dy),fill=shade(c,-max(2,15-dy)))
    place(name,tile)


def paint():
    enamel("putty",(0,0),(138,131,112),(1,2))
    enamel("sage",(1,0),(60,83,65),(2,2))
    enamel("flap",(3,0),(144,138,121))
    enamel("rim",(3,1),(108,103,87))
    enamel("rails",(0,2),(70,89,71))
    enamel("iron",(1,2),(73,71,62))
    enamel("lid",(2,2),(55,57,52),rust=False)
    enamel("rubber",(3,2),(36,36,32),rust=False)
    # A continuous circumferential print follows the pleats up to the gathered neck.
    tile,d,r = patch("film",(0,3),(46,45,43),2,0,(3,1))
    w,h = tile.size
    for i in range(48):
        x = r.randrange(w)
        y = r.randrange(0,53)
        lean = r.randrange(-8,9)
        length = r.randrange(6,24)
        ink = r.choice([(52,51,49),(58,57,55),(37,36,35),(65,63,60)])
        d.polygon([(x,y),(x+lean,y+length),(x+lean+2,y+length-2)],fill=ink)
    place("film",tile)
    tile,d,r = patch("service",(3,3),(183,175,146),4,1)
    d.rectangle((2,2,57,57),outline=(65,74,59),width=2)
    d.rectangle((5,5,54,24),fill=(54,71,58))
    for i in range(3):
        x=11+i*12
        d.polygon([(x,19),(x+7,9),(x+13,9),(x+6,19)],fill=(199,192,164))
    text(d,(30,28),"MARLOW",(55,64,52),centered=True)
    text(d,(30,39),"REFUSE",(55,64,52),centered=True)
    d.line((9,49,50,49),fill=(88,90,72))
    for _ in range(90):
        d.point((r.randrange(60),r.randrange(60)),fill=(156,151,127))
    place("service",tile)
    atlas.IMAGE.save(OUT/"trash_atlas.png")


def scene():
    s=Scene()
    s.data["asset"]["generator"]="Marlow Market trash prop source"
    s.data["images"][0]["uri"]="trash_atlas.png"
    s.data["materials"]=s.data["materials"][:1]
    s.data["materials"][0]["name"]="MarlowPaintAndPlastic"
    return s


def contour(w,d,y,c,offset=0):
    x,z=w/2,d/2
    return [(a,y,b+offset) for a,b in [(-x+c,z),(x-c,z),(x,z-c),(x,-z+c),
                                        (x-c,-z),(-x+c,-z),(-x,-z+c),(-x,z-c)]]


def shell(m, levels, paints, cap, skip_front=False, center_x=0, caps=(True, True)):
    rings = [[(x + center_x, y, z) for x, y, z in contour(*level)] for level in levels]
    for j,(lo,hi) in enumerate(zip(rings,rings[1:])):
        for i in range(8):
            if skip_front and i==0:
                continue
            k=(i+1)%8
            m.face([lo[i],lo[k],hi[k],hi[i]],paints[j])
    for capped, row in zip(caps, [rings[0][::-1], rings[-1]]):
        if not capped:
            continue
        xs, _, zs = zip(*row)
        m.face(row, cap, [((x-min(xs))/(max(xs)-min(xs)), (z-min(zs))/(max(zs)-min(zs)))
                          for x,_,z in row])


def bin_model():
    s=scene()
    body=Mesh("Rolled enamel cabinet")
    shell(body,[(.37,.35,0,.024),(.382,.362,.035,.024),(.416,.388,.53,.026)],
          ["rim","putty"],"rim")
    shell(body,[(.436,.411,.523,.026),(.446,.42,.54,.027),(.443,.417,.574,.026)],
          ["rim","flap"],"rim")
    shell(body,[(.432,.404,.574,.025),(.365,.234,.767,.03,-.034)],
          ["putty"],"flap",True)
    # Four strips surround the swinging flap, leaving a recessed dark reveal.
    def panel(x,t,depth=0):
        return (x,.574+.193*t,.202-.119*t+depth)
    def strip(x0,x1,t0,t1,paint,depth=0):
        body.face([panel(x0,t0,depth),panel(x1,t0,depth),panel(x1,t1,depth),panel(x0,t1,depth)],paint)
    body.face([panel(-.191,0),panel(-.141,0),panel(-.141,1),panel(-.1525,1)],"flap")
    body.face([panel(.141,0),panel(.191,0),panel(.1525,1),panel(.141,1)],"flap")
    strip(-.141,.141,0,.08,"rim")
    strip(-.141,.141,.91,1,"flap")
    strip(-.141,.141,.08,.91,"rubber",-.005)
    strip(-.133,.133,.14,.88,"flap")
    body.box((0,.733,.108),(.263,.009,.011),"rim")
    root=s.node("IndoorBin",s.mesh(body))
    liner=Mesh("Liner cuff")
    # Uneven folded-over liner caught below the hood lip.
    ring=contour(.426,.400,.519,.024)
    top=contour(.426,.400,.534,.024)
    for i,p in enumerate(ring):
        k=(i+1)%8
        q=ring[k]
        low=(.49*p[0]+.51*q[0],.506+(i%3)*.003,.49*p[2]+.51*q[2])
        liner.face([p,low,q,top[k],top[i]],"rubber",[(0,1),(.51,1),(1,1),(1,0),(0,0)])
    s.node("LinerCuff",s.mesh(liner),root)
    s.save(OUT/"indoor_bin.glb")


def bag_model():
    s=scene()
    bag=Mesh("Tied liner")
    n=16
    rng=Random(913)
    bulk=[rng.uniform(.89,1.08) for _ in range(n)]
    rings=[]
    profile=[(0,.099),(.026,.148),(.105,.166),(.179,.15),(.259,.107),
             (.317,.046),(.342,.017),(.351,.027),(.364,.023),(.369,.016)]
    for j,(height,radius) in enumerate(profile):
        ring=[]
        for i in range(n):
            a=math.tau*i/n+.065*math.sin(j*1.2+i*.7)
            fold=(1 if i%2 else .81) if j in (3,4,5,6) else 1
            r=radius*bulk[i]*fold
            y=height+(min(radius,.08)*.11*math.sin(i*3+j) if j>0 else 0)
            ring.append((r*math.sin(a)+.018*(height/.37)**2,y,r*.72*math.cos(a)))
        rings.append(ring)
    for j,(lo,hi) in enumerate(zip(rings,rings[1:])):
        for i in range(n):
            k=(i+1)%n
            pts=[lo[i],lo[k],hi[k],hi[i]]
            uv=[(i/n,1-j/10),((i+1)/n,1-j/10),((i+1)/n,1-(j+1)/10),(i/n,1-(j+1)/10)]
            for tri in [(0,1,2),(0,2,3)]:
                bag.face([pts[t] for t in tri],"film",[uv[t] for t in tri])
    for ring in [rings[0][::-1],rings[-1]]:
        bag.face(ring,"film",[(.5+x,.5+z) for x,_,z in ring])
    for sign in [-1,1]:
        base=(.018,.361,0)
        tip=(.018+sign*.074,.397 if sign>0 else .403,.025*sign)
        outer=(.018+sign*.064,.38,-.025)
        back=(.018+sign*.038,.396,.027)
        for face in [(base,outer,tip),(base,tip,back),(back,tip,outer),(outer,base,back)]:
            pts=list(face)
            if sign<0: pts.reverse()
            bag.face(pts,"film",[(0,1),(.4,0),(1,0)])
    s.node("TiedBag",s.mesh(bag))
    s.save(OUT/"tied_bag.glb")


def dumpster_model():
    s=scene()
    body=Mesh("Welded refuse hopper")
    for x in [-.71,.71]:
        body.box((x,.052,0),(.13,.104,1.08),"iron")
    shell(body,[(1.78,1.06,.101,.045),(1.89,1.31,.32,.048),(2.0,1.38,1.24,.05)],
          ["rails","sage"],"iron", caps=(True, False))
    shell(body,[(2.035,1.412,1.214,.045),(2.054,1.43,1.276,.045)],["rails"],"rubber", caps=(False, False))
    # The folded rim returns into the hopper. Both lids can swing clear of the opening.
    outside = contour(2.054, 1.43, 1.276, .045)
    inside = contour(1.928, 1.306, 1.276, .041)
    floor = contour(1.70, 1.0, .146, .038)
    for i in range(8):
        k = (i+1)%8
        body.face([outside[i],outside[k],inside[k],inside[i]],"rails")
        body.face([inside[i],inside[k],floor[k],floor[i]],"iron")
    body.face(floor,"iron",[(.5+x/1.7,.5+z) for x,_,z in floor])
    for x in [-.89,-.39,.39,.89]:
        body.box((x,.762,.669),(.049,.89,.054),"rails")
    body.box((0,.329,.648),(1.84,.053,.045),"rails")
    body.box((0,.895,.687),(.49,.271,.019),"iron",front="service")
    # Side pockets have an open tunnel from front to rear for the lifting forks.
    for side in [-1,1]:
        x=side*1.002
        for y in [.592,.742]:
            body.box((x,y,.012),(.142,.025,.91),"rails")
        body.box((side*1.063,.667,.012),(.024,.132,.91),"sage")
    root=s.node("SteelDumpster",s.mesh(body))
    for side,label in [(-1,"Left"),(1,"Right")]:
        lid=Mesh(label+" pressed lid")
        shell(lid,[(.994,1.39,.004,.027,.668),(.994,1.39,.043,.027,.668),
                   (.966,1.345,.066,.027,.668)],["rubber","lid"],"lid")
        for x in [-.34,-.17,0,.17,.34]:
            shell(lid,[(.061,1.08,.065,.012,.65),(.037,1.03,.091,.012,.65)],["lid"],"lid",center_x=x)
        for x in [-.30,.30]:
            body_x=side*.504+x
            hinge=Mesh("Hinge strap")
            hinge.box((body_x,1.288,-.66),(.117,.062,.11),"iron")
            s.node(label+("PinA" if x<0 else "PinB"),s.mesh(hinge),root)
        for x in [-.09,.09]:
            lid.box((x,.078,1.28),(.03,.055,.032),"rubber")
        lid.box((0,.105,1.28),(.208,.024,.035),"rubber")
        s.node(label+"LidHinge",s.mesh(lid),root,(side*.504,1.267,-.666))
    s.save(OUT/"steel_dumpster.glb")


if __name__=="__main__":
    paint()
    bin_model()
    bag_model()
    dumpster_model()
