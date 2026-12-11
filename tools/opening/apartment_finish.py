"""Rebuild the three deterministic apartment texture sources. No reference pixels."""
from math import cos, pi, sin
from pathlib import Path
from random import Random

from PIL import Image, ImageDraw

OUT = Path(__file__).resolve().parents[2] / 'assets/materials/opening'
RNG = Random(20061124)
TAU = 2 * pi


def texture(size, base, fn):
    img = Image.new('RGB', (size, size))
    img.putdata([
        tuple(max(0, min(255, c + shift)) for c in base)
        for y in range(size)
        for x in range(size)
        for shift in [round(fn(x, y, size))]
    ])
    return img


def gypsum(x, y, n):
    # Near-isotropic clouds, not directional stripes that resemble wood grain.
    return (1.7*cos(TAU*x/n) + 1.3*sin(TAU*y/n)
            + 1.6*cos(TAU*(2*x+3*y)/n) + 1.0*cos(TAU*(5*x-2*y)/n)
            + RNG.choice((-2, -1, 0, 0, 0, 1, 2)))


def loop_pile(x, y, n):
    col = (x + (y//4 % 2)*2) % 4
    row = y % 4
    return (2.1*cos(TAU*(2*x+y)/n) + (2 if row in (1, 2) and col in (0, 1, 2) else -2)
            + RNG.choice((-2, -1, 0, 0, 1, 2)))


def woven(x, y, n):
    return .9*cos(TAU*(x+2*y)/n) + ((x+y)%2)*2 + RNG.choice((-2, 0, 0, 0, 2))


def save(img, name):
    img.quantize(colors=72, dither=Image.Dither.NONE).save(OUT / name, optimize=True)


def main():
    save(texture(512, (166, 170, 157), gypsum), 'apartment_night_plaster.png')
    save(texture(512, (66, 76, 79), loop_pile), 'apartment_night_carpet.png')
    rug = texture(384, (90, 105, 96), woven)
    draw = ImageDraw.Draw(rug)
    for inset, color, width in [
        (13, (60, 74, 69), 4), (23, (138, 138, 114), 4),
        (34, (75, 86, 74), 5), (48, (122, 127, 105), 3),
    ]:
        draw.rectangle((inset, inset, 383-inset, 383-inset), outline=color, width=width)
    for y in range(74, 330, 38):
        for x in range(74, 330, 38):
            draw.polygon(((x, y-8), (x+8, y), (x, y+8), (x-8, y)),
                         outline=(106, 120, 105), width=2)
    save(rug, 'apartment_night_rug.png')


if __name__ == '__main__':
    main()
