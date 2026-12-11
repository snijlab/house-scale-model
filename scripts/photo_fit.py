#!/usr/bin/env python3
"""Measure heights on an oblique façade photo by fitting a pinhole camera to known plan positions.
Pure Python (no numpy). Pixel ratios in an oblique photo are badly off; this is the reliable way.

Input JSON (real-world mm, any plan origin; u = image column in px of a VERTICAL edge at that plan point):
  {"image_width": 1600,
   "points": [[X, Y, u], ...],            # >= 6 points, on at least two façades (corners, window sides)
   "heights": {"horizon_v": 412,          # optional: image row of the horizon (where façade horizontals stay level)
               "ref": [X, Y, z, v],       # optional: one point of known height z (e.g. door threshold z=0) and its row v
               "ask": [[X, Y, v], ...]}}  # optional: rows to turn into heights
Run: python3 photo_fit.py points.json      (try it: python3 photo_fit.py ../examples/photo_fit_example.json)

Assumes pitch 0 (verticals vertical in the photo; correct lens tilt first if they are not).
A good fit has an rms of a few px and a plausible field of view (40-90 deg). Then
  z = cam_h + (v0 - v) * depth / f, with cam_h from the reference point.
A near-frontal photo is the best check of a gable: an oblique view can make a sloped gable look flat.
"""
import json, math, random, sys

def nelder_mead(f, x0, step, iters=4000, tol=1e-10):
    n = len(x0); pts = [list(x0)]
    for i in range(n):
        x = list(x0); x[i] += step[i]; pts.append(x)
    vals = [f(p) for p in pts]
    for _ in range(iters):
        order = sorted(range(n + 1), key=lambda i: vals[i]); pts = [pts[i] for i in order]; vals = [vals[i] for i in order]
        if abs(vals[-1] - vals[0]) < tol: break
        c = [sum(p[j] for p in pts[:-1]) / n for j in range(n)]
        xr = [c[j] + (c[j] - pts[-1][j]) for j in range(n)]; fr = f(xr)
        if fr < vals[0]:
            xe = [c[j] + 2 * (c[j] - pts[-1][j]) for j in range(n)]; fe = f(xe)
            pts[-1], vals[-1] = (xe, fe) if fe < fr else (xr, fr)
        elif fr < vals[-2]: pts[-1], vals[-1] = xr, fr
        else:
            xc = [c[j] + 0.5 * (pts[-1][j] - c[j]) for j in range(n)]; fc = f(xc)
            if fc < vals[-1]: pts[-1], vals[-1] = xc, fc
            else:
                for i in range(1, n + 1):
                    pts[i] = [pts[0][j] + 0.5 * (pts[i][j] - pts[0][j]) for j in range(n)]; vals[i] = f(pts[i])
    i = min(range(n + 1), key=lambda i: vals[i]); return pts[i], vals[i]

def proj(p, X, Y):
    """image column and depth of plan point (X, Y); camera p = (cx, cy, view angle, focal px, principal column)"""
    cx, cy, th, f, u0 = p
    dx, dy = X - cx, Y - cy
    d = dx * math.cos(th) + dy * math.sin(th)
    l = dx * math.sin(th) - dy * math.cos(th)
    return u0 + f * l / d, d

def fit(pts, width, n=300, seed=2):
    mx = sum(X for (X, Y), u in pts) / len(pts); my = sum(Y for (X, Y), u in pts) / len(pts)
    def cost(p):
        s = 0
        for (X, Y), u in pts:
            uu, d = proj(p, X, Y)
            if d < 500: return 1e12
            s += (uu - u) ** 2
        return s
    best = None; rnd = random.Random(seed)
    for _ in range(n):
        a = rnd.uniform(-math.pi, math.pi); r = rnd.uniform(5000, 40000)
        p0 = [mx + r * math.cos(a), my + r * math.sin(a), a + math.pi + rnd.uniform(-0.5, 0.5),
              rnd.uniform(0.3, 2.0) * width, width / 2]
        p, v = nelder_mead(cost, p0, [3000, 3000, 0.3, 200, 50])
        if best is None or v < best[1]: best = (p, v)
    return best

if __name__ == "__main__":
    if len(sys.argv) != 2 or sys.argv[1] in ("-h", "--help"):
        print(__doc__); sys.exit(0 if sys.argv[1:2] in (["-h"], ["--help"]) else 2)
    d = json.load(open(sys.argv[1]))
    W = d["image_width"]
    pts = [((X, Y), u) for X, Y, u in d["points"]]
    p, v = fit(pts, W)
    cx, cy, th, f, u0 = p
    print(f"camera at ({cx:.0f}, {cy:.0f}) mm, view {math.degrees(th):.1f} deg, f {f:.0f} px, u0 {u0:.0f}, "
          f"hfov {math.degrees(2 * math.atan(W / 2 / f)):.0f} deg, rms {math.sqrt(v / len(pts)):.2f} px")
    for (X, Y), u in pts:
        print(f"  ({X:.0f}, {Y:.0f})  u {u:.0f}  fit {proj(p, X, Y)[0]:.1f}")
    h = d.get("heights")
    if h and "ref" in h and "horizon_v" in h:
        v0 = h["horizon_v"]; X, Y, z, vr = h["ref"]
        cam_h = z - (v0 - vr) * proj(p, X, Y)[1] / f
        print(f"camera height {cam_h:.0f} mm")
        for X, Y, vv in h.get("ask", []):
            print(f"  ({X:.0f}, {Y:.0f}) row {vv}: z = {cam_h + (v0 - vv) * proj(p, X, Y)[1] / f:.0f} mm")
