#!/usr/bin/env python3
"""Colour the laser-cut faces of every part dark brown and its sheet faces in the material's look (display only),
so the model on screen looks like the real cut parts.

  python3 color_edges.py                          # in the running app
  python3 color_edges.py --design model.sc        # headless: open, colour, save back
  python3 color_edges.py --color "#4a2c17" --surface "Wood - Cream Birch Uniform Preview"

Every part is a flat panel: its two sheet faces are the faces parallel to its largest face; every other face
(outline, slots, fingers, window reveals, round holes) is a laser cut. Faces are addressed by a point on them, and
`body` keeps the lookup inside that part: without it, a point on a face that touches another part (a wall on the
base plate, a finger in its slot) colours the other part. Parts are read from build/expected.json.
For MDF try --color "#3b2a1e" --surface "Wood - Oak"; `appearance.library` lists the looks.
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _sc import project_dir, calls, as_json

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project"); ap.add_argument("--design", help="saved .sc design: colour it headless and save it")
    ap.add_argument("--color", default="#4a2c17", help="edge colour (default: laser-burn brown)")
    ap.add_argument("--surface", default="Wood - Cream Birch Uniform Preview", help="appearance of the sheet faces")
    a = ap.parse_args()
    root = project_dir(a.project)
    bodies = list(json.load(open(os.path.join(root, "build", "expected.json"))))
    replies = calls([{"tool": "execute", "args": {"command": "model.faces", "params": {"body": b}}} for b in bodies],
                    root, a.design)
    edge_calls, n_edges = [], 0
    for b, r in zip(bodies, replies):
        faces = as_json(r)["faces"]
        big = max((f for f in faces if f.get("plane_normal")), key=lambda f: f["area"])
        n = big["plane_normal"]
        edges, surfaces = [], []
        for f in faces:
            pn = f.get("plane_normal")
            surface = pn is not None and abs(abs(sum(p * q for p, q in zip(pn, n))) - 1) < 1e-6
            (surfaces if surface else edges).append(f["point"])
        edge_calls.append({"tool": "execute", "args": {"command": "appearance.assign", "params": {
            "body": b, "color": a.color, "name": "Laser cut", "faces": edges}}})
        edge_calls.append({"tool": "execute", "args": {"command": "appearance.assign", "params": {
            "body": b, "appearance": a.surface, "faces": surfaces}}})
        n_edges += len(edges)
    replies = [as_json(r) for r in calls(edge_calls, root, a.design, save=bool(a.design))]
    failed = [r for r in replies if "faces" not in r]
    wrong = sum(1 for c, r in zip(edge_calls, replies) for f in r.get("faces", [])
                if f.get("body") != c["args"]["params"]["body"])
    print(f"{len(bodies)} parts, {n_edges} laser-cut faces coloured {a.color}; "
          f"{len(failed)} failed replies, {wrong} faces resolved to another part")
    return 1 if failed or wrong else 0

if __name__ == "__main__":
    sys.exit(main())
