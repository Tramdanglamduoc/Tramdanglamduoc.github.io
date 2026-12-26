# Cuts each lab station out of the vector illustration and writes the glow layers.
# Usage: convert the EPS to lab.svg (gs -sDEVICE=pdfwrite, then pdftocairo -svg), then
#   python3 tools/lab_layers.py OUTPUT_DIR > layers.json
import copy, re, subprocess, sys
from pathlib import Path
from lxml import etree
from PIL import Image, ImageChops, ImageFilter

SVG_NS = "http://www.w3.org/2000/svg"
OUT = Path(sys.argv[1])
WIDTH = 1800

# Regions in the 650x500 artwork space. An element belongs to a station when the
# centre of its bounding box falls inside the region.
REGIONS = {
    "projects": [(220, 40), (360, 10), (500, 60), (495, 95), (380, 190), (340, 200), (220, 125)],
    "publications": [(340, 420), (410, 340), (470, 340), (500, 410), (420, 460), (340, 460)],
    "open-science": [(75, 300), (126, 300), (126, 395), (75, 395)],
    "media": [(215, 330), (212, 310), (260, 283), (300, 300), (300, 368), (255, 378), (242, 372), (242, 335)],
}

# Some objects overlap too much for a region test, so they are picked by paint order instead.
RANGES = {
    "about": range(5191, 5210),          # the woman holding a tablet
    "blogs": range(3610, 3650),         # chalkboard and its stand
    "talks": range(3650, 3689),         # the two people talking
    "illustrations": range(2772, 2923),  # the big screen
}

FLOOR = {
    "rgb(98.826599%, 98.826599%, 98.826599%)",
    "rgb(74.804688%, 78.125%, 92.96875%)",
    "rgb(85.546875%, 87.5%, 96.484375%)",
    "rgb(95.701599%, 95.701599%, 98.046875%)",
}

num = re.compile(r"-?\d+(?:\.\d+)?")


def inside(pt, poly):
    x, y = pt
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            hit = not hit
    return hit


def points(el):
    pts = []
    for e in el.iter():
        tag = etree.QName(e).localname
        if tag == "path" and e.getparent() is not None and etree.QName(e.getparent()).localname != "clipPath":
            vals = list(map(float, num.findall(e.get("d", ""))))
            pts += list(zip(vals[0::2], vals[1::2]))
        elif tag == "use" and e.get("transform"):
            a, b, c, d, tx, ty = map(float, num.findall(e.get("transform")))
            pts.append((tx, ty))
    return pts


def fills(el):
    return {e.get("fill") for e in el.iter() if e.get("fill")}


def hull(pts):
    pts = sorted(set(pts))
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


tree = etree.parse("lab.svg")
root = tree.getroot()
body = [c for c in root if etree.QName(c).localname not in ("defs", "rect")]

assigned = {k: [] for k in [*REGIONS, *RANGES]}
for i, el in enumerate(body):
    pts = points(el)
    if not pts:
        continue
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    picked = next((k for k, r in RANGES.items() if i in r), None)
    if picked:
        assigned[picked].append((el, pts, i))
        continue
    if fills(el) & FLOOR and max(xs) - min(xs) > 40:
        continue
    centre = ((max(xs) + min(xs)) / 2, (max(ys) + min(ys)) / 2)
    for key, poly in REGIONS.items():
        if inside(centre, poly):
            assigned[key].append((el, pts, i))
            break

OUT.mkdir(parents=True, exist_ok=True)
subprocess.run(["rsvg-convert", "-w", str(WIDTH), "lab.svg", "-o", "/tmp/base.png"], check=True)
Image.open("/tmp/base.png").convert("RGB").save(OUT / "lab.webp", quality=85)

def render(elements, path):
    layer = copy.deepcopy(root)
    for c in list(layer):
        if etree.QName(c).localname != "defs":
            layer.remove(c)
    for el in elements:
        layer.append(copy.deepcopy(el))
    Path("/tmp/layer.svg").write_bytes(etree.tostring(layer))
    subprocess.run(["rsvg-convert", "-w", str(WIDTH), "/tmp/layer.svg", "-o", path], check=True)
    return Image.open(path).convert("RGBA")


result = {}
for key, items in assigned.items():
    im = render([el for el, _, _ in items], "/tmp/layer.png")
    box = im.getbbox()
    im.crop(box).save(OUT / f"{key}.webp", quality=90)
    # Whatever is painted later (a person standing in front of the chalkboard, say) has to stay
    # in front of the glow, so save those pixels too, near the station only.
    own = {i for _, _, i in items}
    last = max(own)
    front = render([el for i, el in enumerate(body) if i > last and i not in own], "/tmp/front.png")
    near = im.getchannel("A").filter(ImageFilter.MaxFilter(31))
    front.putalpha(ImageChops.multiply(front.getchannel("A"), near))
    front = front.crop(box)
    has_front = front.getbbox() is not None
    if has_front:
        front.save(OUT / f"front-{key}.webp", quality=90)
    scale = 650 / WIDTH
    h = hull([p for _, pts, _ in items for p in pts])
    result[key] = {
        "count": len(items),
        "front": has_front,
        "box": [round(v * scale, 2) for v in box],
        "hull": " ".join(f"{x:.1f},{y:.1f}" for x, y in h),
    }

import json
print(json.dumps(result, indent=1))
