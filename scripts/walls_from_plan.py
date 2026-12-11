#!/usr/bin/env python3
"""List candidate wall rectangles (dark bands) in a floor-plan image, in pixel coordinates.

  python3 walls_from_plan.py plan.png [--dark 80] [--min-length 25] [--min-thickness 4]

Prints vertical walls as "x0-x1 thick T  span y0-y1" and horizontal walls as "y0-y1 thick T  span x0-x1". Turn
pixels into real mm with the plan's scale (calibrate on two or three long dimension lines). Coloured fills (voids,
storage) and hatching can show up as walls: check those areas on zoomed crops. Needs Pillow.
"""
import argparse
from PIL import Image

def runs(line, minlen):
    out, s = [], None
    for i, v in enumerate(line + [False]):
        if v and s is None: s = i
        if not v and s is not None:
            if i - s >= minlen: out.append((s, i - 1))
            s = None
    return out

def segs(dark, W, H, vertical, minlen, minthick):
    """per column (vertical walls) or row, the long dark runs; neighbours with the same run are merged"""
    n = W if vertical else H
    rects, open_ = [], []
    for i in range(n):
        line = [dark[y][i] for y in range(H)] if vertical else dark[i]
        new_open = []
        for (a, b) in runs(line, minlen):
            m = next((r for r in open_ if abs(r[2] - a) <= 3 and abs(r[3] - b) <= 3), None)
            if m:
                m[1] = i; open_.remove(m); new_open.append(m)
            else:
                r = [i, i, a, b]; rects.append(r); new_open.append(r)
        open_ = new_open
    # a band thicker than it is long is a crossing wall seen side-on: it belongs to the other direction
    return [r for r in rects if minthick <= r[1] - r[0] + 1 < r[3] - r[2] + 1]

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("image")
    ap.add_argument("--dark", type=int, default=80, help="grey value below which a pixel counts as wall (0-255)")
    ap.add_argument("--min-length", type=int, default=25, help="shortest wall run in px")
    ap.add_argument("--min-thickness", type=int, default=4, help="thinnest wall in px")
    a = ap.parse_args()
    im = Image.open(a.image).convert("L")
    W, H = im.size
    px = im.load()
    dark = [[px[x, y] < a.dark for x in range(W)] for y in range(H)]
    for name, vert in (("VERTICAL (x0-x1, y0-y1)", True), ("HORIZONTAL (y0-y1, x0-x1)", False)):
        print(name)
        for r in sorted(segs(dark, W, H, vert, a.min_length, a.min_thickness), key=lambda r: (r[0], r[2])):
            print(f"  {r[0]:5d}-{r[1]:5d}  thick {r[1]-r[0]+1:3d}   span {r[2]:5d}-{r[3]:5d} len {r[3]-r[2]+1}")

if __name__ == "__main__":
    main()
