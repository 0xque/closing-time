"""Paint the fixture and stock sheet from primitives and the project's pixel lettering."""
from PIL import Image
import atlas
from atlas import patch, place, shade, text

CREAM = (231, 215, 171)
INK = (53, 55, 45)
RED = (142, 56, 43)


def paint(output):
    atlas.IMAGE = Image.new("RGB", (256, 256))
    surfaces = [
        ("oxblood", (137, 65, 52)), ("steel", (153, 148, 128)),
        ("enamel", (178, 169, 137)), ("iron", (75, 72, 62)),
        ("belt", (52, 55, 49)), ("stone", (187, 177, 151)),
        ("peg", (157, 147, 120)), ("badge", (218, 203, 165)),
        ("ticket", (220, 202, 160)), ("hardware", (91, 92, 78)),
        ("bran", (69, 105, 96)), ("fold", (151, 122, 81)),
        ("soup", (173, 77, 49)), ("crisps", (185, 137, 52)),
        ("foil", (162, 140, 84)), ("carton_side", (175, 168, 131))]
    for i, (name, base) in enumerate(surfaces):
        tile, d, rng = patch(name, (i % 4, i // 4), base, 4, 1)
        if name in ("oxblood", "steel", "enamel", "iron"):
            for _ in range(95):
                x = rng.randrange(60)
                y = rng.choice([rng.randrange(60), rng.randrange(54, 60)])
                d.line((x,y,x+rng.randrange(1,5),y), fill=shade(base,rng.choice([-25,18,32])))
        elif name == "peg":
            for y in range(4,60,8):
                for x in range(4,60,8):
                    d.rectangle((x,y,x+1,y+2),fill=(88,83,68))
                    d.point((x,y+3),fill=(189,181,150))
        elif name == "belt":
            for y in range(1,60,3):
                d.line((0,y,59,y),fill=shade(base,rng.randint(-7,4)))
        elif name == "badge":
            d.rectangle((1,2,58,57),outline=RED,width=2)
            d.rectangle((3,5,56,22),fill=RED)
            text(d,(30,10),"MARLOW'S",CREAM,centered=True)
            text(d,(30,27),"MARKET",INK,centered=True)
            for x in (17,26,35):
                d.polygon([(x,49),(x+5,40),(x+8,40),(x+3,49)],fill=RED)
        elif name == "ticket":
            d.rectangle((1,1,58,15),fill=RED)
            text(d,(30,4),"VALUE",CREAM,centered=True)
            text(d,(30,22),"1.29",INK,scale=2,centered=True)
            for x in range(5,54,2):
                d.line((x,43,x,54-rng.randrange(4)),fill=INK,width=rng.randrange(1,3))
        elif name == "hardware":
            for y in range(10,52,7):
                d.rectangle((8,y,51,y+2),fill=(45,46,40))
                d.line((8,y+3,51,y+3),fill=shade(base,26))
        elif name == "bran":
            d.polygon([(0,42),(59,32),(59,59),(0,59)],fill=(204,178,117))
            text(d,(30,5),"RIDGE",CREAM,centered=True)
            text(d,(30,16),"OATS",CREAM,scale=2,centered=True)
            for x in (17,27,37):
                d.line((x-3,55,x+4,33),fill=INK)
                for y in (38,43,48):
                    d.ellipse((x-4,y-4,x,y+2),fill=(146,94,47))
                    d.ellipse((x+1,y-5,x+6,y),fill=(244,222,159))
        elif name == "soup":
            d.rectangle((0,27,59,53),fill=CREAM)
            text(d,(30,7),"HARVEST",CREAM,centered=True)
            text(d,(30,18),"SOUP",CREAM,centered=True)
            d.ellipse((18,31,42,49),fill=RED)
            d.polygon([(25,31),(30,35),(35,30),(32,30),(31,26),(29,31)],fill=(67,89,55))
        elif name == "crisps":
            d.polygon([(0,10),(59,4),(59,26),(0,32)],fill=(118,62,46))
            text(d,(30,13),"KETTLE",CREAM,centered=True)
            for x,y in [(12,35),(27,37),(21,30)]:
                d.ellipse((x,y,x+18,y+12),fill=(230,195,111),outline=(147,99,58))
            text(d,(30,51),"SALTED",INK,centered=True)
        elif name == "carton_side":
            text(d,(30,5),"CONTENTS",INK,centered=True)
            for y in range(17,46,4):
                d.line((5,y,rng.randrange(34,56),y),fill=INK)
        elif name == "foil":
            for x in range(1,60,3):
                d.line((x,0,x,59),fill=shade(base,22))
        place(name,tile)
    # A secondary UV island in the carton information panel doubles as thermal print.
    x,y,_,_ = atlas.REGIONS["carton_side"]
    atlas.REGIONS["receipt"] = (x+3,y+16,53,31)
    x,y,w,h=atlas.REGIONS["crisps"]
    atlas.REGIONS["crisps_upper"]=(x,y,w,32)
    atlas.REGIONS["crisps_lower"]=(x,y+31,w,h-31)
    atlas.IMAGE.save(output)
