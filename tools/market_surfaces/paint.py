"""Paint repeating surfaces in sRGB. All distances here are texels."""
import numpy as np
from PIL import Image, ImageDraw

SIZE = 256


def field(rng, cells):
    # Interpolate on a torus so the last sample blends back into the first.
    p = np.arange(SIZE) * cells / SIZE
    i = p.astype(int)
    f = p - i
    f = f * f * (3 - 2 * f)
    samples = rng.uniform(-1, 1, (cells, cells))
    along = samples[:, i] * (1 - f) + samples[:, (i + 1) % cells] * f
    return along[i] * (1 - f[:, None]) + along[(i + 1) % cells] * f[:, None]


def surface(base, tone):
    return Image.fromarray(np.uint8(np.clip(np.array(base) + tone[:, :, None], 0, 255)))


def tiles(out, name, staff):
    rng = np.random.default_rng(505 if staff else 405)
    y, x = np.indices((SIZE, SIZE))
    ix, iy = x // 64, y // 64
    shade = rng.uniform(-5, 5, (4, 4))[iy, ix]
    shade += field(rng, 12) * 3 + field(rng, 44) * 2 + rng.normal(0, 2, shade.shape)
    px, py = x % 64, y % 64
    joint = (px == 0) | (py == 0)
    shade[joint] -= 24
    shade[(px == 1) | (py == 1)] -= 6
    shade[(px == 63) | (py == 63)] += 3
    img = surface((151, 137, 114) if staff else (167, 156, 138), shade)
    pen = ImageDraw.Draw(img)
    for _ in range(28 if staff else 17):
        x, y = rng.integers(3, 248, 2)
        col = tuple(max(0, c - 8) for c in img.getpixel((x, y)))
        pen.line((x, y, x + rng.integers(2, 8), y - rng.integers(0, 3)), fill=col)
    img.save(out / (name + ".png"))


