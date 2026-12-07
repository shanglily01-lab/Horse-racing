"""Side-view gallop loops. One file per saddle cloth."""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets"

SILKS = {
    1: ((236, 234, 226), (32, 26, 22)),
    2: ((28, 28, 32), (236, 228, 210)),
    3: ((164, 36, 32), (248, 236, 226)),
    4: ((32, 70, 148), (236, 240, 248)),
    5: ((214, 164, 36), (36, 24, 14)),
    6: ((28, 112, 62), (236, 244, 232)),
}

BAY = (96, 54, 32)
BAY_DARK = (62, 34, 20)
BAY_LIGHT = (128, 78, 48)
MANE = (38, 22, 16)
HOOF = (28, 18, 14)
SKIN = (214, 170, 136)

# Bob, then near-fore, far-fore, near-hind, far-hind.
# Each leg is (upper angle, lower angle). 0 points down, positive is forward.
POSES = [
    (-14, (62, 46), (50, 34), (-52, -30), (-40, -18)),
    (-6, (34, 16), (20, 6), (-16, 18), (-4, 32)),
    (4, (6, 2), (-8, 10), (10, 42), (22, 54)),
    (6, (-10, -4), (-20, -2), (32, 58), (44, 64)),
    (1, (-28, -14), (-14, -18), (50, 28), (36, 16)),
    (-4, (-40, -22), (-30, -10), (16, -6), (4, -18)),
    (-10, (-54, -28), (-42, -16), (-12, -26), (-22, -14)),
    (-14, (24, 50), (10, 38), (-40, -34), (-30, -22)),
]

FONT = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 22)


def limb(draw, x, y, upper, lower, upper_len, lower_len, width, color):
    hip = math.radians(upper)
    knee_x = x + math.sin(hip) * upper_len
    knee_y = y + math.cos(hip) * upper_len
    cannon = math.radians(lower)
    hoof_x = knee_x + math.sin(cannon) * lower_len
    hoof_y = knee_y + math.cos(cannon) * lower_len
    draw.line([(x, y), (knee_x, knee_y)], fill=color, width=width)
    draw.line([(knee_x, knee_y), (hoof_x, hoof_y)], fill=color, width=max(3, width - 2))
    draw.ellipse((hoof_x - 5, hoof_y - 2, hoof_x + 8, hoof_y + 5), fill=HOOF)


def draw_frame(number, frame_index):
    silk, ink = SILKS[number]
    bob, near_fore, far_fore, near_hind, far_hind = POSES[frame_index]
    image = Image.new("RGBA", (520, 280), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    y = 118 + bob

    draw.ellipse((120, 214, 360, 236), fill=(0, 0, 0, 36))

    limb(draw, 168, y + 28, *far_hind, 34, 32, 7, BAY_DARK)
    limb(draw, 292, y + 22, *far_fore, 32, 30, 7, BAY_DARK)

    flick = (-22, -8, 6, 14, 4, -10, -18, -24)[frame_index]
    draw.polygon(
        [
            (150, y + 10),
            (96 + flick, y - 8),
            (78 + flick, y + 36),
            (108 + flick // 2, y + 58),
            (146, y + 34),
        ],
        fill=MANE,
    )

    draw.ellipse((132, y + 2, 214, y + 62), fill=BAY)
    draw.ellipse((168, y + 6, 318, y + 58), fill=BAY)
    draw.ellipse((268, y - 2, 338, y + 52), fill=BAY)
    draw.polygon(
        [(292, y + 4), (352, y - 42), (334, y - 6), (276, y + 22)],
        fill=BAY,
    )
    draw.polygon(
        [(300, y - 8), (338, y - 36), (328, y + 2), (292, y + 8)],
        fill=MANE,
    )
    draw.ellipse((336, y - 62, 408, y - 18), fill=BAY)
    draw.polygon([(392, y - 46), (438, y - 34), (404, y - 22)], fill=BAY_LIGHT)
    draw.polygon([(348, y - 54), (358, y - 78), (372, y - 48)], fill=BAY)
    draw.ellipse((378, y - 46, 386, y - 38), fill=(22, 16, 12))

    limb(draw, 156, y + 36, *near_hind, 36, 34, 9, BAY)
    limb(draw, 304, y + 28, *near_fore, 34, 32, 9, BAY)

    # Crouched jockey. The cloth carries the post number.
    draw.rounded_rectangle((214, y + 8, 258, y + 40), radius=4, fill=silk)
    label = str(number)
    box = draw.textbbox((0, 0), label, font=FONT)
    draw.text(
        (236 - (box[2] - box[0]) / 2, y + 12),
        label,
        fill=ink,
        font=FONT,
    )
    draw.polygon(
        [(228, y + 14), (268, y - 8), (292, y - 22), (286, y - 4), (236, y + 6)],
        fill=silk,
    )
    draw.ellipse((286, y - 40, 318, y - 12), fill=silk)
    draw.ellipse((294, y - 28, 314, y - 12), fill=SKIN)
    draw.line([(274, y - 6), (332, y - 18)], fill=silk, width=6)

    return image.resize((260, 140), Image.Resampling.LANCZOS)


def to_palette(image):
    alpha = image.getchannel("A")
    solid = alpha.point(lambda value: 255 if value > 80 else 0)
    rgb = Image.new("RGB", image.size, (0, 0, 0))
    rgb.paste(image.convert("RGB"), mask=solid)
    palette = rgb.quantize(colors=254, method=Image.Quantize.MEDIANCUT)
    palette.paste(255, solid.point(lambda value: 255 if value == 0 else 0))
    return palette


def save_gif(number):
    frames = [to_palette(draw_frame(number, index)) for index in range(8)]
    path = OUT / f"horse-{number}.gif"
    frames[0].save(
        path,
        save_all=True,
        append_images=frames[1:],
        duration=80,
        loop=0,
        disposal=2,
        transparency=255,
        optimize=False,
    )
    return path


def save_sheet():
    sheet = Image.new("RGBA", (260 * 8, 140), (18, 72, 40, 255))
    for index in range(8):
        sheet.alpha_composite(draw_frame(6, index), (260 * index, 0))
    path = OUT / "gallop-sheet.png"
    sheet.convert("RGB").save(path)
    return path


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for number in range(1, 7):
        print(save_gif(number))
