#!/usr/bin/env python3
"""Lay the flat parts from build/flat/*.dxf out on sheets, one set of sheets per thickness, with the grain in line.

  python3 nest_sheets.py [--sheet 1200x600] [--gap 4] [--margin 5] [--thicknesses 4,9]
        [--material "birch plywood"] [--codes 4=MS0523,9=MS0295]
        [--grain long|short|x|y|none] [--grain-extra-sheets 0] [--small-area 2500] [--layers cut|inner-outer]

Run it in the project folder (or pass --project), after export_flat.py.

Reads the per-part DXFs and build/flat/faces.json written by export_flat.py, checks each part (one outer
loop; outline area times thickness equals the body volume in build/expected.json) and packs the parts' boxes with
MaxRects. Writes to cutfiles/:
  <code>_<thickness>mm_sheet<N>_grain_horizontal.dxf  R12 DXF in mm. Holes, slots and windows are written before
                                    the outlines, so inner cuts come first. --layers cut (default): everything on one
                                    layer "cut" in blue, as Snijlab's drawing rules ask; --layers inner-outer: layer
                                    INNER (red) and OUTER (blue). The sheet is drawn with its grain along X
  <code>_<thickness>mm_sheet<N>_grain_horizontal.png  the same sheet with part codes and grain arrows
  <code> is the Snijlab material code (MS....) per thickness (--codes), so the material is clear from the file name
  (Snijlab's portal reads the code and the grain_horizontal keyword from the file name; check both per file when
  ordering). Without a code the name starts with the thickness. With --grain none the suffix _grain_horizontal is left off.
  parts.csv                   part, thickness, size, sheet, role, grain, pair
  grain.txt                   the grain plan: what was tried, what was chosen, which parts run against the default
No kerf compensation: the DXF is the part at its exact size.

Grain (references/cutting-files.md, "Grain direction"). --grain is the side of the sheet the face grain runs
along: long, short, x (the first --sheet size) or y (the second); none switches the rule off. The default is
Snijlab's stock: along the long side, except the 400 x 300 sheet, where it runs along the short side. Every sheet
is drawn with its grain horizontal (along DXF X), so a 400 x 300 sheet comes out 300 wide and 400 high. The
file names end in _grain_horizontal, which Snijlab's portal reads to set its grain option; check it per file when
ordering. Every part has a role
(build/grain.json `roles`, written by the generator; otherwise guessed: horizontal = plate, tilted = roof, vertical
at the largest wall thickness = facade, thinner = interior, a box under --small-area mm2 = small):
  - facade, roof, interior, small: the grain from faces.json (vertical for walls, up-slope for roofs) runs along the
    sheet's grain ("along"). Such a part only turns 180 degrees. A role group goes "across" as a whole when one of
    its parts only fits that way.
  - plate: free, any 90 degree turn.
  - Split pairs: two facade (or roof) panels in one plane, one stacked on the other along the grain, are cut as one
    block in their assembled position, with the split closed to --gap, and the same face up, so the grain runs on.
    build/grain.json `pairs` ([[a, b], ...]) replaces the automatic search; [] switches pairs off.
It also packs every part free (the old way) and relaxes the rule in this order until the sheet count is at most
the free count plus --grain-extra-sheets: interior free; small free; roofs across; facades across; both across.
Two more rows go beyond the rule (split pairs cut apart; then roofs free as well). They are listed so the user can
decide, and only chosen with --grain-allow-break. Everything is in cutfiles/grain.txt.
"""
import argparse, csv, glob, json, math, os, re, sys

ROOT = FLAT = OUT = None        # set in main(): the project folder, its build/flat and its cutfiles

# ---------------------------------------------------------------- DXF reading
def read_dxf(path):
    lines = open(path).read().splitlines()
    pairs = [(lines[i].strip(), lines[i + 1]) for i in range(0, len(lines) - 1, 2)]
    ents, in_ent, cur = [], False, None
    for code, val in pairs:
        if code == "2" and val.strip() == "ENTITIES": in_ent = True; continue
        if not in_ent: continue
        if code == "0":
            if cur: ents.append(cur)
            cur = None if val.strip() in ("ENDSEC", "EOF") else {"type": val.strip(), "g": []}
            if val.strip() == "ENDSEC": in_ent = False
            continue
        if cur is not None: cur["g"].append((code, val.strip()))
    loops = []
    for e in ents:
        layer = next((v for c, v in e["g"] if c == "8"), "0")
        if e["type"] == "LWPOLYLINE":
            pts, closed = [], False
            for c, v in e["g"]:
                if c == "70": closed = bool(int(v) & 1)
                elif c == "10": pts.append([float(v), 0.0, 0.0])
                elif c == "20": pts[-1][1] = float(v)
                elif c == "42": pts[-1][2] = float(v)
            if not closed: raise SystemExit(f"{path}: open polyline")
            loops.append((layer, [tuple(p) for p in pts]))
        elif e["type"] == "CIRCLE":
            g = dict(e["g"]); cx, cy, r = float(g["10"]), float(g["20"]), float(g["40"])
            loops.append((layer, [(cx - r, cy, 1.0), (cx + r, cy, 1.0)]))   # two half circles
        else:
            raise SystemExit(f"{path}: unexpected entity {e['type']} (export with join: true)")
    return loops

