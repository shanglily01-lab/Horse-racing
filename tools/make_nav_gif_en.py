"""Three-second English guide GIF: register for 500 coins, then bet on the odds table."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SHOTS = Path(r"c:\Users\Win10\AppData\Local\Temp\cursor\screenshots")
OUT = ROOT / "assets" / "nav-guide-en.gif"

SCALE = 2
PAGE_W = 860
CROP_H = 1624
UI_W = 420
UI_H = round(CROP_H * UI_W / PAGE_W)
BAR_H = 58
OUT_W = UI_W
OUT_H = UI_H + BAR_H

FONT_BD = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 18)
FONT_SM = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 13)
FONT_LG = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 22)

GOLD = (255, 229, 106)
WHITE = (255, 255, 255)
NIGHT = (20, 16, 12)

REGISTER_BTN = (339.78125, 8, 84.21875, 28)
FORM_BTN = (291.78125, 632.046875, 84.21875, 28)
BET_CELL = (145.65625, 531.078125, 69.328125, 46)
BOARD = (6, 500.078125, 418, 262)
COINS = (329.3359375, 774.828125, 86.6640625, 20.5)


def css_box(x, y, w, h):
    sx = UI_W / PAGE_W
    sy = UI_H / CROP_H
    return (
        round(x * SCALE * sx),
        round(y * SCALE * sy),
        round((x + w) * SCALE * sx),
        round((y + h) * SCALE * sy),
    )


def load_shot(name):
    image = Image.open(SHOTS / name).convert("RGB")
    ui = image.crop((0, 0, PAGE_W, CROP_H)).resize((UI_W, UI_H), Image.Resampling.LANCZOS)
    canvas = Image.new("RGB", (OUT_W, OUT_H), NIGHT)
    canvas.paste(ui, (0, 0))
    return canvas


def rounded_rect(draw, box, radius, fill=None, outline=None, width=1):
    draw.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def caption(draw, text):
    draw.rectangle((0, UI_H, OUT_W, OUT_H), fill=(28, 20, 12))
    draw.line((0, UI_H, OUT_W, UI_H), fill=(166, 132, 69), width=2)
    font = FONT_BD
    box = draw.textbbox((0, 0), text, font=font)
    tw, th = box[2] - box[0], box[3] - box[1]
    if tw > OUT_W - 16:
        font = ImageFont.truetype(r"C:\Windows\Fonts\arialbd.ttf", 16)
        box = draw.textbbox((0, 0), text, font=font)
        tw, th = box[2] - box[0], box[3] - box[1]
    draw.text(((OUT_W - tw) / 2, UI_H + (BAR_H - th) / 2 - 2), text, font=font, fill=GOLD)


def pulse(draw, box, phase, color=GOLD):
    grow = 3 + int(5 * abs((phase % 1) * 2 - 1))
    outer = (box[0] - grow, box[1] - grow, box[2] + grow, box[3] + grow)
    rounded_rect(draw, outer, 8, outline=color, width=3)


def arrow(draw, start, end, color=GOLD):
    draw.line((start, end), fill=color, width=4)
    ex, ey = end
    sx, sy = start
    dx, dy = ex - sx, ey - sy
    length = max((dx * dx + dy * dy) ** 0.5, 1)
    ux, uy = dx / length, dy / length
    px, py = -uy, ux
    size = 12
    draw.polygon(
        (
            (ex, ey),
            (ex - ux * size + px * 7, ey - uy * size + py * 7),
            (ex - ux * size - px * 7, ey - uy * size - py * 7),
        ),
        fill=color,
    )


def cursor(draw, tip_x, tip_y, pressed=False):
    ox, oy = (2, 2) if pressed else (0, 0)
    x, y = tip_x + ox, tip_y + oy
    draw.polygon(
        (
            (x, y),
            (x, y + 22),
            (x + 6, y + 17),
            (x + 11, y + 28),
            (x + 15, y + 26),
            (x + 10, y + 15),
            (x + 18, y + 15),
        ),
        fill=WHITE,
        outline=(20, 14, 8),
    )
    if pressed:
        draw.ellipse((tip_x - 10, tip_y - 10, tip_x + 10, tip_y + 10), outline=(255, 90, 90), width=2)


def badge(draw, text, xy):
    x, y = xy
    box = draw.textbbox((0, 0), text, font=FONT_SM)
    tw, th = box[2] - box[0], box[3] - box[1]
    rounded_rect(draw, (x, y, x + tw + 14, y + th + 8), 8, fill=(141, 58, 50), outline=GOLD, width=2)
    draw.text((x + 7, y + 2), text, font=FONT_SM, fill=WHITE)


def success_banner(draw, phase):
    bounce = int(3 * abs((phase % 1) * 2 - 1))
    text = "Registered  +500 coins"
    box = draw.textbbox((0, 0), text, font=FONT_LG)
    tw, th = box[2] - box[0], box[3] - box[1]
    x = (OUT_W - tw) // 2
    y = 236 - bounce
    rounded_rect(draw, (x - 16, y - 12, x + tw + 16, y + th + 14), 12, fill=(20, 14, 8), outline=GOLD, width=3)
    draw.text((x, y), text, font=FONT_LG, fill=GOLD)


def frame_register(guest, i, n):
    image = guest.copy()
    draw = ImageDraw.Draw(image)
    target = css_box(*REGISTER_BTN)
    pulse(draw, target, i / max(n - 1, 1))
    cx = (target[0] + target[2]) // 2
    cy = (target[1] + target[3]) // 2
    arrow(draw, (cx - 70, cy + 70), (cx - 8, cy + 20))
    badge(draw, "TAP HERE", (cx - 128, cy + 74))
    cursor(draw, target[2] - 2, target[3] + 2, pressed=i >= n - 2)
    caption(draw, "1  Tap REGISTER at top right")
    return image


def frame_form(form, i, n):
    image = form.copy()
    draw = ImageDraw.Draw(image)
    target = css_box(*FORM_BTN)
    pulse(draw, target, i / max(n - 1, 1))
    cursor(draw, target[2] - 6, target[3] - 2, pressed=i >= n - 2)
    caption(draw, "Fill in, tap REGISTER, get 500 coins")
    return image


def frame_reward(logged, i, n):
    image = logged.copy()
    draw = ImageDraw.Draw(image)
    coins = css_box(*COINS)
    pulse(draw, (coins[0] - 4, coins[1] - 6, coins[2] + 4, min(coins[3] + 6, UI_H - 2)), i / max(n - 1, 1))
    success_banner(draw, i / max(n - 1, 1))
    caption(draw, "Registered. Reward: 500 coins")
    return image


def frame_bet(logged, bet, i, n):
    show_bet = i >= n // 2
    image = (bet if show_bet else logged).copy()
    draw = ImageDraw.Draw(image)
    cell = css_box(*BET_CELL)
    board = css_box(*BOARD)
    if not show_bet:
        pulse(draw, board if i < 2 else cell, i / max(n - 1, 1))
        cx = (cell[0] + cell[2]) // 2
        cy = (cell[1] + cell[3]) // 2
        arrow(draw, (OUT_W - 78, cy + 78), (cell[2] - 8, cell[3] - 6))
        badge(draw, "TAP ODDS", (OUT_W - 104, cy + 82))
        cursor(draw, cell[2] - 10, cell[3] - 8, pressed=i >= n // 2 - 1)
    else:
        pulse(draw, cell, i / max(n - 1, 1), color=(80, 180, 255))
    caption(draw, "2  Tap the odds table to bet")
    return image


def main():
    guest = load_shot("nav-en-guest.png")
    form = load_shot("nav-en-register.png")
    logged = load_shot("nav-en-logged2.png")
    bet = load_shot("nav-en-bet.png")

    frames = []
    durations = []
    for i in range(10):
        frames.append(frame_register(guest, i, 10))
        durations.append(100)
    for i in range(5):
        frames.append(frame_form(form, i, 5))
        durations.append(100)
    for i in range(5):
        frames.append(frame_reward(logged, i, 5))
        durations.append(100)
    for i in range(10):
        frames.append(frame_bet(logged, bet, i, 10))
        durations.append(100)

    preview = ROOT / "assets" / "_nav_preview_en"
    preview.mkdir(exist_ok=True)
    frames[0].save(preview / "1-register.png")
    frames[12].save(preview / "2-form.png")
    frames[17].save(preview / "3-reward.png")
    frames[23].save(preview / "4-bet.png")
    frames[-1].save(preview / "5-after-bet.png")

    quantized = [frame.quantize(colors=128, method=Image.Quantize.MEDIANCUT) for frame in frames]
    quantized[0].save(
        OUT,
        save_all=True,
        append_images=quantized[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    print(f"{OUT} {OUT_W}x{OUT_H} frames={len(frames)} ms={sum(durations)} bytes={OUT.stat().st_size}")


if __name__ == "__main__":
    main()
