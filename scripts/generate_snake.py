from datetime import date, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
import re
from PIL import Image, ImageDraw, ImageFont

USER = "elifyesilyurt"
OUTPUT = Path("dist")
OUTPUT.mkdir(exist_ok=True)
request = Request(f"https://github.com/users/{USER}/contributions", headers={"User-Agent": "Mozilla/5.0"})
html = urlopen(request, timeout=30).read().decode("utf-8")
entries = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', html)
if len(entries) < 300:
    entries = re.findall(r'data-level="(\d)"[^>]*data-date="(\d{4}-\d{2}-\d{2})"', html)
    entries = [(day, level) for level, day in entries]
if len(entries) < 300:
    raise RuntimeError(f"Could not read GitHub contribution grid (found {len(entries)} days)")
entries = entries[-371:]
first = date.fromisoformat(entries[0][0])
while first.weekday() != 6:
    first -= timedelta(days=1)
last = date.fromisoformat(entries[-1][0])
columns = (last - first).days // 7 + 1
cell, gap, margin = 12, 3, 12
step = cell + gap
rows = 7
width = margin * 2 + columns * step
grid_height = margin * 2 + rows * step
height = grid_height + 30
levels = {}
for day_text, value in entries:
    day = date.fromisoformat(day_text)
    levels[((day - first).days // 7, day.weekday())] = int(value)

# A fixed serpentine route visits every calendar cell exactly once. The body
# never leaves the 7-row grid, and grows by one cell only when food is eaten.
route = []
for row in range(rows):
    column_range = range(columns) if row % 2 == 0 else range(columns - 1, -1, -1)
    route.extend((col, row) for col in column_range)

light = {
    "bg": (255, 248, 252), "border": (230, 205, 221), "empty": (246, 237, 244),
    "dots": [(240, 191, 216), (233, 155, 194), (215, 124, 174), (186, 131, 232)],
    "snake": (198, 63, 130), "head": (226, 58, 139), "eye": (255, 255, 255), "text": (89, 63, 82)
}
dark = {
    "bg": (23, 18, 27), "border": (72, 48, 69), "empty": (40, 28, 40),
    "dots": [(113, 59, 98), (169, 79, 135), (212, 108, 167), (239, 139, 195)],
    "snake": (229, 92, 160), "head": (255, 125, 186), "eye": (40, 20, 38), "text": (217, 198, 212)
}
try:
    font = ImageFont.truetype("DejaVuSansMono.ttf", 11)
except OSError:
    font = ImageFont.load_default()

def make_gif(name, palette):
    body = []
    frames = []
    durations = []
    for index, (col, row) in enumerate(route):
        body.append((col, row))
        level = levels.get((col, row), 0)
        if level == 0 and len(body) > 1:
            body.pop(0)
        image = Image.new("RGB", (width, height), palette["bg"])
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((1, 1, width - 2, height - 2), radius=12, outline=palette["border"], width=1)
        for (xcol, yrow), cell_level in levels.items():
            x = margin + xcol * step
            y = margin + yrow * step
            fill = palette["empty"] if cell_level == 0 else palette["dots"][min(cell_level - 1, 3)]
            draw.rounded_rectangle((x, y, x + cell, y + cell), radius=3, fill=fill)
        # Draw the body as individual cells, never as a long interpolated stroke.
        for bx, by in body[:-1]:
            x, y = margin + bx * step, margin + by * step
            draw.rounded_rectangle((x + 1, y + 1, x + cell - 1, y + cell - 1), radius=4, fill=palette["snake"])
        hx, hy = margin + col * step, margin + row * step
        draw.ellipse((hx - 1, hy - 1, hx + cell + 1, hy + cell + 1), fill=palette["head"])
        draw.ellipse((hx + 3, hy + 3, hx + 5, hy + 5), fill=palette["eye"])
        draw.ellipse((hx + 8, hy + 3, hx + 10, hy + 5), fill=palette["eye"])
        draw.text((margin, height - 17), f"SUNDAY → SATURDAY · {len(body)} SEGMENTS · {index + 1}/{len(route)}", font=font, fill=palette["text"])
        frames.append(image)
        durations.append(65 if level > 0 else 42)
    for _ in range(12):
        frames.append(frames[-1].copy())
        durations.append(180)
    frames[0].save(OUTPUT / name, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True, disposal=2)

make_gif("github-contribution-grid-snake.gif", light)
make_gif("github-contribution-grid-snake-dark.gif", dark)
