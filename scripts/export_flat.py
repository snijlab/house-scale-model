#!/usr/bin/env python3
"""Export every part as a flat DXF outline (build/flat/<part>.dxf), straight from the model.

  python3 export_flat.py --design model.sc     # headless: opens the saved design, never touches the app (preferred)
  python3 export_flat.py                       # against the running app, with the design open

Run it in the project folder (or pass --project). Parts are read from build/expected.json.

For each body: take its largest flat face and make a sketch on it. A sketch on a face projects the face's edge
loops (outline, windows, slots, holes) by itself. The sketch is saved as DXF (closed loops as LWPOLYLINE; outer
loop on layer OUTLINE, holes on CUT).

It also writes build/flat/faces.json, per part: the face's area and normal, the sketch frame in world coordinates
(origin, x_dir, y_dir: world = origin + x * x_dir + y * y_dir for a point (x, y) of the DXF), and `grain`, the
direction the face grain should run in the DXF's own frame (a unit [x, y]), or null when the part has no
preferred direction. The grain is, in this order:
  - `grain_world` for the part in build/grain.json (a world direction, projected onto the face);
  - otherwise world Z projected onto the face: vertical for a wall, up-slope (top down) for a roof;
  - null for a horizontal part (base plate, floor plates, a flat roof without `grain_world`).
nest_sheets.py uses it to keep the grain in line (see references/cutting-files.md, "Grain direction").

Against the running app, the sketches stay in the open design, which is not saved: rebuild it afterwards or close
it without saving. With --design nothing is left behind. Then run nest_sheets.py to lay the parts out on sheets.
"""
import argparse, json, math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _sc import project_dir, calls as sc_calls


def call(cs, root, design=None):
    os.makedirs(os.path.join(root, "build", "flat"), exist_ok=True)
    return sc_calls(cs, root, design)


def safe(name):
    return re.sub(r"[^A-Za-z0-9_-]+", "_", name).strip("_")

def dot(a, b): return sum(x * y for x, y in zip(a, b))

def grain_2d(world_dir, xd, yd, normal):
    """A world direction, projected onto the face, in the sketch's (x, y). None when it is (nearly) along the normal."""
    d = [w - dot(world_dir, normal) * n for w, n in zip(world_dir, normal)]
    gx, gy = dot(d, xd), dot(d, yd)
    L = math.hypot(gx, gy)
    return None if L < 0.2 else [gx / L, gy / L]

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--design", help="a saved .sc design: export headless from it instead of the running app")
    ap.add_argument("--project", help="project folder (default: the current folder)")
    a = ap.parse_args()
    ROOT = project_dir(a.project)
    OUT = os.path.join(ROOT, "build", "flat")
    bodies = list(json.load(open(os.path.join(ROOT, "build", "expected.json"))).keys())
    gpath = os.path.join(ROOT, "build", "grain.json")
    gcfg = json.load(open(gpath)) if os.path.exists(gpath) else {}
    gworld = gcfg.get("grain_world", {})

    parts = call([{"tool": "execute", "args": {"command": "model.faces", "params": {"body": b}}} for b in bodies], ROOT, a.design)
    calls, picks = [], {}
    for b, txt in zip(bodies, parts):
        faces = json.loads(txt)["faces"]
        flat = [f for f in faces if f.get("plane_normal")]
        f = max(flat, key=lambda f: f["area"])
        picks[b] = f
        calls += [
            {"tool": "execute", "args": {"command": "sketch.create", "params": {
                "plane": {"face": f["point"], "body": b, "index": f["index"]}, "name": "flat " + b}}},
            {"tool": "execute", "args": {"command": "sketch.export_dxf", "params": {
                "path": os.path.join(OUT, safe(b) + ".dxf"), "layers": "roles", "join": True}}},
            {"tool": "execute", "args": {"command": "sketch.inspect", "params": {}}},
            {"tool": "execute", "args": {"command": "sketch.finish", "params": {}}},
        ]
    res = call(calls, ROOT, a.design)
    errs = [r for i, r in enumerate(res) if i % 4 != 2 and ("error" in r.lower() or "not available" in r or "invalid" in r)]
    info = {}
    for i, b in enumerate(bodies):
        try:
            wp = json.loads(res[4 * i + 2])["world_plane"]
        except (IndexError, ValueError, KeyError):
            errs.append(f"{b}: no sketch frame"); continue
        n = picks[b]["plane_normal"]
        g = grain_2d(gworld[b], wp["x_dir"], wp["y_dir"], n) if b in gworld else grain_2d([0, 0, 1], wp["x_dir"], wp["y_dir"], n)
        info[b] = {"area": picks[b]["area"], "normal": n, "origin": wp["origin"], "x_dir": wp["x_dir"],
                   "y_dir": wp["y_dir"], "grain": None if g is None else [round(g[0], 6), round(g[1], 6)]}
    json.dump(info, open(os.path.join(OUT, "faces.json"), "w"), indent=1)
    print(f"{len(bodies)} parts, {sum(1 for v in info.values() if v['grain'])} with a grain direction, "
          f"{len(errs)} problem replies")
    for e in errs[:10]: print(e[:300])
    if errs: sys.exit(1)

if __name__ == "__main__":
    main()
