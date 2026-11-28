from datetime import date, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
import re

USER = "elifyesilyurt"
OUTPUT = Path("dist")
OUTPUT.mkdir(exist_ok=True)
request = Request(f"https://github.com/users/{USER}/contributions", headers={"User-Agent": "Mozilla/5.0"})
html = urlopen(request, timeout=30).read().decode("utf-8")
entries = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', html)
if len(entries) < 300:
    raise RuntimeError(f"Could not read GitHub contribution grid (found {len(entries)} days)")
entries = entries[-371:]
first_date = date.fromisoformat(entries[0][0])
while first_date.weekday() != 6:
    first_date -= timedelta(days=1)
last_date = date.fromisoformat(entries[-1][0])
columns = (last_date - first_date).days // 7 + 1
cell, gap, pad = 11, 3, 12
step = cell + gap
rows = 7
width = pad * 2 + columns * step
grid_height = pad * 2 + rows * step
height = grid_height + 30

levels = {}
for day_text, level_text in entries:
    day = date.fromisoformat(day_text)
    col = (day - first_date).days // 7
    row = day.weekday()
    levels[(col, row)] = int(level_text)

# Visit the 7-row calendar in a classic serpentine route. Every turn stays
# inside the grid; the body length grows only when the head reaches an active cell.
route = []
for row in range(rows):
    cols = range(columns) if row % 2 == 0 else range(columns - 1, -1, -1)
    for col in cols:
        route.append((col, row))

points = []
for col, row in route:
    points.append((pad + col * step + cell / 2, pad + row * step + cell / 2))
path_data = " ".join(("M" if index == 0 else "L") + f"{x:.1f},{y:.1f}" for index, (x, y) in enumerate(points))
route_distance = (len(route) - 1) * step

light_palette = ["#f5edf3", "#f0bfd8", "#e99bc2", "#d77cae", "#ba83e8"]
dark_palette = ["#281c28", "#713b62", "#a94f87", "#d46ca7", "#ef8bc3"]

def build_svg(is_dark=False):
    palette = dark_palette if is_dark else light_palette
    background, label = ("#17121b", "#d9c6d4") if is_dark else ("#fff8fc", "#705869")
    squares = []
    for (col, row), level in levels.items():
        x, y = pad + col * step, pad + row * step
        squares.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{palette[level]}"/>')

    # Head progresses one cell at a time. Body gains length only at non-zero
    # contribution cells. Dash offset keeps the growing tail directly behind it.
    head_distances = []
    body_lengths = []
    eaten = 0
    for index, (col, row) in enumerate(route):
        if levels.get((col, row), 0) > 0:
            eaten += 1
        head_distance = index * step
        body_length = min(head_distance + cell, cell + eaten * 5)
        head_distances.append(head_distance)
        body_lengths.append(body_length)

    key_times = ";".join(f"{i / max(1, len(route)-1):.5f}" for i in range(len(route)))
    dash_values = ";".join(f"{body_lengths[i]:.1f} {route_distance + 600:.1f}" for i in range(len(route)))
    offset_values = ";".join(f"{-max(0, head_distances[i] - body_lengths[i]):.1f}" for i in range(len(route)))
    duration = max(18, len(route) * 0.045)

    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="A growing contribution snake that follows a bounded serpentine path across the calendar grid">
+<rect width="100%" height="100%" rx="14" fill="{background}"/>
+<g>{''.join(squares)}</g>
+<path d="{path_data}" fill="none" stroke="#e56fa8" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="0 {route_distance + 600}" opacity=".95">
+<animate attributeName="stroke-dasharray" values="{dash_values}" keyTimes="{key_times}" dur="{duration:.1f}s" repeatCount="indefinite"/>
+<animate attributeName="stroke-dashoffset" values="{offset_values}" keyTimes="{key_times}" dur="{duration:.1f}s" repeatCount="indefinite"/>
+</path>
+<text x="{pad}" y="{height-8}" fill="{label}" font-family="monospace" font-size="11">SUNDAY → SATURDAY · GROWS ON ACTIVE DAYS · GRID-BOUNDED</text>
+</svg>'''.replace("\n+", "\n")

Path("dist/github-contribution-grid-snake.svg").write_text(build_svg(False))
Path("dist/github-contribution-grid-snake-dark.svg").write_text(build_svg(True))