# ---------------------------------------------------------------- geometry
def arc_points(p, q, b, n=None):
    """points from p towards q (q itself excluded) along the arc with DXF bulge b (b > 0: counter-clockwise)"""
    th = 4 * math.atan(b)
    dx, dy = q[0] - p[0], q[1] - p[1]; c = math.hypot(dx, dy)
    d = c / (2 * math.tan(th / 2))                       # midpoint to centre, along the chord's left normal
    cx, cy = (p[0] + q[0]) / 2 - d * dy / c, (p[1] + q[1]) / 2 + d * dx / c
    R = c / (2 * abs(math.sin(th / 2)))
    a0 = math.atan2(p[1] - cy, p[0] - cx)
    n = n or max(4, int(abs(th) / (math.pi / 36)))
    return [(cx + R * math.cos(a0 + th * k / n), cy + R * math.sin(a0 + th * k / n)) for k in range(n)]

def polyline(loop):
    out = []
    for i, (x, y, b) in enumerate(loop):
        q = loop[(i + 1) % len(loop)]
        out += arc_points((x, y), q, b) if abs(b) > 1e-12 else [(x, y)]
    return out

def area(poly):
    return 0.5 * sum(poly[i][0] * poly[i - 1][1] - poly[i - 1][0] * poly[i][1] for i in range(len(poly)))

def transform(loop, ang, dx, dy):
    c, s = math.cos(ang), math.sin(ang)
    return [(x * c - y * s + dx, x * s + y * c + dy, b) for (x, y, b) in loop]

def bbox(pts):
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    return min(xs), min(ys), max(xs), max(ys)

def outline_pts(loops):
    return [q for lay, l, cd in loops if lay == "OUTLINE" for q in polyline(l)]

def rot_vec(v, ang):
    if v is None: return None
    c, s = math.cos(ang), math.sin(ang)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)

def dot(a, b): return sum(x * y for x, y in zip(a, b))
def cross(a, b): return [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
def unit(a):
    L = math.sqrt(dot(a, a)); return [x / L for x in a]

# ---------------------------------------------------------------- polygon distance (for closing a split pair)
def _pt_seg(p, a, b):
    dx, dy = b[0] - a[0], b[1] - a[1]; L2 = dx * dx + dy * dy
    t = 0.0 if L2 == 0 else max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L2))
    return math.hypot(p[0] - a[0] - t * dx, p[1] - a[1] - t * dy)

def _cross2(o, a, b): return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

def _seg_dist(p, q, r, s):
    d1, d2, d3, d4 = _cross2(r, s, p), _cross2(r, s, q), _cross2(p, q, r), _cross2(p, q, s)
    if ((d1 > 0) != (d2 > 0)) and ((d3 > 0) != (d4 > 0)): return 0.0
    return min(_pt_seg(p, r, s), _pt_seg(q, r, s), _pt_seg(r, p, q), _pt_seg(s, p, q))

def _inside(p, poly):
    c = False
    for i in range(len(poly)):
        a, b = poly[i - 1], poly[i]
        if (a[1] > p[1]) != (b[1] > p[1]) and p[0] < a[0] + (p[1] - a[1]) * (b[0] - a[0]) / (b[1] - a[1]): c = not c
    return c

def poly_dist(P, Q, cap):
    """Smallest distance between two closed polygons (0 when they overlap), or cap when it is at least cap."""
    if _inside(P[0], Q) or _inside(Q[0], P): return 0.0
    segs = lambda R: [(R[i - 1], R[i], min(R[i - 1][0], R[i][0]), min(R[i - 1][1], R[i][1]),
                       max(R[i - 1][0], R[i][0]), max(R[i - 1][1], R[i][1])) for i in range(len(R))]
    SQ = segs(Q); best = cap
    for p, q, x0, y0, x1, y1 in segs(P):
        for r, s, u0, v0, u1, v1 in SQ:
            if u0 > x1 + best or u1 < x0 - best or v0 > y1 + best or v1 < y0 - best: continue
            best = min(best, _seg_dist(p, q, r, s))
            if best == 0: return 0.0
    return best

# ---------------------------------------------------------------- parts
ROLES = ("facade", "roof", "interior", "small", "plate")

def min_box_angle(pts):
    """The turn that gives the smallest bounding box, lying down (long side along x)."""
    best = None
    for i in range(len(pts)):
        dx, dy = pts[(i + 1) % len(pts)][0] - pts[i][0], pts[(i + 1) % len(pts)][1] - pts[i][1]
        if math.hypot(dx, dy) < 1: continue
        ang = -math.atan2(dy, dx)
        for a2 in (ang, ang + math.pi / 2):
            x0, y0, x1, y1 = bbox([(x * math.cos(a2) - y * math.sin(a2), x * math.sin(a2) + y * math.cos(a2)) for x, y in pts])
            w, h = x1 - x0, y1 - y0
            if w < h - 1e-9: continue
            if best is None or w * h < best[0] - 1e-6: best = (w * h, a2, w, h)
    return best[1], best[2], best[3]