def paint(out):
    tiles(out, "sales_linoleum", False)
    tiles(out, "staff_quarry", True)
    rng = np.random.default_rng(311)
    y, x = np.indices((SIZE, SIZE))
    row = y // 16
    offset = x + (row % 2) * 16
    per_brick = rng.normal(0, 6, (16, 8))[row, (offset // 32) % 8]
    mineral = field(rng, 18) * 8 + field(rng, 62) * 6 + rng.normal(0, 4, x.shape)
    brick = np.array(surface((135, 72, 52), mineral + per_brick))
    joint = (y % 16 == 0) | (offset % 32 == 0)
    brick[joint] = np.array(surface((102, 91, 77), mineral * .55))[joint]
    dark = ((y % 16 == 1) | (offset % 32 == 1)) & ~joint
    brick[dark] -= 10
    Image.fromarray(brick).save(out / "kiln_brick.png")

    grain = field(rng, 9) * 6 + field(rng, 45) * 4 + rng.normal(0, 4, x.shape)
    pores = (rng.random(x.shape) < .021) * rng.uniform(8, 25, x.shape)
    surface((149, 140, 121), grain - pores).save(out / "cast_concrete.png")

    # Aggregate stays visible through shallow damp areas; use the same wet mask
    # for albedo and roughness to avoid uniform gloss on the entire lot.
    wet = np.clip((field(rng, 4) + .21 * field(rng, 17) - .24) * 2.2, 0, 1)
    grit = rng.normal(0, 3, x.shape) + 2 * field(rng, 51)
    aggregate = (rng.random(x.shape) < .045) * rng.uniform(4, 13, x.shape)
    surface((74, 70, 65), grit + aggregate - 6 * wet).save(out / "lot_tar.png")
    Image.fromarray(np.uint8(208 - 77 * wet + np.clip(grit, -8, 8))).save(out / "lot_rough.png")

    # Atlas rows: curb paint, taller bollard paint, rolled galvanised steel,
    # weathered jamb steel, ribbed rubber, and brushed edge extrusion.
    sheet = Image.new("RGB", (256, 256))
    for top, height, base, kind in [
        (0, 48, (169, 130, 52), "curb"), (48, 64, (158, 121, 56), "post"),
        (112, 64, (137, 131, 116), "slat"), (176, 32, (100, 94, 79), "rail"),
        (208, 32, (66, 61, 52), "rubber"), (240, 16, (132, 124, 103), "lip")
    ]:
        sy, sx = np.indices((height, SIZE))
        noise = grain[:height].copy()
        color = np.array(base) + noise[:, :, None]
        flecks = field(rng, 55)[:height] + rng.uniform(-.55, .55, sy.shape)
        ends = (sy / (height - 1)) ** 4 + (1 - sy / (height - 1)) ** 5
        if kind in ("curb", "post"):
            worn = flecks + ends * .75 > .74
            undercoat = (106, 101, 86) if kind == "curb" else (99, 80, 60)
            color[worn] = np.array(undercoat) + noise[worn, None]
        elif kind == "slat":
            color += np.choose(sy % 8, [-28, -10, 9, 5, 1, -1, -6, -23])[:, :, None]
            rust = flecks + (1 - sy / height) ** 5 * .32 > 1.17
            color[rust] = np.array((113, 83, 61)) + noise[rust, None]
        elif kind == "rubber":
            color += np.choose(sy % 4, [-13, -5, 8, 4])[:, :, None]
        sheet.paste(Image.fromarray(np.uint8(np.clip(color, 0, 255))), (0, top))
    sheet.save(out / "approach_trim.png")

# Hand-lettered enamel. Coordinates describe the centre of each brush stroke.
GLYPHS = {
    "M": [[(1,10),(1,0),(4,5),(7,0),(7,10)]],
    "A": [[(0,10),(3.1,0),(4.9,0),(8,10)],[(1.7,6.5),(6.3,6.5)]],
    "R": [[(1,10),(1,0),(5.4,0),(7,1.4),(7,4),(5.4,5.3),(1,5.3)],[(4.3,5.4),(7.6,10)]],
    "L": [[(1,0),(1,10),(7,10)]],
    "O": [[(2.8,0),(5.2,0),(7,1.8),(7,8.2),(5.2,10),(2.8,10),(1,8.2),(1,1.8),(2.8,0)]],
    "W": [[(0,0),(1.6,10),(2.5,10),(4,4.8),(5.5,10),(6.5,10),(8,0)]],
    "'": [[(4.8,0),(4.6,1.7),(3.4,3)]],
    "S": [[(7,1.8),(5.6,0),(2.5,0),(1,1.5),(1,3.7),(6.7,6.4),(6.8,8.5),(5.3,10),(2.4,10),(.9,8.4)]],
    "K": [[(1,0),(1,10)],[(7.3,0),(1.4,5.7)],[(3.3,4.3),(7.3,10)]],
    "E": [[(7,0),(1,0),(1,10),(7,10)],[(1,5),(6,5)]],
    "T": [[(.4,0),(7.6,0)],[(4,0),(4,10)]],
    "C": [[(7,1.7),(5.6,0),(2.6,0),(1,1.8),(1,8.2),(2.6,10),(5.6,10),(7,8.3)]],
    "F": [[(7,0),(1,0),(1,10)],[(1,5),(6,5)]],
}
LETTERS = "MARLOW'SKET"


def lettering(out):
    rng = np.random.default_rng(303)
    atlas = Image.new("RGB", (256, 256), (82, 45, 34))

    def letter(draw, char, origin, sx, sy, width, ink):
        for path in GLYPHS[char]:
            points = [(round(origin[0]+x*sx), round(origin[1]+y*sy)) for x,y in path]
            draw.line(points, fill=ink, width=width, joint="curve")

    for i, char in enumerate(LETTERS):
        x, y = i % 4 * 64, i // 4 * 64
        noise = rng.normal(0,3,(64,64)) + field(rng,30)[:64,:64]*4
        face = surface((141 + (i%3)*3,47,38),noise)
        draw = ImageDraw.Draw(face)
        draw.rectangle((2,2,61,61),outline=(100,44,34))
        draw.line([(4,59),(4,4),(59,4)],fill=(168,67,48))
        letter(draw,char,(16,11),3.9,4.1,6,(225,213,177))
        for u,v in [(6,6),(57,57)]:
            draw.point((u,v),fill=(117,88,65))
        for _ in range(19):
            u,v = rng.integers(3,61,2)
            if u<9 or v>53:
                draw.line((u,v,u+1,v),fill=(148,108,79))
        atlas.paste(face,(x,y))
    card = surface((212,186,138),rng.normal(0,2,(64,256)))
    pen = ImageDraw.Draw(card)
    pen.rectangle((3,3,252,60),outline=(131,105,70),width=2)
    for i, char in enumerate("COFFEE"):
        letter(pen,char,(13+i*28,14),2.55,3.45,4,(70,52,37))
    ink=(82,59,40)
    pen.line([(197,30),(201,43),(208,46),(219,46),(226,41),(228,30),(197,30)],fill=ink,width=3)
    pen.line([(228,31),(236,31),(235,37),(227,39)],fill=ink,width=3)
    pen.line((194,50,233,50),fill=ink,width=2)
    for u in (208,216):
        pen.line([(u,26),(u+2,21),(u-1,18),(u+2,13)],fill=ink,width=2)
    atlas.paste(card,(0,192))
    atlas.save(out / "enamel_print.png")
