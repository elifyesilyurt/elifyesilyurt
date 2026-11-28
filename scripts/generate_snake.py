from datetime import date, timedelta
from pathlib import Path
from urllib.request import Request, urlopen
import re

USER = "elifyesilyurt"
OUT = Path("dist")
OUT.mkdir(exist_ok=True)
request = Request(f"https://github.com/users/{USER}/contributions", headers={"User-Agent": "Mozilla/5.0"})
html = urlopen(request, timeout=30).read().decode("utf-8")
days = re.findall(r'data-date="(\d{4}-\d{2}-\d{2})"[^>]*data-level="(\d)"', html)
if len(days) < 300:
    raise RuntimeError(f"Could not read contribution grid (found {len(days)} days)")
days = days[-371:]
first = date.fromisoformat(days[0][0])
while first.weekday() != 6:
    first -= timedelta(days=1)
columns = (date.fromisoformat(days[-1][0]) - first).days // 7 + 1
cell, gap, pad = 11, 3, 8
step = cell + gap
width = pad * 2 + columns * step
height = pad * 2 + 7 * step + 28
points, rects = [], []
levels = [int(level) for _, level in days]
for day_text, level_text in days:
    day = date.fromisoformat(day_text)
    col = (day - first).days // 7
    row = day.weekday()
    x, y = pad + col * step, pad + row * step
    points.append((x + cell / 2, y + cell / 2))
    rects.append(f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{{C{level_text}}}"/>')
path = " ".join(("M" if i == 0 else "L") + f"{x:.1f},{y:.1f}" for i, (x, y) in enumerate(points))
light = ["#f5edf3", "#f0bfd8", "#e99bc2", "#d77cae", "#ba83e8"]
dark = ["#281c28", "#713b62", "#a94f87", "#d46ca7", "#ef8bc3"]

def make_svg(is_dark=False):
    colors = dark if is_dark else light
    bg, fg = ("#17121b", "#d9c6d4") if is_dark else ("#fff8fc", "#705869")
    cells = "".join(rect.format(**{f"C{i}": c for i, c in enumerate(colors)}) for rect in rects)
    total = len(points) * step
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-label="Contribution snake grows across every active contribution and wraps to new rows">
+<rect width="100%" height="100%" rx="14" fill="{bg}"/><g>{cells}</g>
+<path d="{path}" fill="none" stroke="#e56fa8" stroke-width="5" stroke-linecap="round" stroke-linejoin="round" stroke-dasharray="0 {total+500}" opacity=".95">
+<animate attributeName="stroke-dasharray" values="0 {total+500};{total} {total+500};0 {total+500}" dur="16s" repeatCount="indefinite"/>
+</path><text x="{pad}" y="{height-8}" fill="{fg}" font-family="monospace" font-size="11">SUNDAY → SATURDAY · {len(days)} DAYS · GROWING SNAKE</text></svg>'''.replace("\n+", "\n")

Path("dist/github-contribution-grid-snake.svg").write_text(make_svg(False))
Path("dist/github-contribution-grid-snake-dark.svg").write_text(make_svg(True))
