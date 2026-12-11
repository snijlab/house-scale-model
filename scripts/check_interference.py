#!/usr/bin/env python3
"""Find overlapping bodies and check that each one is an intended finger press fit.

  python3 check_interference.py                      # against the running SolidCraft app
  python3 check_interference.py --design model.sc    # headless, from the saved design

Every finger sits in a slot that is drawn `slot_clamp` shorter, so each finger shows up as a small overlap with
its plate. build/press_fit.json (written by the generator) gives that overlap per wall; anything else is a real
collision. The plates come from --plates, else build/scene.json ("plates"), else the parts with role "plate" in
build/grain.json. Exit code 1 when an unexpected overlap is found. Run it in the project folder (or --project).
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _sc import project_dir, calls, as_json

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project"); ap.add_argument("--design", help="saved .sc design: check it headless")
    ap.add_argument("--plates", help="comma-separated plate body names")
    ap.add_argument("--tolerance", type=float, default=0.02, help="relative tolerance on a press-fit volume (default 2%%)")
    a = ap.parse_args()
    root = project_dir(a.project)
    build = os.path.join(root, "build")
    fit = json.load(open(os.path.join(build, "press_fit.json")))
    if a.plates:
        plates = set(a.plates.split(","))
    elif os.path.exists(os.path.join(build, "scene.json")) and "plates" in json.load(open(os.path.join(build, "scene.json"))):
        plates = set(json.load(open(os.path.join(build, "scene.json")))["plates"])
    else:
        roles = json.load(open(os.path.join(build, "grain.json"))).get("roles", {})
        plates = {b for b, r in roles.items() if r == "plate"}
    r = as_json(calls([{"tool": "execute", "args": {"command": "inspect.interference", "params": {"budget_s": 600}}}],
                      root, a.design)[0])
    ok_fit, bad = 0, []
    for i in r["interferences"]:
        x, y, v = i["a"], i["b"], i.get("volume_mm3", 0)
        wall = y if x in plates else x if y in plates else None
        if wall and wall in fit and abs(v - fit[wall]) <= a.tolerance * fit[wall] + 1e-3:
            ok_fit += 1
        else:
            bad.append((x, y, round(v, 3), i.get("bbox")))
    print(f"checked {r['checked']} bodies, {r['count']} overlaps: {ok_fit} intended press fits, {len(bad)} other")
    for x in bad:
        print("  UNEXPECTED", x)
    if r.get("unchecked"):
        print("unchecked:", r.get("unchecked"))
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