def load_parts(thicknesses, small_area):
    exp = json.load(open(os.path.join(ROOT, "build", "expected.json")))
    fpath = os.path.join(FLAT, "faces.json"); faces = json.load(open(fpath)) if os.path.exists(fpath) else {}
    gpath = os.path.join(ROOT, "build", "grain.json"); gcfg = json.load(open(gpath)) if os.path.exists(gpath) else {}
    names = {re.sub(r"[^A-Za-z0-9_-]+", "_", b).strip("_"): b for b in exp}
    parts, warn = [], []
    for f in sorted(glob.glob(os.path.join(FLAT, "*.dxf"))):
        key = os.path.splitext(os.path.basename(f))[0]
        if key not in names: continue
        body = names[key]
        raw = read_dxf(f)
        outer = [l for l in raw if l[0] == "OUTLINE"]; inner = [l for l in raw if l[0] != "OUTLINE"]
        if len(outer) != 1: raise SystemExit(f"{body}: {len(outer)} outer loops")
        a = abs(area(polyline(outer[0][1]))) - sum(abs(area(polyline(l[1]))) for l in inner)
        t = exp[body] / a
        tn = next((th for th in thicknesses if abs(t - th) < 0.05), None) if thicknesses else round(t, 1)
        if tn is None: raise SystemExit(f"{body}: outline area {a:.1f} mm2 gives thickness {t:.3f} mm, not one of {thicknesses}")
        tn = int(tn) if tn == int(tn) else tn
        code = body.split()[0] if re.match(r"^[A-Z]{1,3}\d{1,3}$", body.split()[0]) else body
        fr = faces.get(body) if faces.get(body, {}).get("x_dir") else None
        g = tuple(fr["grain"]) if fr and fr.get("grain") else None
        if fr is None: warn.append(f"{body}: no sketch frame in faces.json (run export_flat.py again); treated as free")
        _, w, h = min_box_angle(polyline(outer[0][1]))
        role = gcfg.get("roles", {}).get(body)
        if role is None:
            nz = abs(fr["normal"][2]) if fr else 1.0
            role = ("plate" if g is None else "roof") if nz >= 0.95 else "roof" if nz > 0.05 else "vertical"
        if role not in ROLES + ("vertical",): raise SystemExit(f"{body}: unknown role {role} in build/grain.json")
        parts.append(dict(body=body, code=code, t=tn, role=role, frame=fr, grain=g, g={code: g}, area=w * h,
                          loops=[(lay, l, code) for lay, l in raw], members=[body]))
    tmax = max([p["t"] for p in parts if p["role"] == "vertical"], default=0)
    for p in parts:
        if p["role"] == "vertical": p["role"] = "facade" if p["t"] == tmax else "interior"
        if p["grain"] is None and p["role"] != "plate": p["role"] = "plate"     # nothing to keep in line
        if p["body"] not in gcfg.get("roles", {}) and p["role"] != "plate" and p["area"] < small_area: p["role"] = "small"
    return parts, warn, gcfg

# ---------------------------------------------------------------- split pairs
def view_basis(p):
    """A view of a part's plane: v along its grain, u across, so the part itself is not mirrored."""
    fr = p["frame"]; xd, yd = fr["x_dir"], fr["y_dir"]
    v = unit([xd[i] * p["grain"][0] + yd[i] * p["grain"][1] for i in range(3)])
    u = unit(cross(v, fr["normal"]))
    if dot(xd, u) * dot(yd, v) - dot(yd, u) * dot(xd, v) < 0: u = [-x for x in u]
    return u, v

def to_view(p, u, v):
    fr = p["frame"]; xd, yd, o = fr["x_dir"], fr["y_dir"], fr["origin"]
    a, b, c, d = dot(xd, u), dot(yd, u), dot(xd, v), dot(yd, v)
    tu, tv = dot(o, u), dot(o, v); det = 1 if a * d - b * c > 0 else -1
    return [(lay, [(a * x + b * y + tu, c * x + d * y + tv, bl * det) for x, y, bl in l], cd) for lay, l, cd in p["loops"]]

def pair_test(A, B):
    """How well B continues A along the grain (the overlap across the grain as a fraction), or None."""
    if A["t"] != B["t"] or A["role"] != B["role"] or A["role"] not in ("facade", "roof"): return None
    if not (A["frame"] and B["frame"] and A["grain"] and B["grain"]): return None
    nA, nB = A["frame"]["normal"], B["frame"]["normal"]
    if abs(dot(nA, nB)) < 0.995: return None
    if abs(dot([b - a for a, b in zip(A["frame"]["origin"], B["frame"]["origin"])], nA)) > A["t"] + 2: return None
    u, v = view_basis(A)
    if abs(dot(view_basis(B)[1], v)) < 0.99: return None
    PA, PB = outline_pts(to_view(A, u, v)), outline_pts(to_view(B, u, v))
    a0, b0, a1, b1 = bbox(PA); c0, d0, c1, d1 = bbox(PB)
    ov = min(a1, c1) - max(a0, c0)
    if ov < 0.3 * min(a1 - a0, c1 - c0): return None
    if abs((b0 + b1) / 2 - (d0 + d1) / 2) < 0.25 * min(b1 - b0, d1 - d0): return None    # side by side, not stacked
    if poly_dist(PA, PB, 2 * A["t"] + 3) >= 2 * A["t"] + 3: return None
    return ov / min(a1 - a0, c1 - c0)

