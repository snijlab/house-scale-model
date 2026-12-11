#!/usr/bin/env python3
"""Group the bodies in the SolidCraft browser from build/groups.json, so a level or a roof hides with one click.

  python3 make_groups.py                      # in the running app
  python3 make_groups.py --design model.sc    # headless: open, group, save back

groups.json: {"Ground floor": [bodies...], "First floor": [...], "Roof": [...], "_parents": {"Roof": "First floor"}}
A group listed in _parents is made inside that group, so hiding a level hides its roof too. A batch step cannot use
an id returned by an earlier step, which is why this runs as separate calls after the build.
"""
import argparse, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _sc import project_dir, calls, as_json

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project"); ap.add_argument("--design", help="saved .sc design: group it headless and save it")
    a = ap.parse_args()
    root = project_dir(a.project)
    groups = json.load(open(os.path.join(root, "build", "groups.json")))
    parents = groups.pop("_parents", {})
    order, todo = [], list(groups)
    while todo:                                      # parents first
        progress = False
        for name in list(todo):
            par = parents.get(name)
            if par and par not in order:
                continue
            order.append(name); todo.remove(name); progress = True
        if not progress:
            sys.exit(f"groups.json: _parents names a group that does not exist: {todo}")
    ids, done = {}, set()
    while len(done) < len(order):
        # one round per nesting depth: a nested group needs its parent's id from an earlier call
        rnd = [n for n in order if n not in done and (not parents.get(n) or parents[n] in done)]
        cs = []
        for name in rnd:
            p = {"folder": "bodies", "name": name, "items": groups[name]}
            if parents.get(name):
                p["parent"] = ids[parents[name]]
            cs.append({"tool": "execute", "args": {"command": "browser.group", "params": p}})
        for name, rep in zip(rnd, calls(cs, root, a.design, save=bool(a.design))):
            ids[name] = as_json(rep).get("group")
        done.update(rnd)
    print(ids)
    return 0

if __name__ == "__main__":
    sys.exit(main())
