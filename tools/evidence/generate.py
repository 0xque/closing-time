"""Rebuild the three desk records in metres. Run from any directory with Python + Pillow."""
import json
import math
import sys
import textwrap
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tools/cooler"))
from atlas import IMAGE, patch, place, shade, text
from mesh import Mesh, Scene

OUTPUT = ROOT / "assets/models/evidence"
STORY = json.loads((ROOT / "gameplay/story/data/production_story.json").read_text())
CLUES = {item["id"]: item for item in STORY["evidence"]}
INK = (57, 49, 43)
OXIDE = (130, 68, 58)


def cloth(name, cell, base, title="", shape=(2, 3)):
    tile, d, rng = patch(name, cell, base, 5, 2, shape)
    w, h = tile.size
    # Buckram weave, patches of exposed board along the edges, rubbed corners.
    for y in range(1, h, 3):
        for x in range(rng.randrange(4), w, 5):
            if rng.random() < .55:
                d.point((x, y), fill=shade(base, 9))
    for _ in range(8 * (w + h)):
        x, y = rng.randrange(w), rng.randrange(h)
        edge = min(x, w-1-x, y, h-1-y)
        if edge < rng.choice((1, 2, 3, 5, 7)) or (edge < 14 and rng.random() < .05):
            d.line((x, y, x+rng.randrange(1, 4), y+1), fill=rng.choice(
                [(148, 126, 93), (174, 147, 104), (108, 94, 76)]))
    if name == "oxblood":
        d.rectangle((13, 9, w-8, h-10), outline=(136, 96, 66))
        d.rectangle((16, 12, w-11, h-13), outline=(84, 57, 44))
        for y in (9, h-11):
            d.line((6, y, 6, y+2), fill=(181, 146, 91))
        for points in [[(w-27, 0),(w, 0),(w, 28)],[(w-28,h),(w,h-29),(w,h)]]:
            d.polygon(points, fill=(68, 53, 44))
            d.line((points[0],points[2] if points[1][1] == 0 else points[1]), fill=(165, 130, 82))
    if title:
        lines = title.upper().split()
        y = int(h * .29)
        if name == "oxblood":
            # Blind-tooled cartouche and rubbed gilt stamped into the cover.
            d.rectangle((21,y,w-15,y+38),outline=(153,111,75))
            d.rectangle((23,y+2,w-17,y+36),outline=(76,46,38))
            for i,line in enumerate(lines):
                text(d,(w//2+3,y+8+i*15),line,(207,171,114),centered=True)
        else:
            card = (202,182,142)
            d.rectangle((10,y,w-8,y+48),fill=(80,70,53))
            d.rectangle((11,y+1,w-9,y+46),fill=card)
            d.rectangle((14,y+4,w-12,y+43),outline=shade(card,-24))
            for i,line in enumerate(lines):
                text(d,(w//2+1,y+8+i*18),line,INK,scale=2,centered=True)
    place(name,tile)


def stationery():
    for name,cell,key in [("notes",(0,3),"evan_notebook"),("form",(2,3),"training_binder"),
                          ("copy",(4,3),"training_binder")]:
        tile,d,rng = patch(name,cell,(215,197,160),3,2,(2,3))
        w,h = tile.size
        if name == "notes":
            for y in range(18,h,10):
                d.line((0,y,w,y),fill=(157,160,148))
            d.line((13,0,13,h), fill=(180,125,111))
            y = 16
            for phrase in CLUES[key]["text"].split(". "):
                date, entry = phrase.split(": ")
                text(d,(18,y),date.upper(),OXIDE)
                for line in textwrap.wrap(entry,16):
                    y += 10
                    text(d,(18,y),line,INK)
                y += 20
        elif name == "form":
            title = CLUES[key]["text"].split("behind the ")[1].rstrip(".")
            for i,word in enumerate(title.upper().split()):
                text(d,(19,15+i*11),word,INK)
            d.rectangle((17,42,w-9,45),fill=OXIDE)
            for row in range(8):
                y = 56 + 15*row
                d.rectangle((19,y,25,y+6),outline=(130,118,96))
                d.line((31,y+6,w-10,y+6),fill=(168,154,128))
                if row < 5:
                    d.line([(19,y+3),(21,y+6),(27,y-2)],fill=INK,width=2)
            for y in (23,93,160):
                d.ellipse((5,y,10,y+6),fill=(89,81,66))
        else:
            words = CLUES[key]["text"].split("set of ")[1].split(",")[0].upper().split()
            for i,word in enumerate(words):
                text(d,(11,14+i*11),word,OXIDE)
            for y in range(42,h-8,12):
                d.line((9,y,w-9,y),fill=(162,148,129))
            for x in (9,53,82,w-9):
                d.line((x,42,x,h-12),fill=(161,142,119))
            d.line((0,h//2,w,h//2+2),fill=(175,154,129),width=2)
        if name == "notes":
            for angle in range(120,308,3):
                theta = math.radians(angle)
                x,y = int(w-3+29*math.cos(theta)),int(h-18+31*math.sin(theta))
                if 0 <= x < w and 0 <= y < h and rng.random() > .18:
                    d.line((x,y,x+1,y+2),fill=shade(tile.getpixel((x,y)),-20))
        place(name,tile)
    tile,d,rng = patch("foreedge",(6,3),(191,167,125),4,0,(2,1))
    for y in range(1,60,3):
        d.line((0,y,124,y),fill=shade((191,167,125),rng.randint(-45,18)))
    place("foreedge",tile)
    for name,cell,base in [("steel",(6,4),(143,137,121)),("brass",(7,4),(155,128,83)),
                           ("kraft",(6,5),(167,138,94)),("hinge",(7,5),(99,90,74))]:
        tile,d,rng = patch(name,cell,base,5,1)
        for i in range(52):
            x,y = rng.randrange(55),rng.randrange(58)
            d.line((x,y,x+rng.randrange(2,7),y),fill=shade(base,rng.randrange(-17,18)))
        place(name,tile)


def board(mesh, x, z, width, depth, bottom, thick, top, edge, underside=None, corner=.005):
    """Chamfered board/page slab with artwork cropped to the plan contour."""
    w,h = width/2, depth/2
    outline = [(-w+corner,h),(w-corner,h),(w,h-corner),(w,-h+corner),
               (w-corner,-h),(-w+corner,-h),(-w,-h+corner),(-w,h-corner)]
    low = [(x+a,bottom,z+b) for a,b in outline]
    high = [(a,b+thick,c) for a,b,c in low]
    uv = [(.5+a/width,.5+b/depth) for a,b in outline]
    mesh.face(high,top,uv)
    mesh.face(low[::-1],underside or edge,[(1-u,v) for u,v in uv[::-1]])
    for i in range(8):
        j = (i+1)%8
        mesh.face([low[i],low[j],high[j],high[i]],edge)


def wire(mesh,x,y,z,rx,ry,gauge,segments,sides,paint,advance=0):
    """Faceted elliptical ring, with optional helical advance along the binding."""
    def point(i,j):
        a,b = math.tau*i/segments, math.tau*j/sides
        return (x+(rx+gauge*math.cos(b))*math.cos(a),
                y+(ry+gauge*math.cos(b))*math.sin(a),
                z+advance*i/segments+gauge*math.sin(b))
    for i in range(segments):
        for j in range(sides):
            mesh.face([point(i,j),point(i+1,j),point(i+1,j+1),point(i,j+1)],paint)


def notebook():
    body = Mesh("Leaves and wire binding")
    board(body,0,0,.104,.164,0,.0023,"slate","hinge")
    board(body,.001,0,.099,.158,.0023,.0107,"notes","foreedge")
    for i in range(7):
        wire(body,-.049,.009,-.066+i*.021,.008,.009,.0013,8,4,"steel",.005)
    lid = Mesh("CoverHinge")
    board(lid,.0485,0,.103,.164,0,.0023,"slate","hinge","lining")
    return [(body,None),(lid,(-.0485,.0134,0))]


def ledger():
    book = Mesh("Case bound ledger")
    board(book,0,0,.176,.242,0,.0035,"oxblood","hinge")
    board(book,.001,-.0005,.166,.233,.0035,.021,"foreedge","foreedge")
    board(book,0,0,.176,.242,.0245,.0038,"oxblood","hinge")
    board(book,-.083,0,.014,.242,.001,.028,"leather","leather",corner=.002)
    for z in (-.089,-.079,.078,.088):
        book.box((-.083,.0297,z),(.012,.0012,.0017),"brass")
    return [(book,None)]


def folded_summary():
    # A slightly buckled fold and a dog-eared outer corner; 1.2 mm folded stock.
    copy = Mesh("FoldedCopy")
    left, right = -.181, -.031
    front, back = .0685, -.0685
    ridge = .0093
    a,b = (left,.0069,front),(right,.0069,front)
    c,d = (right,ridge,0),(left,ridge,0)
    e,f,g = (right,.0065,back+.018),(right-.018,.0065,back),(left,.0065,back)
    def uv(points):
        return [((x-left)/(right-left),(z-back)/(front-back)) for x,y,z in points]
    for face in [[a,b,c,d],[d,c,e,f,g]]:
        copy.face(face,"copy",uv(face))
        copy.face([(x,y-.0012,z) for x,y,z in reversed(face)],"kraft",uv(face[::-1]))
    perimeter = [a,b,c,e,f,g,d]
    for i, high in enumerate(perimeter):
        end = perimeter[(i+1)%len(perimeter)]
        copy.face([(high[0],high[1]-.0012,high[2]),(end[0],end[1]-.0012,end[2]),end,high],"foreedge")
    copy.face([f,(right-.015,.0095,back+.015),e],"foreedge",[(1,1),(.5,0),(0,0)])
    return copy


def binder():
    case = Mesh("Case, rail and three rings")
    for x in (-.105,.105):
        board(case,x,0,.19,.277,0,.0045,"lining","kraft","linen")
    board(case,0,0,.020,.277,.0004,.0042,"hinge","kraft")
    board(case,.001,0,.017,.252,.0046,.004,"steel","hinge",corner=.003)
    for z in (-.092,0,.092):
        wire(case,.007,.023,z,.018,.020,.0023,12,6,"steel")
    stack = Mesh("Punched checklist and index dividers")
    board(stack,.105,0,.17,.254,.0046,.013,"form","foreedge")
    for i,z in enumerate((-.073,0,.073)):
        board(stack,.184,z,.021,.037,.006+i*.003,.0015,"kraft","kraft",corner=.003)
    # Opaque diagonal pocket lip. The duplicate slides out above this lip on reading.
    case.face([(-.193,.010,.130),(-.02,.010,.130),(-.02,.010,.029),(-.193,.010,-.025)],"kraft")
    return [(case,None),(stack,None),(folded_summary(),(0,0,.050))]


def main():
    OUTPUT.mkdir(parents=True,exist_ok=True)
    cloth("slate",(0,0),(57,65,70),CLUES["evan_notebook"]["title"])
    cloth("oxblood",(2,0),(114,62,49),CLUES["ledger_copy"]["title"])
    cloth("linen",(4,0),(183,164,132),CLUES["training_binder"]["title"])
    cloth("lining",(6,0),(177,161,135),shape=(2,2))
    cloth("leather",(6,2),(90,53,41),shape=(2,1))
    stationery()
    IMAGE.convert("RGB").save(OUTPUT/"records.png")
    for key,parts in [("evan_notebook",notebook()),("ledger_copy",ledger()),("training_binder",binder())]:
        scene = Scene()
        scene.data["asset"]["generator"] = "Closing Time / tools/evidence/generate.py"
        scene.data["images"] = [{"uri":"records.png"}]
        scene.data["materials"] = [{"name":"Records","pbrMetallicRoughness":{
            "baseColorTexture":{"index":0},"roughnessFactor":.87,"metallicFactor":0}}]
        root = scene.node(key)
        for part,pos in parts:
            scene.node(part.name,scene.mesh(part),root,position=pos)
        for accessor in scene.data["accessors"]:
            if accessor["type"] in ("VEC2", "VEC3"):
                stride = 8 if accessor["type"] == "VEC2" else 12
                scene.data["bufferViews"][accessor["bufferView"]]["byteStride"] = stride
        scene.save(OUTPUT/(key+".glb"))
        print(key, sum(len(mesh.indices)//3 for mesh,pos in parts), "triangles")


if __name__ == "__main__":
    main()