def make_block(A, B, gap):
    """A and B in their assembled position, seen from the same side, the split closed to `gap`."""
    u, v = view_basis(A)
    LA, LB = to_view(A, u, v), to_view(B, u, v)
    PA, PB = outline_pts(LA), outline_pts(LB)
    up = 1 if (bbox(PB)[1] + bbox(PB)[3]) > (bbox(PA)[1] + bbox(PA)[3]) else -1
    span = (bbox(PA)[3] - bbox(PA)[1]) + (bbox(PB)[3] - bbox(PB)[1])
    best = None
    # The split can be L-shaped (a gable rising beside the upper panel): try directions from straight away from A
    # to sideways, and keep the shortest move that leaves exactly `gap` between the two outlines.
    for deg in range(-75, 76, 15):
        du, dv = math.sin(math.radians(deg)), up * math.cos(math.radians(deg))
        d = lambda s: poly_dist(PA, [(x + du * s, y + dv * s) for x, y in PB], gap + 1)
        hi = 0.0
        while d(hi) < gap - 1e-6 and hi <= span + 10 * gap: hi += gap
        if hi > span + 10 * gap: continue
        step, lo = gap, hi - gap
        while d(lo) >= gap - 1e-6 and lo > -span:
            step *= 2; lo = hi - step
        for _ in range(40):
            mid = (lo + hi) / 2
            if d(mid) >= gap - 1e-6: hi = mid
            else: lo = mid
        if best is None or abs(hi) < abs(best[0]) - 1e-6: best = (hi, du * hi, dv * hi)
    if best is None: raise SystemExit(f"cannot separate {A['body']} and {B['body']}")
    _, su, sv = best
    LB = [(lay, [(x + su, y + sv, b) for x, y, b in l], cd) for lay, l, cd in LB]
    return dict(body=f"{A['body']} + {B['body']}", code=f"{A['code']}+{B['code']}", t=A["t"], role=A["role"],
                frame=None, grain=(0.0, 1.0), g={A["code"]: (0.0, 1.0), B["code"]: (0.0, 1.0)},
                loops=LA + LB, members=[A["body"], B["body"]], parts=[A, B], closed=(su, sv * up))

def find_blocks(parts, gcfg, gap):
    byname = {p["body"]: p for p in parts}
    if gcfg.get("pairs") is not None:
        pairs = [tuple(pr) for pr in gcfg["pairs"]]
        for pr in pairs:
            for n in pr:
                if n not in byname: raise SystemExit(f"build/grain.json pairs: no part {n}")
    else:
        cand = []
        for i, A in enumerate(parts):
            for B in parts[i + 1:]:
                s = pair_test(A, B)
                if s: cand.append((s, A["body"], B["body"]))
        pairs, used = [], set()
        for s, a, b in sorted(cand, reverse=True):
            if a in used or b in used: continue
            pairs.append((a, b)); used.update((a, b))
    blocks = []
    for a, b in pairs:
        A, B = byname[a], byname[b]
        if not (A["frame"] and B["frame"] and A["grain"] and B["grain"]): raise SystemExit(f"pair {a} + {b}: no grain")
        if A["area"] < B["area"]: A, B = B, A          # the larger part is the reference
        blocks.append(make_block(A, B, gap))
    return blocks

# ---------------------------------------------------------------- orientation
def orient(item, mode, G):
    """Turn an item: `free` = smallest box, any 90 degree turn later; `along`/`across` = its grain parallel or
    perpendicular to the sheet's grain axis G, only a 180 degree turn (which does not change its box)."""
    if mode == "free" or item["grain"] is None:
        ang, _, _ = min_box_angle(outline_pts(item["loops"])); rotok = True; mode = "free"
    else:
        target = (0.0 if G == "x" else math.pi / 2) + (math.pi / 2 if mode == "across" else 0.0)
        ang = target - math.atan2(item["grain"][1], item["grain"][0]); rotok = False
    loops = [(lay, transform(l, ang, 0, 0), cd) for lay, l, cd in item["loops"]]
    x0, y0, x1, y1 = bbox(outline_pts(loops))
    loops = [(lay, transform(l, 0, -x0, -y0), cd) for lay, l, cd in loops]
    return dict(item, loops=loops, g={k: rot_vec(v, ang) for k, v in item["g"].items()},
                w=x1 - x0, h=y1 - y0, rotok=rotok, mode=mode)

def fits(o, UW, UH):
    return (o["w"] <= UW + 1e-9 and o["h"] <= UH + 1e-9) or (o["rotok"] and o["h"] <= UW + 1e-9 and o["w"] <= UH + 1e-9)

