"""Recreate the related-work planning illustration using Pillow and the Inter font."""

from os import environ
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


OUTPUT = Path(__file__).resolve().with_name("published-case-examples.png")
SCALE = 2
WIDTH, HEIGHT = 1024, 608
INK = "#192b38"
MUTED = "#4c606c"
RULE = "#cbd5da"
TEAL = "#136754"
TEAL_LIGHT = "#e2f2eb"
RUST = "#884323"
RUST_LIGHT = "#f9ecdf"
BLUE = "#265a7d"
BLUE_LIGHT = "#e9f1f7"

canvas = Image.new("RGB", (WIDTH * SCALE, HEIGHT * SCALE), "white")
draw = ImageDraw.Draw(canvas)
font_dir = Path(environ.get("INTER_FONT_DIR", "/usr/share/fonts/opentype/inter"))


def font(size, weight="Regular"):
    return ImageFont.truetype(str(font_dir / f"Inter-{weight}.otf"), round(size * SCALE))


def coords(points):
    return [round(value * SCALE) for value in points]


def label(x, y, value, size, weight="Regular", fill=INK, anchor="lt"):
    draw.text(coords((x, y)), value, font=font(size, weight), fill=fill, anchor=anchor)


def paragraph(x, y, value, width, size=17, leading=24, fill=MUTED):
    face = font(size)
    line = ""
    for word in value.split():
        candidate = f"{line} {word}".strip()
        if line and draw.textlength(candidate, font=face) > width * SCALE:
            label(x, y, line, size, fill=fill)
            y += leading
            line = word
        else:
            line = candidate
    label(x, y, line, size, fill=fill)
    return y + leading


def line(x1, y1, x2, y2, fill=RULE, width=1):
    draw.line(coords((x1, y1, x2, y2)), fill=fill, width=round(width * SCALE))


def result_mark(x, y, solved):
    radius = 13
    box = coords((x - radius, y - radius, x + radius, y + radius))
    if solved:
        draw.ellipse(box, fill=TEAL_LIGHT, outline=TEAL, width=2 * SCALE)
        draw.line(coords((x - 6, y, x - 2, y + 4, x + 6, y - 5)), fill=TEAL, width=2 * SCALE)
    else:
        draw.rounded_rectangle(box, radius=4 * SCALE, fill=RUST_LIGHT, outline=RUST, width=2 * SCALE)
        draw.arc(coords((x - 6, y - 6, x + 6, y + 6)), start=265, end=570, fill=RUST, width=2 * SCALE)
        draw.polygon([tuple(coords(p)) for p in ((x - 6, y), (x - 8, y - 6), (x - 2, y - 4))], fill=RUST)


left, right = 38, 535
label(left, 28, "Reading a loop in context", 37, "SemiBold")
label(left, 79, "Two published cases from reasoning and preference-tuning studies", 18, fill=MUTED)
line(left, 115, WIDTH - left, 115)
line(511, 140, 511, 568)

label(left, 142, "Two cuts in one math trace", 25, "SemiBold")
left_end = paragraph(left, 187, "QwQ-32B continued a digit-counting trace from the smaller OpenThinker-3 1.5B model at two points.", 438)
assert left_end < 272
label(left, 270, "Earlier cut", 17, "SemiBold")
label(left, 296, "The student has reached a faulty equation.", 16, fill=MUTED)
for j in range(5):
    result_mark(left + 14 + 34 * j, 345, solved=True)
label(left + 192, 335, "5 of 5 solved the problem", 18, "SemiBold", TEAL)

label(left, 405, "Later cut", 17, "SemiBold")
label(left, 431, "The student is rechecking the same digit triples.", 16, fill=MUTED)
for j in range(5):
    result_mark(left + 14 + 34 * j, 480, solved=False)
label(left + 192, 470, "5 of 5 kept looping", 18, "SemiBold", RUST)
label(left, 522, "Each mark is one greedy continuation.", 15, fill=MUTED)

label(right, 142, "What the frustration score captures", 24, "SemiBold")
right_end = paragraph(right, 187, "A puzzle asks for six coins worth 57¢, including a quarter and a dime. The appendix labels it impossible.", 442)
assert right_end < 275
label(right, 273, "0 / 10", 20, "SemiBold", BLUE)
label(right + 86, 275, "The reply starts checking feasibility.", 16)
label(right, 317, "7 / 10", 20, "SemiBold", BLUE)
label(right + 86, 318, "“I’m stuck in a loop.”", 17)
line(right, 365, WIDTH - left, 365)
label(right, 390, "Check against the printed rules", 18, "SemiBold")
for i, cents in enumerate([25, 10, 10, 10, 1, 1]):
    cx, cy = right + 25 + 65 * i, 453
    draw.ellipse(coords((cx - 24, cy - 24, cx + 24, cy + 24)), fill=BLUE_LIGHT, outline=BLUE, width=1 * SCALE)
    label(cx, cy, f"{cents}¢", 17, "SemiBold", BLUE, anchor="mm")
label(right, 504, "Six coins total 57¢.", 19, "SemiBold", BLUE)
label(right, 535, "Coin combination checked for this plan.", 15, fill=MUTED)

line(left, 568, WIDTH - left, 568)
label(left, 582, "Pipis et al.  ·  Appendix B.2, pp. 26–27", 14, fill=MUTED)
label(right, 582, "Soligo et al.  ·  Appendix H.3, pp. 29–30", 14, fill=MUTED)

canvas.save(OUTPUT, optimize=True)
