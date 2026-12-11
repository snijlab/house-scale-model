#!/usr/bin/env python3
"""Poka-yoke check for finger joints: does every wall fit in exactly one place, one way round?

Reads build/fingers.json, written by the generator:

  {"walls": [{"name": "W06 Wall living room",
              "plate": "Base plate",      # the plate its fingers go into
              "axis": "x",                # direction the wall runs in
              "line": 123.4,              # its position across (centre of the wall thickness)
              "t": 4.0,                   # wall thickness
              "run": [10.0, 123.9],       # start and end along its axis
              "fingers": [[20.0, 26.0], [100.0, 106.0]],   # along the same axis
              "symmetric": false,         # true: turned end for end it is the same part
              "shape": "..."}]}           # equal shape = the same part, so swapping is harmless

A slot is taken to be as long as its finger. A wall "fits" somewhere when every one of its fingers lands inside a
slot that is `--slack` longer at both ends (default 1 mm: what gets forced in, or looks right until the glue is on).
Only slots of the same wall thickness count (a 4 mm wall rattling in a 9 mm slot is obvious).

For every wall the script tries every line of slots on every plate, both ways round, and reports each place where
it fits other than its own. A wall with a single finger is skipped (it is named, not counted). Allowed and not reported: its own place; its own place turned end for end when the wall
is symmetric; the place of a wall with the same shape.

Usage: check_pokayoke.py [build/fingers.json] [--slack 1.0]      (run in the project folder)      exit code 1 when a wall has a wrong fit.
Import: wrong_fits(walls, slack) -> {wall name: [description, ...]}
"""
import json, sys


def _lines(walls, tol=0.5):
    """Slots grouped per straight line on a plate: collinear walls share one line of slots."""
    lines = []
    for w in walls:
        for ln in lines:
            if ln["plate"] == w["plate"] and ln["axis"] == w["axis"] and abs(ln["line"] - w["line"]) <= tol \
                    and abs(ln["t"] - w["t"]) <= 0.5:
                break
        else:
            ln = dict(plate=w["plate"], axis=w["axis"], line=w["line"], t=w["t"], slots=[])
            lines.append(ln)
        ln["slots"] += [(a, b, w["name"]) for a, b in w["fingers"]]
    for ln in lines:
        ln["slots"].sort()
    return lines


def _placements(fingers, slots, slack):
    """Every distinct way the fingers (all moved by one shift) land inside slots: {slot indices: shift}."""
    found = {}
    cands = set()
    for (a, b) in fingers:
        for (sa, sb, _) in slots:
            cands.add(sa - slack - a)
            cands.add(sb + slack - b)
            cands.add((sa + sb) / 2 - (a + b) / 2)
    for s in cands:
        assign = []
        for (a, b) in fingers:
            hit = [j for j, (sa, sb, _) in enumerate(slots) if a + s >= sa - slack - 1e-9 and b + s <= sb + slack + 1e-9]
            if not hit:
                break
            assign.append(hit[0])
        else:
            key = tuple(assign)
            if key not in found or abs(s) < abs(found[key]):
                found[key] = s
    return found


def wrong_fits(walls, slack=1.0):
    walls = [w for w in walls if len(w["fingers"]) > 1]      # one finger locates nothing: see main()
    by_name = {w["name"]: w for w in walls}
    lines = _lines(walls)
    out = {}
    for w in walls:
        r0, r1 = w["run"]
        fwd = sorted(tuple(f) for f in w["fingers"])
        rev = sorted((r0 + r1 - b, r0 + r1 - a) for a, b in fwd)
        bad = []
        for ln in lines:
            if abs(ln["t"] - w["t"]) > 0.5:
                continue
            for flipped, fl in ((False, fwd), (True, rev)):
                for assign, shift in _placements(fl, ln["slots"], slack).items():
                    owners = {ln["slots"][j][2] for j in assign}
                    if owners == {w["name"]}:
                        own = sorted(j for j, s in enumerate(ln["slots"]) if s[2] == w["name"])
                        if list(assign) == own and abs(shift) <= 2 * slack and (not flipped or w.get("symmetric")):
                            continue                      # its own place (either way round if symmetric)
                    elif len(owners) == 1:
                        o = by_name[next(iter(owners))]
                        if o.get("shape") and o.get("shape") == w.get("shape") and len(o["fingers"]) == len(fl) \
                                and (not flipped or w.get("symmetric")):
                            continue                      # the place of an identical part
                    where = "its own slots" if owners == {w["name"]} else "the slots of " + " + ".join(sorted(owners))
                    how = "turned end for end" if flipped else "same way round"
                    if owners == {w["name"]} and not flipped:
                        how = f"shifted {shift:+.1f} mm"
                    bad.append(f"{where}, {how}")
        if bad:
            out[w["name"]] = sorted(set(bad))
    return out


def main():
    args = [a for a in sys.argv[1:]]
    if args and args[0] in ("-h", "--help"):
        print(__doc__); return 0
    slack = 1.0
    if "--slack" in args:
        i = args.index("--slack")
        slack = float(args[i + 1])
        del args[i:i + 2]
    path = args[0] if args else "build/fingers.json"
    walls = json.load(open(path))["walls"]
    with_f = [w for w in walls if len(w["fingers"]) > 1]
    for w in walls:
        if len(w["fingers"]) == 1:
            print(f"{w['name']}: one finger, so its neighbours locate it, not its joint")
    bad = wrong_fits(walls, slack)
    for name in sorted(bad):
        print(f"{name}: also fits in")
        for b in bad[name]:
            print(f"    {b}")
    flips = sum(1 for v in bad.values() if any("its own slots, turned" in b for b in v))
    print(f"{len(with_f)} walls with two or more fingers; {len(with_f) - len(bad)} fit only in their own place; "
          f"{len(bad)} have a wrong fit ({flips} can go in their own place the wrong way round)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