def build_items(parts, blocks, cfg, G, UW, UH):
    """The items to pack for one configuration: {role: along|across|free, "pairs": bool}."""
    items, used = [], set()
    if cfg.get("pairs"):
        for b in blocks: items.append(b); used.update(b["members"])
    items += [p for p in parts if p["body"] not in used]
    out, notes, modes = [], [], {}
    for role in ROLES:
        grp = [it for it in items if it["role"] == role]
        if not grp: continue
        want = cfg.get(role, "free") if role != "plate" else "free"
        if want == "free":
            out += [orient(it, "free", G) for it in grp]; modes[role] = "free"; continue
        other = "across" if want == "along" else "along"
        if all(fits(orient(it, want, G), UW, UH) for it in grp): mode = want
        elif all(fits(orient(it, other, G), UW, UH) for it in grp):
            mode = other; notes.append(f"{role}: every part goes {other}, because "
                + ", ".join(it["code"] for it in grp if not fits(orient(it, want, G), UW, UH)) + f" only fits {other}")
        else: mode = want
        modes[role] = mode
        for it in grp:
            o = orient(it, mode, G)
            if fits(o, UW, UH): out.append(o); continue
            if "parts" in it:
                notes.append(f"pair {it['code']} does not fit {mode}: cut apart")
                subs = it["parts"]
            else:
                subs = [it]
            for s in subs:
                o = orient(s, mode, G)
                if not fits(o, UW, UH):
                    o = orient(s, "free", G); notes.append(f"{s['code']} does not fit {mode}: free")
                out.append(o)
    return out, notes, modes

# ---------------------------------------------------------------- packing (MaxRects)
def _score(rule, si, fx, fy, fw, fh, w, h):
    lo, hi = sorted((fw - w, fh - h))
    if rule == "bssf": return (si, lo, hi)                 # best short side fit
    if rule == "blsf": return (si, hi, lo)                 # best long side fit
    if rule == "baf":  return (si, fw * fh - w * h, lo)    # best area fit
    return (si, fy + h, fx)                                # bottom-left

def _pack_once(order, W, H, gap, margin, rule="bssf"):
    """Each part is a box w x h (+gap); free space is a list of maximal free rectangles per sheet."""
    UW, UH = W - 2 * margin + gap, H - 2 * margin + gap        # usable area, each box grows by gap
    sheets = []
    for p in order:
        best = None
        for si, sh in enumerate(sheets + [None]):
            free = sh["free"] if sh else [(0.0, 0.0, UW, UH)]
            for (fx, fy, fw, fh) in free:
                for rot in ((False, True) if p["rotok"] else (False,)):
                    w, h = (p["h"], p["w"]) if rot else (p["w"], p["h"])
                    w += gap; h += gap
                    if w <= fw + 1e-9 and h <= fh + 1e-9:
                        score = _score(rule, si, fx, fy, fw, fh, w, h)
                        if best is None or score < best[0]: best = (score, si, fx, fy, w, h, rot)
            if best and best[1] == si: break        # fill earlier sheets first
        if best is None:
            raise SystemExit(f"{p['body']} ({p['w']:.0f} x {p['h']:.0f} mm, {p['mode']}) does not fit on a {W:.0f} x {H:.0f} sheet")
        _, si, x, y, w, h, rot = best
        if si == len(sheets): sheets.append(dict(free=[(0.0, 0.0, UW, UH)], parts=[]))
        sh = sheets[si]
        sh["parts"].append((p, x + margin, y + margin, rot))
        new = []
        for (fx, fy, fw, fh) in sh["free"]:                  # split every free rectangle the box overlaps
            if x >= fx + fw or x + w <= fx or y >= fy + fh or y + h <= fy: new.append((fx, fy, fw, fh)); continue
            if x > fx: new.append((fx, fy, x - fx, fh))
            if x + w < fx + fw: new.append((x + w, fy, fx + fw - x - w, fh))
            if y > fy: new.append((fx, fy, fw, y - fy))
            if y + h < fy + fh: new.append((fx, y + h, fw, fy + fh - y - h))
        sh["free"] = [r for i, r in enumerate(new) if not any(
            j != i and o[0] <= r[0] and o[1] <= r[1] and o[0] + o[2] >= r[0] + r[2] and o[1] + o[3] >= r[1] + r[3]
            and (o != r or j < i) for j, o in enumerate(new))]
    return sheets

def pack(parts, W, H, gap, margin, tries=400):
    """Try every sort order with every placement rule, then seeded shuffles of the best orders.
    Keep the fewest sheets, then the emptiest last sheet (easier to leave off or reuse)."""
    import random
    keys = [lambda p: -p["w"] * p["h"], lambda p: -max(p["w"], p["h"]), lambda p: -p["h"], lambda p: -(p["w"] + p["h"])]
    rules = ("bssf", "blsf", "baf", "bl")
    best = None
    def consider(order, rule):
        nonlocal best
        res = _pack_once(order, W, H, gap, margin, rule)
        last = sum(p["w"] * p["h"] for p, *_ in res[-1]["parts"])
        if best is None or (len(res), last) < (len(best[0]), best[1]): best = (res, last, order, rule)
    for k in keys:
        for r in rules: consider(sorted(parts, key=k), r)
    rnd = random.Random(1)
    for _ in range(tries if len(parts) > 1 else 0):     # swap a few neighbours in the best order so far
        order = list(best[2])
        for _ in range(rnd.randint(1, 4)):
            i = rnd.randrange(len(order) - 1); j = min(len(order) - 1, i + rnd.randint(1, 3))
            order[i], order[j] = order[j], order[i]
        consider(order, rnd.choice(rules))
    out = []
    for sh in best[0]:
        o = dict(parts=[])
        for p, x, y, rot in sh["parts"]: place(p, o, x, y, rot)
        out.append(o)
    return out

