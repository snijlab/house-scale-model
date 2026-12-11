#!/usr/bin/env python3
"""Compare the body volumes of a build with the generator's own numbers.

  python3 check_volumes.py [build/log_all.txt] [build/expected.json]

The log is the output of `mcpcall.py --file build/run_all.json` (it ends with `measure {summary: true}`).
Every body must have the expected volume within 0.05%. A mismatch means a cut missed, a finger did not join, or a
panel fell apart (an extra body named "... (1)"). Exit code 1 on any mismatch. Run it in the project folder.
"""
import json, sys

def main():
    args = sys.argv[1:]
    if args and args[0] in ("-h", "--help"):
        print(__doc__); return 0
    log = args[0] if args else "build/log_all.txt"
    exp_path = args[1] if len(args) > 1 else "build/expected.json"
    blocks = [b for b in open(log).read().split("----") if '"body_count"' in b]
    if not blocks:
        sys.exit(f"{log}: no `measure {{summary: true}}` result found (did the build fail earlier? read the log)")
    m = json.loads(blocks[-1])
    exp = json.load(open(exp_path))
    got = {b["name"]: b for b in m["bodies"]}
    bad = 0
    for name, v in exp.items():
        b = got.get(name)
        if not b:
            print(f"MISSING {name}"); bad += 1; continue
        d = (b["volume_mm3"] - v) / v * 100
        flag = "" if abs(d) < 0.05 else "  <-- MISMATCH"
        bad += bool(flag)
        print(f"{name:<40} exp {v:12.1f}  got {b['volume_mm3']:12.1f}  {d:+.3f}%  faces {b['faces']}{flag}")
    for name in got:
        if name not in exp:
            print(f"EXTRA {name}"); bad += 1
    print("bodies", m["body_count"], "mismatches", bad)
    return 1 if bad else 0

if __name__ == "__main__":
    sys.exit(main())
