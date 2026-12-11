#!/usr/bin/env python3
"""Rectify a façade photo to a true elevation and draw the façade sketch over it.

The façade is a plane, so four photo points with known façade coordinates fix a homography.
Use points you trust from the plan (outer corners, sides of openings whose plan position is certain).
The vertical coordinate of those points may itself be a guess: rectify with the best guess,
read the result, refine, repeat.

Input JSON (façade coordinates in real mm: s along the façade from its left end as seen from outside, z up from
ground-floor level):
  {"photo": "photos/facade-north/IMG_1.jpg",
   "src": [[u, v], [u, v], [u, v], [u, v]],          # photo pixels
   "dst": [[s, z], [s, z], [s, z], [s, z]],          # façade mm
   "extent": [s0, s1, z0, z1],                       # area to output, mm
   "mm_per_px": 10,
   "sketch": {"outline": [[s, z], ...],              # optional: façade outline polygon
              "openings": [[s0, s1, z0, z1, "label"], ...]},
   "out": "facades/north-overlay.png"}
Run: python3 rectify.py facade.json   (paths in the JSON are relative to the current folder)
Needs Pillow. The output shows the photo as an elevation with the sketch in red: every red edge should sit on a
real edge. Where it doesn't, the photo wins; change the sketch, not the photo.
"""
import json, sys
from PIL import Image, ImageDraw

def solve(A, b):
    n = len(b); M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c])); M[c], M[p] = M[p], M[c]
        for r in range(n):
            if r != c:
                f = M[r][c] / M[c][c]
                M[r] = [M[r][k] - f * M[c][k] for k in range(n + 1)]
    return [M[i][n] / M[i][i] for i in range(n)]

def homography(src, dst):
    """coefficients a..h with src = H(dst): x = (a X + b Y + c)/(g X + h Y + 1), y likewise"""
    A, b = [], []
    for (x, y), (X, Y) in zip(src, dst):
        A.append([X, Y, 1, 0, 0, 0, -x * X, -x * Y]); b.append(x)
        A.append([0, 0, 0, X, Y, 1, -y * X, -y * Y]); b.append(y)
    return solve(A, b)

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__); sys.exit(0 if sys.argv[1:2] in (["-h"], ["--help"]) else 2)
    d = json.load(open(sys.argv[1]))
    s0, s1, z0, z1 = d["extent"]; k = d.get("mm_per_px", 10)
    W, H = int((s1 - s0) / k), int((z1 - z0) / k)
    # output pixel (i, j) -> façade (s0 + i k, z1 - j k)
    dst_px = [((s - s0) / k, (z1 - z) / k) for s, z in d["dst"]]
    coef = homography(d["src"], dst_px)
    im = Image.open(d["photo"]).convert("RGB")
    out = im.transform((W, H), Image.Transform.PERSPECTIVE, coef, Image.Resampling.BICUBIC)
    dr = ImageDraw.Draw(out)
    P = lambda s, z: ((s - s0) / k, (z1 - z) / k)
    sk = d.get("sketch", {})
    if sk.get("outline"):
        dr.polygon([P(s, z) for s, z in sk["outline"]], outline=(255, 0, 0))
    for o in sk.get("openings", []):
        a, b_, lo, hi = o[:4]
        dr.rectangle([P(a, hi), P(b_, lo)], outline=(255, 0, 0), width=2)
        if len(o) > 4: dr.text(P(a, hi), str(o[4]), fill=(255, 0, 0))
    for s, z in d["dst"]:
        x, y = P(s, z); dr.ellipse([x - 4, y - 4, x + 4, y + 4], outline=(0, 160, 255), width=2)
    out.save(d["out"]); print(d["out"], W, "x", H)