def place(p, sh, x, y, rot):
    if rot:
        loops = [(lay, transform(l, math.pi / 2, p["h"], 0), cd) for lay, l, cd in p["loops"]]
        g = {k: rot_vec(v, math.pi / 2) for k, v in p["g"].items()}
    else:
        loops, g = p["loops"], p["g"]
    loops = [(lay, [(a + x, b + y, c) for a, b, c in l], cd) for lay, l, cd in loops]
    sh["parts"].append(dict(p, placed=loops, g=g, x=x, y=y, rot=rot))

# ---------------------------------------------------------------- writing
def write_dxf(path, sheet, W, H, style="cut"):
    o = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "4",
         "9", "$EXTMIN", "10", "0.0", "20", "0.0", "9", "$EXTMAX", "10", f"{W:.3f}", "20", f"{H:.3f}", "0", "ENDSEC",
         "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", "2"]
    layer_of = {"cut": {"INNER": "cut", "OUTER": "cut"}, "inner-outer": {"INNER": "INNER", "OUTER": "OUTER"}}[style]
    for name, col in ((("cut", 5),) if style == "cut" else (("INNER", 1), ("OUTER", 5))):
        o += ["0", "LAYER", "2", name, "70", "0", "62", str(col), "6", "CONTINUOUS"]
    o += ["0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    for lay_want in ("INNER", "OUTER"):            # holes first, then outlines
        for p in sheet["parts"]:
            for lay, loop, cd in p["placed"]:
                L = "OUTER" if lay == "OUTLINE" else "INNER"
                if L != lay_want: continue
                o += ["0", "POLYLINE", "8", layer_of[L], "66", "1", "70", "1", "10", "0.0", "20", "0.0", "30", "0.0"]
                for x, y, b in loop:
                    o += ["0", "VERTEX", "8", layer_of[L], "10", f"{x:.4f}", "20", f"{y:.4f}", "30", "0.0"]
                    if abs(b) > 1e-12: o += ["42", f"{b:.8f}"]
                o += ["0", "SEQEND", "8", layer_of[L]]
    o += ["0", "ENDSEC", "0", "EOF"]
    open(path, "w").write("\n".join(o) + "\n")

def grain_state(v, G):
    """along / across the sheet's grain, or - for no grain."""
    if v is None or G is None: return "-"
    return "along" if abs(v[0] if G == "x" else v[1]) > 0.99 else "across" if abs(v[1] if G == "x" else v[0]) > 0.99 else "skew"

def write_png(path, sheet, W, H, title, G):
    from PIL import Image, ImageDraw, ImageFont
    k = 1600 / W; img = Image.new("RGB", (1600, int(H * k) + 40), "white"); d = ImageDraw.Draw(img)
    font = None
    for f in ("/System/Library/Fonts/Helvetica.ttc", "DejaVuSans.ttf", "Arial.ttf", "arial.ttf"):
        try: font = ImageFont.truetype(f, 18); break
        except Exception: pass
    font = font or ImageFont.load_default()
    Y = lambda y: int(H * k) + 40 - int(y * k) - 1
    d.rectangle([0, Y(H), int(W * k) - 1, Y(0)], outline=(150, 150, 150))
    for p in sheet["parts"]:
        for lay, loop, cd in p["placed"]:
            if lay == "OUTLINE":
                d.polygon([(int(x * k), Y(y)) for x, y in polyline(loop)], outline=(0, 0, 200), fill=(235, 225, 200))
        for lay, loop, cd in p["placed"]:
            if lay != "OUTLINE":
                d.polygon([(int(x * k), Y(y)) for x, y in polyline(loop)], outline=(200, 0, 0), fill="white")
        for cd, gv in p["g"].items():
            x0, y0, x1, y1 = bbox([q for lay, l, c in p["placed"] if c == cd and lay == "OUTLINE" for q in polyline(l)])
            cx, cy = int((x0 + x1) / 2 * k), Y((y0 + y1) / 2)
            d.text((cx, cy), cd, fill=(0, 0, 0), font=font, anchor="mm")
            if gv is None: continue
            L = max(8, min(22, 0.35 * min(x1 - x0, y1 - y0) * k))
            ax, ay = cx, cy + 13 + L * abs(gv[1])                           # below the label
            col = (0, 140, 0) if grain_state(gv, G) == "along" else (220, 120, 0)
            ex, ey = gv[0] * L, -gv[1] * L
            d.line([(ax - ex, ay - ey), (ax + ex, ay + ey)], fill=col, width=3)
            for sx in (1, -1):                       # a head at both ends: grain is an axis, not a direction
                hx, hy = ax + sx * ex, ay + sx * ey; bx, by = -sx * ex / L * 7, -sx * ey / L * 7
                d.polygon([(hx, hy), (hx + bx - by * 0.6, hy + by + bx * 0.6), (hx + bx + by * 0.6, hy + by - bx * 0.6)], fill=col)
    d.text((8, 8), title, fill=(0, 0, 0), font=font)
    img.save(path)

# ---------------------------------------------------------------- main
CONFIGS = [   # the order in which the grain rule is relaxed
    ("grain rule as planned", dict(facade="along", roof="along", interior="along", small="along", pairs=True)),
    ("interior walls free", dict(facade="along", roof="along", interior="free", small="along", pairs=True)),
    ("+ small parts free", dict(facade="along", roof="along", interior="free", small="free", pairs=True)),
    ("+ roofs across", dict(facade="along", roof="across", interior="free", small="free", pairs=True)),
    ("+ facades across, roofs along", dict(facade="across", roof="along", interior="free", small="free", pairs=True)),
    ("+ facades and roofs across", dict(facade="across", roof="across", interior="free", small="free", pairs=True)),
]
BREAK = [   # beyond the rule: only chosen with --grain-allow-break, otherwise listed so the user can decide
    ("! split pairs cut apart", dict(facade="along", roof="along", interior="free", small="free", pairs=False)),
    ("! pairs apart, roofs free", dict(facade="along", roof="free", interior="free", small="free", pairs=False)),
]
FREE = ("every part free (no grain rule)", dict(pairs=False))

def main():
    global ROOT, FLAT, OUT
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--project", help="project folder (default: the current folder)")
    ap.add_argument("--sheet", default="1200x600", help="sheet size in mm, W x H (default: Snijlab's 1200x600)"); ap.add_argument("--gap", type=float, default=4)
    ap.add_argument("--margin", type=float, default=5)
    ap.add_argument("--thicknesses", default="",
                    help="sheet thicknesses in mm, comma separated; every part must match one (default: taken from the parts)")
    ap.add_argument("--material", default="birch plywood", help="material name for the PNG titles")
    ap.add_argument("--codes", default="",
                    help="Snijlab material code per thickness (thickness=code, comma separated), put at the start of the file name, "
                         "e.g. birch plywood 4=MS0523,9=MS0295 "
                         "(see references/materials-and-stock.md; check them before ordering)")
    ap.add_argument("--layers", choices=("cut", "inner-outer"), default="cut",
                    help="cut: one blue layer 'cut' (Snijlab's drawing rules); inner-outer: INNER red, OUTER blue")
    ap.add_argument("--grain", choices=("long", "short", "x", "y", "none"), default=None,
                    help="side of the sheet the face grain runs along: long, short, x = the first --sheet size, y = the "
                         "second; none = no grain rule. Default: Snijlab stock, the long side, but the short side of 400x300")
    ap.add_argument("--grain-extra-sheets", type=int, default=0,
                    help="how many sheets more than free nesting the grain rule may cost per thickness (default 0)")
    ap.add_argument("--grain-allow-break", action="store_true",
                    help="also allow cutting split pairs apart and freeing the roofs when the rule costs too many sheets")
    ap.add_argument("--small-area", type=float, default=2500,
                    help="a part without a role in build/grain.json whose box is under this many mm2 counts as small")
    ap.add_argument("--tries", type=int, default=400, help="shuffles per packing")
    a = ap.parse_args()
    ROOT = os.path.abspath(a.project or os.environ.get("MAQUETTE_PROJECT") or os.getcwd())
    FLAT = os.path.join(ROOT, "build", "flat"); OUT = os.path.join(ROOT, "cutfiles")
    if not os.path.exists(os.path.join(FLAT, "faces.json")):
        sys.exit(f"{FLAT}/faces.json not found: run export_flat.py first (in the project folder, or pass --project)")
    SW, SH = (float(v) for v in a.sheet.lower().split("x"))
    if a.grain is None:   # Snijlab stock: grain along the long side, except the 400 x 300 sheet
        a.grain = "short" if sorted((SW, SH)) == [300.0, 400.0] else "long"
        print(f"note: sheet grain along the {a.grain} side (Snijlab stock); pass --grain if this stock differs")
    if a.grain == "none":
        G, W, H = None, SW, SH
    else:                 # draw the sheet with its grain along X: horizontal in the DXF
        W = {"x": SW, "y": SH, "long": max(SW, SH), "short": min(SW, SH)}[a.grain]; H = SW + SH - W; G = "x"
    UW, UH = W - 2 * a.margin, H - 2 * a.margin
    os.makedirs(OUT, exist_ok=True)
    for f in glob.glob(os.path.join(OUT, "*mm_sheet*")): os.remove(f)
    codes = {float(k): v for k, v in (kv.split("=") for kv in a.codes.split(",") if kv)}
    parts, warn, gcfg = load_parts(tuple(float(v) for v in a.thicknesses.split(",") if v), a.small_area)
    for w_ in warn: print("warning:", w_)
    rows, report = [], []
    for t in sorted({p["t"] for p in parts}, reverse=True):
        group = [p for p in parts if p["t"] == t]
        if G is None:
            items, notes, modes = build_items(group, [], FREE[1], "x", UW, UH)
            sheets = pack(items, W, H, a.gap, a.margin, a.tries); chosen = FREE[0]; blocks = []
        else:
            blocks = find_blocks(group, gcfg, a.gap)
            report.append(f"{t} mm: sheet {W:.0f} x {H:.0f} mm, grain along the {W:.0f} mm side ({a.grain}), "
                          "drawn horizontal")
            for b in blocks:
                report.append(f"  pair {b['code']}: {b['members'][0]} + {b['members'][1]}, split closed to {a.gap:g} mm "
                              f"(upper part moved {b['closed'][1]:+.1f} mm along the grain, {b['closed'][0]:+.1f} mm across)")
            free_sheets = pack(build_items(group, [], FREE[1], G, UW, UH)[0], W, H, a.gap, a.margin, a.tries)
            tried, cache = [(FREE[0], free_sheets, [], {})], {}
            for name, cfg in CONFIGS + BREAK:
                items, notes, modes = build_items(group, blocks, cfg, G, UW, UH)
                sig = (tuple(sorted(modes.items())), tuple(sorted(it["body"] for it in items)))
                if sig not in cache: cache[sig] = pack(items, W, H, a.gap, a.margin, a.tries)
                tried.append((name, cache[sig], notes, modes))
            limit = len(free_sheets) + a.grain_extra_sheets
            allowed = tried[1:] if a.grain_allow_break else tried[1:1 + len(CONFIGS)]
            ok = [tr for tr in allowed if len(tr[1]) <= limit]
            pick = ok[0] if ok else min(allowed, key=lambda tr: len(tr[1]))
            chosen, sheets = pick[0], pick[1]
            report.append(f"  {'configuration':<34} sheets  last sheet  roles")
            for name, shs, notes, modes in tried:
                last = sum(p["w"] * p["h"] for p in shs[-1]["parts"]) / (W * H)
                mark = "  <- chosen" if name == chosen else ""
                report.append(f"  {name:<34} {len(shs):>6}  {last:>9.0%}  "
                              + ", ".join(f"{r} {m}" for r, m in modes.items()) + mark)
            for n in dict.fromkeys(pick[2]): report.append(f"  note: {n}")
            if not ok:
                report.append(f"  no configuration within the rule stays within {limit} sheet(s): took the fewest. "
                              "Ask the user: accept the extra sheet (--grain-extra-sheets), or allow the ! rows (--grain-allow-break)")
            if not a.grain_allow_break: report.append("  rows marked ! break pairs or free the roofs: listed only, see --grain-allow-break")
        for i, sh in enumerate(sheets, 1):
            name = f"{codes[float(t)]}_{t}mm_sheet{i}" if float(t) in codes else f"{t}mm_sheet{i}"
            if G is not None: name += "_grain_horizontal"
            base = os.path.join(OUT, name)
            # sanity: no two bounding boxes overlap, all inside the sheet
            boxes = [bbox([q for lay, l, cd in p["placed"] for q in polyline(l)]) for p in sh["parts"]]
            for j, b in enumerate(boxes):
                assert b[0] >= a.margin - 0.01 and b[1] >= a.margin - 0.01 and b[2] <= W - a.margin + 0.01 and b[3] <= H - a.margin + 0.01, sh["parts"][j]["body"]
                for c in boxes[j + 1:]:
                    assert b[2] + a.gap - 0.01 <= c[0] or c[2] + a.gap - 0.01 <= b[0] or b[3] + a.gap - 0.01 <= c[1] or c[3] + a.gap - 0.01 <= b[1]
            write_dxf(base + ".dxf", sh, W, H, a.layers)
            gtxt = "" if G is None else ", grain horizontal (green: along the grain)"
            write_png(base + ".png", sh, W, H, f"{t} mm {a.material}, sheet {i} of {len(sheets)} ({W:.0f} x {H:.0f} mm){gtxt}", G)
            used = sum(p["w"] * p["h"] for p in sh["parts"]) / (W * H)
            print(f"{t} mm sheet {i}: {len(sh['parts'])} items, {used:.0%} of the sheet in part boxes")
            for p in sh["parts"]:
                for m in p.get("parts", [p]):
                    x0, y0, x1, y1 = bbox([q for lay, l, cd in p["placed"] if cd == m["code"] and lay == "OUTLINE" for q in polyline(l)])
                    partner = next((o["body"] for o in p.get("parts", []) if o["body"] != m["body"]), "")
                    rows.append((m["body"], t, f"{x1 - x0:.1f} x {y1 - y0:.1f}", name, m["role"], grain_state(p["g"][m["code"]], G), partner))
        print(f"{t} mm: {chosen}")
    against = sorted(r[0] for r in rows if r[4] in ("facade", "roof", "interior", "small") and r[5] != "along")
    if G is not None:
        report.append("parts not along the sheet grain: " + (", ".join(against) if against else "none"))
        report.append('ordering at Snijlab: the file names end in _grain_horizontal, which sets the grain option; check it is on '
                      "for every file (the grain runs along X in each DXF)")
    for w_ in warn: report.append("warning: " + w_)
    open(os.path.join(OUT, "grain.txt"), "w").write("\n".join(report) + "\n")
    print("\n".join(report))
    with open(os.path.join(OUT, "parts.csv"), "w", newline="") as f:
        w = csv.writer(f); w.writerow(["part", "thickness_mm", "size_mm", "sheet", "role", "grain", "pair"])
        w.writerows(sorted(rows, key=lambda r: r[0]))
    print(f"{len(rows)} parts")

if __name__ == "__main__":
    main()
