#!/usr/bin/env python3
"""Generate the SolidCraft build of a laser-cut house model: the worked example of the house-scale-model skill.

The example is a plain two-storey house with a gable roof, 7.2 x 9.6 m inside, at 1:25:
  - ground floor: four façades and three interior walls, standing on the base plate with finger joints;
  - first floor: a loose floor plate with a stair hole, two gables and two eave walls glued against its edge (no
    visible finger ends in the façade), four interior walls with fingers into the floor plate;
  - roof: two plates meeting at the ridge, resting on the gables, lifting off.

Copy this file to your project's tools/build_model.py and replace the HOUSE DATA section (parameters, walls, stair
hole, roof) with your own house. Keep the machinery: E, param, wall, tab_positions, the slot registry, the
poka-yoke finger patterns and the files written at the end.

  python3 tools/build_model.py                 # writes build/*.json in the current folder (the project)
  python3 tools/build_model.py --project DIR   # or in DIR

Model frame: X east, Y north, Z up, in model mm. Origin at the inner south-west corner of the ground floor; Z = 0
on top of the base plate. Wall data is in real millimetres (measured inside faces, as a measurement report gives
them) and becomes "<mm> mm / S", so every size follows the scale parameter S in SolidCraft. Wall thicknesses are
model mm (sheet thickness), not real.

Writes to <project>/build/:
  00_params.json ... 09_cleanup_groups.json   SolidCraft command batches, run in order (run_all.json does that)
  run_all.json        the batches plus a final measure, for scripts/mcpcall.py --file
  expected.json       volume per body for the default parameters (scripts/check_volumes.py)
  press_fit.json      the intended finger/slot overlap per wall (scripts/check_interference.py)
  fingers.json        every wall's fingers (scripts/check_pokayoke.py)
  grain.json          grain role per part (scripts/export_flat.py, scripts/nest_sheets.py)
  groups.json         body groups (scripts/make_groups.py)
  scene.json          base plate centre and size, and the flyover states (scripts/flyover.py)
"""
import argparse, itertools, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--project", default=os.environ.get("MAQUETTE_PROJECT", os.getcwd()),
                help="project folder (default: the current folder)")
ARGS = ap.parse_args()
OUT = os.path.join(os.path.abspath(ARGS.project), "build")


# ------------------------------------------------------------------ expressions
class E:
    """A SolidCraft expression string together with its value for the default parameters."""
    def __init__(self, expr, val):
        self.expr, self.val = expr, float(val)
    @staticmethod
    def of(x):
        return x if isinstance(x, E) else E(repr(round(float(x), 6)), x)
    def _op(self, o, sym, f):
        o = E.of(o)
        return E(f"({self.expr} {sym} {o.expr})", f(self.val, o.val))
    def __add__(self, o): return self._op(o, "+", lambda a, b: a + b)
    def __radd__(self, o): return E.of(o) + self
    def __sub__(self, o): return self._op(o, "-", lambda a, b: a - b)
    def __rsub__(self, o): return E.of(o) - self
    def __mul__(self, o): return self._op(o, "*", lambda a, b: a * b)
    def __rmul__(self, o): return E.of(o) * self
    def __truediv__(self, o): return self._op(o, "/", lambda a, b: a / b)
    def __neg__(self): return E(f"(-{self.expr})", -self.val)
    def __repr__(self): return f"E({self.expr!r}={self.val:.3f})"

def emin(*xs):
    xs = [E.of(x) for x in xs]
    return E("min(" + ", ".join(x.expr for x in xs) + ")", min(x.val for x in xs))

PARAMS, P = [], {}

def param(name, expr, val, unit=None, comment=""):
    """A SolidCraft parameter. It may only refer to parameters added before it."""
    PARAMS.append((name, expr, unit, comment))
    P[name] = E(name, val)
    return P[name]

S = 25.0                       # the scale, 1:S. Keep it in step with the parameter S below.
def mm(real):
    """Real-world millimetres -> model expression."""
    return E(f"({round(real)} mm / S)", round(real) / S)


# ================================================================== HOUSE DATA (replace with your house)
# --- general
param("S", repr(S), S, "", "scale 1:S")
param("t_base", "9 mm", 9, comment="base plate thickness")
param("t_floor", "9 mm", 9, comment="first-floor plate thickness")
param("t_ext", "9 mm", 9, comment="exterior wall thickness")
param("t_int", "4 mm", 4, comment="interior wall thickness")
param("t_roof", "4 mm", 4, comment="roof plate thickness")
# --- finger joints. The fit rule (drawn geometry; the laser cuts on the line, no kerf compensation):
#   slot width  = plate thickness + mat_tol - kerf      slot length = finger - 2 * kerf - press
# Too wide is solved with glue; too narrow means sanding. Tune with a test strip (scripts/test_strip.py).
param("tab_w_ext", "t_ext + 2 mm", 11, comment="finger length along an exterior wall (the finger is drawn to size)")
param("tab_w_int", "t_int + 2 mm", 6, comment="finger length along an interior wall")
param("kerf", "0.075 mm", 0.075, comment="effective laser kerf")
param("mat_tol", "0.175 mm", 0.175, comment="sheet thickness tolerance")
param("press", "0 mm", 0, comment="press fit along the finger, 0 to 0.1 mm")
param("slot_clr", "mat_tol - kerf", 0.1, comment="drawn slot wider than the plate thickness")
param("slot_clamp", "2 * kerf + press", 0.15, comment="drawn slot shorter than the finger")
param("margin", "40 mm", 40, comment="base plate margin around the house")
param("void_lip", "3 mm", 3, comment="plate kept between a floor hole and a wall slot")
# --- the house, real mm
Wx_real, Wy_real = 7200, 9600                       # inside width (x, east-west) and depth (y, north-south)
param("Wx", f"{Wx_real} mm / S", Wx_real / S, comment="inside width east-west")
param("Wy", f"{Wy_real} mm / S", Wy_real / S, comment="inside depth north-south")
param("h_gf", "2600 mm / S", 2600 / S, comment="ground-floor wall height (ceiling)")
param("door_head", "2100 mm / S", 2100 / S, comment="top of the doors")
param("win_sill", "900 mm / S", 900 / S, comment="standard window sill")
param("win_head", "2100 mm / S", 2100 / S, comment="standard window head")
param("big_sill", "600 mm / S", 600 / S, comment="living-room window sill")
param("big_head", "2300 mm / S", 2300 / S, comment="living-room window head")
param("kitchen_sill", "1000 mm / S", 1000 / S, comment="kitchen window sill")
param("z1", "h_gf + t_floor", 2600 / S + 9, comment="top of the first-floor plate")
param("h1_ceil", "2500 mm / S", 2500 / S, comment="first-floor ceiling (interior walls)")
param("h1_sill", "900 mm / S", 900 / S, comment="first-floor window sill")
param("h1_head", "2100 mm / S", 2100 / S, comment="first-floor window and door head")
# --- roof: a symmetric gable roof, the ridge along Y. Heights above z1, measured on photos (references/facades.md)
param("h_eave", "1300 mm / S", 1300 / S, comment="roof underside at the outer face of the eave walls (above z1)")
param("h_ridge", "4600 mm / S", 4600 / S, comment="roof underside at the ridge (above z1)")
param("eave_ov", "300 mm / S", 300 / S, comment="roof overhang at the eaves")
param("verge_ov", "150 mm / S", 150 / S, comment="roof overhang at the gables")

t_ext, t_int, t_base, t_roof, t_floor = P["t_ext"], P["t_int"], P["t_base"], P["t_roof"], P["t_floor"]
I2, Ex = t_int / 2, t_ext
Wx, Wy, H, z1, h1 = P["Wx"], P["Wy"], P["h_gf"], P["z1"], P["h1_ceil"]
DH, WS, WH = P["door_head"], P["win_sill"], P["win_head"]
FL = None          # an opening with sill FL starts at the floor (a door)

param("x_west", "-t_ext", -9, comment="x of the outer face of the west wall")
param("x_east", "Wx + t_ext", Wx.val + 9, comment="x of the outer face of the east wall")
param("x_ridge", "(x_west + x_east) / 2", (Wx.val) / 2, comment="x of the ridge")
param("roof_tan", "(h_ridge - h_eave) / (x_ridge - x_west)",
      (P["h_ridge"].val - P["h_eave"].val) / (P["x_ridge"].val - P["x_west"].val), "", "roof slope (tan)")
param("roof_ang", "atan(roof_tan)", math.degrees(math.atan(P["roof_tan"].val)), "deg", "roof pitch")

def z_roof(x):
    """Roof underside (absolute z) at model x, as an expression."""
    zw = z1 + P["h_eave"] + (x - P["x_west"]) * P["roof_tan"]
    ze = z1 + P["h_eave"] + (P["x_east"] - x) * P["roof_tan"]
    return zw if zw.val < ze.val else ze

def z_roof_val(x):
    return min(z1.val + P["h_eave"].val + (x - P["x_west"].val) * P["roof_tan"].val,
               z1.val + P["h_eave"].val + (P["x_east"].val - x) * P["roof_tan"].val)


# ------------------------------------------------------------------ walls
# axis "x": the wall runs along X at a fixed Y; "y": along Y. across/run = (min, max), model mm (E) or real mm.
# top: ("flat", z) absolute; ("roof", z) built to z, then cut by the roof planes where they are lower (axis "x"
#   only: a wall across the ridge keeps the slope in its own plane; a wall parallel to the ridge gets a flat top
#   at the height of its lowest face, see yflat()).
# openings: (a, b, sill, head): a, b along the wall (real mm in world coordinates, or E); sill and head above the
#   level's floor; sill FL (None) = from the floor.
# kind: "ext" (façade, t_ext) or "int" (t_int). tabs=False: glued, no fingers.
# bottom: absolute z of the lower edge (default: the level's floor).
WALLS = []

def wall(code, name, level, axis, across, run, top, kind, openings=(), tabs=True, bottom=None):
    def e(v): return v if isinstance(v, E) else mm(v)
    WALLS.append(dict(code=code, name=name, level=level, axis=axis, across=tuple(e(v) for v in across),
                      run=tuple(e(v) for v in run), top=top, kind=kind, openings=list(openings), tabs=tabs,
                      bottom=bottom))

def iwall(pos):
    """across range of an interior wall centred on real-mm position pos"""
    return (mm(pos) - I2, mm(pos) + I2)

xW, xE = P["x_west"], P["x_east"]
# ---------------- ground floor (level "gf": floor z = 0, plate "Base plate")
# The long façades (south, north) run through the corners; the cross walls butt between them.
wall("W01", "South façade", "gf", "x", (-Ex, E.of(0)), (xW, xE), ("flat", H), "ext", [
    (600, 2200, P["big_sill"], P["big_head"]), (3000, 3900, FL, DH), (5000, 6600, WS, WH)])
wall("W02", "North façade", "gf", "x", (Wy, Wy + Ex), (xW, xE), ("flat", H), "ext", [
    (1000, 3400, P["kitchen_sill"], WH), (5200, 6100, FL, DH)])
wall("W03", "West façade", "gf", "y", (-Ex, E.of(0)), (E.of(0), Wy), ("flat", H), "ext", [
    (1200, 2800, WS, WH), (6000, 7600, WS, WH)])
wall("W04", "East façade", "gf", "y", (Wx, Wx + Ex), (E.of(0), Wy), ("flat", H), "ext", [
    (1200, 2800, WS, WH), (6400, 8000, WS, WH)])
wall("W05", "Wall kitchen", "gf", "x", iwall(4800), (E.of(0), Wx), ("flat", H), "int", [(3200, 4000, FL, DH)])
wall("W06", "Wall living room", "gf", "y", iwall(2600), (E.of(0), mm(4800) - I2), ("flat", H), "int",
     [(3600, 4400, FL, DH)])
wall("W07", "Wall study", "gf", "y", iwall(4600), (E.of(0), mm(4800) - I2), ("flat", H), "int",
     [(3600, 4400, FL, DH)])      # the same shape as W06: an identical part, so it may share its finger pattern

# ---------------- first floor (level "ff": floor z = z1, plate "First floor")
# The first-floor façades stand on the ground-floor façades and are glued against the edge of the floor plate,
# which is one wall thickness smaller on those sides: no finger ends show in the façade.
GL = dict(bottom=H, tabs=False)
wall("F01", "South gable", "ff", "x", (-Ex, E.of(0)), (xW, xE), ("roof", z1 + P["h_ridge"] + 1), "ext", [
    (1000, 2200, P["h1_sill"], P["h1_head"]), (5000, 6200, P["h1_sill"], P["h1_head"])], **GL)
wall("F02", "North gable", "ff", "x", (Wy, Wy + Ex), (xW, xE), ("roof", z1 + P["h_ridge"] + 1), "ext", [
    (2900, 4300, P["h1_sill"], P["h1_head"])], **GL)
wall("F03", "West eave wall", "ff", "y", (-Ex, E.of(0)), (E.of(0), Wy), ("flat", z1 + P["h_eave"]), "ext", **GL)
wall("F04", "East eave wall", "ff", "y", (Wx, Wx + Ex), (E.of(0), Wy), ("flat", z1 + P["h_eave"]), "ext", **GL)

def yflat(a0, a1):
    """Top of a wall parallel to the ridge: the ceiling, or the roof over its lowest face (no bevel)."""
    return ("flat", emin(z1 + h1, z_roof(a0), z_roof(a1)))

wall("F05", "Wall bedrooms north", "ff", "x", iwall(4800), (E.of(0), Wx), ("roof", z1 + h1), "int",
     [(3200, 4000, FL, P["h1_head"])])
a = iwall(2600)
wall("F06", "Wall landing west", "ff", "y", a, (E.of(0), mm(4800) - I2), yflat(*a), "int", [(3800, 4600, FL, P["h1_head"])])
a = iwall(4600)
wall("F07", "Wall landing east", "ff", "y", a, (E.of(0), mm(4800) - I2), yflat(*a), "int", [(3800, 4600, FL, P["h1_head"])])
a = iwall(3600)
wall("F08", "Wall bathroom", "ff", "y", a, (mm(4800) + I2, Wy), yflat(*a), "int", [(5200, 6000, FL, P["h1_head"])])

# stair hole in the first-floor plate (real mm): keep void_lip of plate to every slot
STAIR = (2800, 4400, 400, 3400)
# ================================================================== end of HOUSE DATA


LEVEL = {"gf": dict(z0=E.of(0), plate="Base plate", tp=t_base, group="Ground floor"),
         "ff": dict(z0=z1, plate="First floor", tp=t_floor, group="First floor")}

def conv(w, v):
    return v if isinstance(v, E) else mm(v)

def box(name, lo, hi, op="new", targets=None, body_name=None):
    lo = [E.of(c) for c in lo]; hi = [E.of(c) for c in hi]
    p = {"name": name, "corner": [c.expr for c in lo],
         "length": (hi[0] - lo[0]).expr, "width": (hi[1] - lo[1]).expr, "height": (hi[2] - lo[2]).expr,
         "operation": op}
    if targets: p["targets"] = targets
    if body_name: p["body_name"] = body_name
    return {"command": "solid.box", "params": p}

def xyz(w, r0, r1, za, zb, pad=None):
    a0, a1 = w["across"]
    if pad is not None:
        a0, a1 = a0 - pad, a1 + pad
    if w["axis"] == "x":
        return (r0, a0, za), (r1, a1, zb)
    return (a0, r0, za), (a1, r1, zb)

def n_tabs(length):
    """fingers per wall by its length in model mm"""
    return 4 if length >= 400 else 3 if length >= 250 else 2

def tab_positions(w, tab_w, clear=3.0, end_clear=(3.0, 3.0), inset=(0.0, 0.0), key=False, centres=None, want_valid=False):
    """Fingers as (start, end) expressions along the wall.
    Poka-yoke (references/construction.md): `centres` places equal fingers at given positions (the three-finger
    code); `inset` moves the first and the last finger towards the middle; `key` makes one end finger PK_KEY times
    as long (the narrow-and-wide code for walls too short for three). `want_valid` returns the intervals a centre
    may lie in. Normal fingers are tab_w long, aimed at evenly spread points and kept `clear` away from floor-level
    openings and wall ends. A pier between floor-level openings that is too narrow for one goes through the plate
    over its full width."""
    r0, r1 = w["run"]
    lo, hi = r0.val, r1.val
    solid = [(r0, r1)]
    for (a, b, sill, head) in w["openings"]:
        if sill is not None:
            continue
        a, b = conv(w, a), conv(w, b)
        if a.val > b.val: a, b = b, a
        new = []
        for (s, e) in solid:
            if b.val <= s.val or a.val >= e.val: new.append((s, e)); continue
            if a.val > s.val: new.append((s, a))
            if b.val < e.val: new.append((b, e))
        solid = new
    half = tab_w.val / 2 + clear
    valid = [(s.val + half, e.val - half) for (s, e) in solid if e.val - s.val >= 2 * half]
    piers = [(s, e) for (s, e) in solid if 4.0 <= e.val - s.val < 2 * half
             and abs(s.val - lo) > 1e-6 and abs(e.val - hi) > 1e-6]
    ext = [tab_w.val / 2 + c for c in end_clear]
    valid = [(max(a, lo + ext[0]), min(b, hi - ext[1])) for (a, b) in valid]
    valid = [(a, b) for (a, b) in valid if b >= a]
    if want_valid:
        return valid
    pos = []
    if centres is not None:
        pos = list(centres)
    elif valid:
        n = n_tabs(hi - lo)
        want = [lo + (i + 0.5) / n * (hi - lo) for i in range(n)]
        want[0] += inset[0]
        want[-1] -= inset[1]
        def snap(v):
            best = None
            for (s, e) in valid:
                c = min(max(v, s), e)
                if best is None or abs(c - v) < abs(best - v): best = c
            return best
        for v in want:
            c = snap(v)
            if all(abs(c - p) >= tab_w.val + 2 * clear for p in pos):
                pos.append(c)
        if len(pos) < 2:
            s, e = max(valid, key=lambda iv: iv[1] - iv[0])
            pos = [s, e] if e - s >= tab_w.val + 2 * clear else [(s + e) / 2]
    out = []
    vs = sorted(pos)
    grow = (PK_KEY - 1) * tab_w.val          # the key finger grows by this much, towards the middle of the wall
    both = lambda a, b: any(s <= min(a, b) and max(a, b) <= e for (s, e) in valid)
    room = tab_w.val + 2 * clear + grow
    key_at = None
    if key and len(vs) >= 2:
        if both(vs[-1], vs[-1] - grow) and vs[-1] - vs[-2] >= room: key_at = len(vs) - 1
        elif both(vs[0], vs[0] + grow) and vs[1] - vs[0] >= room: key_at = 0
    for i, v in enumerate(vs):
        c = E(f"({round(v * S)} mm / S)", round(v * S) / S)
        a, b = c - tab_w / 2, c + tab_w / 2
        if i == key_at:
            a, b = (a - tab_w * (PK_KEY - 1), b) if i else (a, b + tab_w * (PK_KEY - 1))
        out.append((a, b))
    if not out and not piers:
        piers = [(s, e) for (s, e) in solid if e.val - s.val >= 4.0]   # a wall made only of posts
    return sorted(out + piers, key=lambda t: t[0].val)

def area_under(top, x0, x1, n=4000):
    """Integral of top(x) over [x0, x1] (piecewise linear tops: fine sampling and trapezoids)."""
    h = (x1 - x0) / n
    s = 0.5 * (top(x0) + top(x1)) + sum(top(x0 + i * h) for i in range(1, n))
    return s * h


# --- poka-yoke: every wall fits in one place, one way round (references/construction.md, check_pokayoke.py)
sys.path[:0] = [HERE, os.path.join(HERE, "..", "scripts")]
from check_pokayoke import wrong_fits
PK_STEP = 4.0     # model mm between two finger spacings: far more than can be forced, and visible by eye
PK_FINE = 2.5     # fallback step for short walls; must stay above 2 * PK_SLACK
PK_KEY = 1.5      # the key finger of a wall that is not symmetric is this many times the normal length
PK_SLACK = 1.0    # a finger "fits" a slot that is this much too short at each end
FINGERS = []
CODES = {}        # wall thickness -> the gap lists of the position-coded walls so far

def code_distance(g, q):
    """How far apart two finger patterns are: the largest gap difference, for the better of the two ways round."""
    if len(g) != len(q):
        return 1e9
    return min(max(abs(a - b) for a, b in zip(g, q)), max(abs(a - b) for a, b in zip(g, q[::-1])))

def finger_codes(valid, lo, hi, tw, n, known):
    """Candidate positions for n equal fingers with unequal spacing, most distinctive first: n centres on a grid
    inside `valid`, a finger near each end, at least 10 mm of plate between two slots, gaps that read differently
    from both ends. The score is how far it is from symmetric and from every pattern in `known`."""
    m = {3: 26, 4: 14}.get(n, 10)
    L = hi - lo
    pts = [lo + (i + 0.5) / m * L for i in range(m)]
    pts = [p for p in pts if any(s <= p <= e for (s, e) in valid)]
    out = []
    for c in itertools.combinations(pts, n):
        g = [b - a for a, b in zip(c, c[1:])]
        if min(g) < tw + max(10.0, tw) or c[0] > lo + 0.35 * L or c[-1] < hi - 0.35 * L:
            continue
        asym = max(abs(a - b) for a, b in zip(g, g[::-1]))
        if asym < 2 * PK_STEP:
            continue
        score = min([asym] + [code_distance(g, q) for q in known])
        out.append((score, c))
    out.sort(key=lambda sc: -sc[0])
    return [c for _, c in out]

def finger_record(w, nm, L, t, tabs, topf, zb0):
    """One wall for build/fingers.json (scripts/check_pokayoke.py)."""
    r0, r1 = w["run"][0].val, w["run"][1].val
    n = 40
    prof = [round(topf(r0 + (i + 0.5) / n * (r1 - r0)) - zb0.val, 1) for i in range(n)]
    ops = []
    for (a, b, sill, head) in w["openings"]:
        a, b = sorted((conv(w, a).val, conv(w, b).val))
        ops.append((round(a - r0, 1), round(b - r0, 1), None if sill is None else round(E.of(sill).val, 1), round(E.of(head).val, 1)))
    mops = [(round(r1 - r0 - b, 1), round(r1 - r0 - a, 1), s, h) for (a, b, s, h) in ops]
    sym = prof == prof[::-1] and sorted(ops, key=str) == sorted(mops, key=str)
    shape = json.dumps([round(t, 1), round(r1 - r0, 1), prof, sorted(ops, key=str)], default=str)
    return dict(name=nm, plate=L["plate"], axis=w["axis"], line=round((w["across"][0].val + w["across"][1].val) / 2, 3),
                t=round(t, 3), run=[round(r0, 3), round(r1, 3)],
                fingers=[[round(a.val, 3), round(b.val, 3)] for a, b in tabs], symmetric=sym, shape=shape)


# ------------------------------------------------------------------ build steps
B = {k: [] for k in ["00_params", "01_plates", "02_walls", "03_cutters", "04_openings", "05_tabs", "06_slots",
                     "07_extras", "08_roofs", "09_cleanup_groups"]}
for (name, expr, unit, comment) in PARAMS:
    p = {"name": name, "expression": expr, "comment": comment}
    if unit is not None: p["unit"] = unit
    B["00_params"].append({"command": "parameters.add", "params": p})

expected, press_fit = {}, {}
SLOTS = {"Base plate": [], "First floor": []}
groups = {"Ground floor": [], "First floor": [], "Roof": []}

# base plate
bx0, bx1 = xW - P["margin"], xE + P["margin"]
by0, by1 = -Ex - P["margin"], Wy + Ex + P["margin"]
B["01_plates"].append(box("Base plate", (bx0, by0, -t_base), (bx1, by1, 0), body_name="Base plate"))
expected["Base plate"] = (bx1.val - bx0.val) * (by1.val - by0.val) * t_base.val
groups["Ground floor"].append("Base plate")

# first-floor plate: inside the first-floor façades (glued against its edge), with the stair hole
fl = ((E.of(0), E.of(0), H), (Wx, Wy, z1))
B["01_plates"].append(box("First floor", *fl, body_name="First floor"))
sx0, sx1, sy0, sy1 = STAIR
hole = ((mm(sx0), mm(sy0), H - 1), (mm(sx1), mm(sy1), z1 + 1))
B["01_plates"].append(box("Stair hole", *hole, op="cut", targets=["First floor"]))
expected["First floor"] = (Wx.val * Wy.val - (hole[1][0].val - hole[0][0].val) * (hole[1][1].val - hole[0][1].val)) * t_floor.val
groups["First floor"].append("First floor")

def on_floor(x, y):
    return 0 <= x <= Wx.val and 0 <= y <= Wy.val and not (hole[0][0].val <= x <= hole[1][0].val and hole[0][1].val <= y <= hole[1][1].val)

# cutters for the roof slopes: a large box from the hinge line, tilted into the roof plane. Positive angle about
# [0, 1, 0] tilts a body so it falls toward +X, negative toward -X. Compare volumes after every cut: a wrong sense
# "succeeds" while removing nothing.
CUT_L = 3 * (xE.val - xW.val) + 100
CUT = {
    "west": dict(body="Cutter roof west", hinge=(xW, z1 + P["h_eave"]), angle="-roof_ang"),
    "east": dict(body="Cutter roof east", hinge=(P["x_ridge"], z1 + P["h_ridge"]), angle="roof_ang"),
}
yS_all, yN_all = by0 - 50, by1 + 50
for k, cdef in CUT.items():
    hx, hz = cdef["hinge"]
    B["03_cutters"].append(box(cdef["body"], (hx, yS_all, hz), (hx + CUT_L, yN_all, hz + CUT_L), body_name=cdef["body"]))
    B["03_cutters"].append({"command": "solid.move", "params": {
        "name": cdef["body"] + " tilt", "bodies": [cdef["body"]], "axis": [0, 1, 0], "angle": cdef["angle"],
        "origin": [hx.expr, "0", hz.expr]}})

for w in WALLS:
    nm = f"{w['code']} {w['name']}"
    L = LEVEL[w["level"]]
    z0 = L["z0"]
    r0, r1 = w["run"]
    a0, a1 = w["across"]
    t = a1.val - a0.val
    tab_w = P["tab_w_ext"] if w["kind"] == "ext" else P["tab_w_int"]
    zb0 = w["bottom"] if w["bottom"] is not None else z0
    top = w["top"]
    h = top[1]
    B["02_walls"].append(box(nm, *xyz(w, r0, r1, zb0, h), body_name=nm))
    if top[0] == "flat":
        topf = lambda x, h=h: h.val
    else:   # roof: built to h, then cut by the roof planes where they are lower
        assert w["axis"] == "x", f"{nm}: a wall parallel to the ridge needs a flat top (yflat)"
        topf = lambda x, h=h: min(h.val, z_roof_val(x))
        xs = [r0.val + i * (r1.val - r0.val) / 200 for i in range(201)]
        need = {"west": any(z1.val + P["h_eave"].val + (x - xW.val) * P["roof_tan"].val < h.val - 1e-6 for x in xs),
                "east": any(z1.val + P["h_eave"].val + (xE.val - x) * P["roof_tan"].val < h.val - 1e-6 for x in xs)}
        for ck in ("west", "east"):
            if need[ck]:
                B["03_cutters"].append({"command": "solid.combine", "params": {"name": f"Roof slope {w['code']} {ck}",
                                        "target": nm, "tools": [CUT[ck]["body"]], "operation": "cut", "keep_tools": True}})
    vol = area_under(lambda x: topf(x) - zb0.val, r0.val, r1.val) * t
    for i, (oa, ob, sill, head) in enumerate(w["openings"], 1):
        ea, eb = conv(w, oa), conv(w, ob)
        if ea.val > eb.val: ea, eb = eb, ea
        zlo = zb0 - 1 if sill is None else z0 + sill
        zhi = z0 + head
        B["04_openings"].append(box(f"{w['code']} opening {i}", *xyz(w, ea, eb, zlo, zhi, pad=E.of(1)), op="cut", targets=[nm]))
        lowest_top = min(topf(ea.val + f * (eb.val - ea.val)) for f in (0, 0.5, 1))
        assert zhi.val < lowest_top - 1, (nm, i, "opening reaches the top", zhi.val, lowest_top)
        assert r0.val + 4 <= ea.val and eb.val <= r1.val - 4, (nm, i, "opening within 4 mm of a wall end: the panel falls apart")
        zb = zb0.val if sill is None else zlo.val
        vol -= (eb.val - ea.val) * (zhi.val - zb) * t
    # on the first floor a finger keeps 6 mm from a wall end that lies on the edge of the floor plate
    ec = [3.0, 3.0]
    if w["level"] == "ff":
        ac = (a0.val + a1.val) / 2
        for k, (rv, sgn) in enumerate(((r0.val, -1), (r1.val, 1))):
            pt = (rv + 2 * sgn, ac) if w["axis"] == "x" else (ac, rv + 2 * sgn)
            if not on_floor(*pt):
                ec[k] = 6.0
    # keep at least 2 mm of plate between the slots of different walls; drop a finger that would break that
    def keep_clear(tabs, say=False):
        kept = []
        for (f0, f1) in tabs:
            (sx0_, sy0_, _), (sx1_, sy1_, _) = xyz(w, f0, f1, 0, 0, pad=P["slot_clr"] / 2)
            rect = (sx0_.val, sx1_.val, sy0_.val, sy1_.val)
            clash = [o for o in SLOTS[L["plate"]] if rect[0] < o[1] + 2 and o[0] < rect[1] + 2 and rect[2] < o[3] + 2 and o[2] < rect[3] + 2]
            if clash:
                if say: print(f"note: {nm}: finger at {(f0.val + f1.val) / 2:.1f} dropped, its slot would run into another slot", file=sys.stderr)
                continue
            kept.append((f0, f1))
        return kept
    # poka-yoke: take the first finger pattern with which this wall fits nowhere else and no earlier wall fits here.
    kept, pk = [], None
    if w["tabs"]:
        sym = finger_record(w, nm, L, t, [], topf, zb0)["symmetric"]
        before = len(wrong_fits(FINGERS, PK_SLACK))
        n0 = len(keep_clear(tab_positions(w, tab_w, 3.0, ec)))
        grid = lambda d, n: [(i * d, j * d) for k in range(n) for i in range(k + 1) for j in [k - i] if not sym or i == j]
        steps = grid(PK_STEP, 9) + grid(PK_FINE, 13)      # the fine grid only when the coarse one has no answer
        best = None
        if not sym:      # first choice: three (or more) equal fingers, coded by position
            n = max(3, n_tabs(r1.val - r0.val))
            known = CODES.setdefault(round(t, 1), [])
            valid = tab_positions(w, tab_w, 3.0, ec, want_valid=True)
            for centres in finger_codes(valid, r0.val, r1.val, tab_w.val, n, known)[:80]:
                cand = keep_clear(tab_positions(w, tab_w, 3.0, ec, centres=centres))
                if len(cand) < n:
                    continue
                if len(wrong_fits(FINGERS + [finger_record(w, nm, L, t, cand, topf, zb0)], PK_SLACK)) - before <= 0:
                    best = (0, None, cand)
                    known.append([b - a for a, b in zip(centres, centres[1:])])
                    break
        # otherwise: a symmetric pattern for a symmetric wall, one narrow and one wide finger for a short wall
        for inset in (steps if best is None else []):
            cand = keep_clear(tab_positions(w, tab_w, 3.0, ec, inset=inset, key=not sym))
            if len(cand) < n0:
                continue
            bad = len(wrong_fits(FINGERS + [finger_record(w, nm, L, t, cand, topf, zb0)], PK_SLACK)) - before
            if best is None or bad < best[0]:
                best = (bad, inset, cand)
            if bad <= 0:
                break
        if best:
            pk, _, kept = best
            if best[1] is not None:
                keep_clear(tab_positions(w, tab_w, 3.0, ec, inset=best[1], key=not sym), say=True)
            if pk > 0 and len(kept) > 1:
                print(f"note: {nm}: no unique finger pattern found, check_pokayoke.py will name the clash", file=sys.stderr)
    for (f0, f1) in kept:
        (sx0_, sy0_, _), (sx1_, sy1_, _) = xyz(w, f0, f1, 0, 0, pad=P["slot_clr"] / 2)
        SLOTS[L["plate"]].append((sx0_.val, sx1_.val, sy0_.val, sy1_.val))
    tabs = kept
    if w["tabs"] and len(tabs) < 2:
        print(f"note: {nm} gets {len(tabs)} finger(s)", file=sys.stderr)
    tp = L["tp"]
    for j, (f0, f1) in enumerate(tabs, 1):
        B["05_tabs"].append(box(f"{w['code']} finger {j}", *xyz(w, f0, f1, z0 - tp, z0), op="join", targets=[nm]))
        sc = P["slot_clamp"] / 2
        B["06_slots"].append(box(f"{w['code']} slot {j}", *xyz(w, f0 + sc, f1 - sc, z0 - tp - 1, z0 + 1,
                                                               pad=P["slot_clr"] / 2), op="cut", targets=[L["plate"]]))
        fw = f1.val - f0.val
        vol += fw * t * tp.val
        expected[L["plate"]] -= (fw - P["slot_clamp"].val) * (t + P["slot_clr"].val) * tp.val
        press_fit[nm] = press_fit.get(nm, 0) + P["slot_clamp"].val * t * tp.val
    w["tab_list"] = tabs
    if w["tabs"]:
        FINGERS.append(finger_record(w, nm, L, t, tabs, topf, zb0))
    expected[nm] = vol
    groups[L["group"]].append(nm)

# roof (removable): two plates meeting at the ridge with square edges (a small V opens above the ridge)
xr, Zr = P["x_ridge"], z1 + P["h_ridge"]
my0, my1 = -Ex - P["verge_ov"], Wy + Ex + P["verge_ov"]
c = math.cos(math.radians(P["roof_ang"].val))
Lw = E("((x_ridge - x_west + eave_ov) / cos(roof_ang))", (xr.val - xW.val + P["eave_ov"].val) / c)
Le = E("((x_east - x_ridge + eave_ov) / cos(roof_ang))", (xE.val - xr.val + P["eave_ov"].val) / c)
B["08_roofs"].append(box("Roof west", (xr - Lw, my0, Zr), (xr, my1, Zr + t_roof), body_name="Roof west"))
B["08_roofs"].append({"command": "solid.move", "params": {"name": "Roof west tilt", "bodies": ["Roof west"],
                      "axis": [0, 1, 0], "angle": "-roof_ang", "origin": ["x_ridge", "0", Zr.expr]}})
B["08_roofs"].append(box("Roof east", (xr, my0, Zr), (xr + Le, my1, Zr + t_roof), body_name="Roof east"))
B["08_roofs"].append({"command": "solid.move", "params": {"name": "Roof east tilt", "bodies": ["Roof east"],
                      "axis": [0, 1, 0], "angle": "roof_ang", "origin": ["x_ridge", "0", Zr.expr]}})
expected["Roof west"] = Lw.val * (my1.val - my0.val) * t_roof.val
expected["Roof east"] = Le.val * (my1.val - my0.val) * t_roof.val
groups["Roof"] += ["Roof west", "Roof east"]

# cleanup, colour and groups
B["09_cleanup_groups"].append({"command": "solid.remove", "params": {"name": "Remove cutters",
                               "bodies": [c["body"] for c in CUT.values()]}})
B["09_cleanup_groups"].append({"command": "appearance.assign", "params": {
    "appearance": "Wood - Cream Birch Uniform Preview", "bodies": sorted(expected)}})   # display only
groups["_parents"] = {"Roof": "First floor"}     # nested: hiding the first floor hides its roof too


# ------------------------------------------------------------------ write
os.makedirs(OUT, exist_ok=True)
for k, v in B.items():
    with open(os.path.join(OUT, f"{k}.json"), "w") as f:
        json.dump({"commands": v}, f, indent=1)
grain = {"roles": {}, "grain_world": {}, "pairs": None}     # pairs None: nest_sheets.py finds the split pairs
for w in WALLS:
    grain["roles"][f"{w['code']} {w['name']}"] = "facade" if w["kind"] == "ext" else "interior"
for n in expected:
    if n.startswith("Roof "): grain["roles"][n] = "roof"
    elif n in ("Base plate", "First floor"): grain["roles"][n] = "plate"
dump = lambda name, obj: json.dump(obj, open(os.path.join(OUT, name), "w"), indent=1)
dump("grain.json", grain)
dump("groups.json", groups)
dump("expected.json", {k: round(v, 2) for k, v in expected.items()})
dump("fingers.json", {"walls": FINGERS})
dump("press_fit.json", {k: round(v, 3) for k, v in press_fit.items()})
dump("scene.json", {"center": [round((bx0.val + bx1.val) / 2, 1), round((by0.val + by1.val) / 2, 1)],
                    "size": [round(bx1.val - bx0.val, 1), round(by1.val - by0.val, 1)],
                    "height": round(Zr.val + t_roof.val, 1),
                    "plates": ["Base plate", "First floor"],
                    "states": [[], ["Roof"], ["Roof", "First floor"]]})
calls = [{"tool": "batch", "args": {"path": os.path.join(OUT, f"{k}.json"), "verbose": False}} for k in B if B[k]]
calls.append({"tool": "measure", "args": {"summary": True}})
dump("run_all.json", calls)

for k, v in B.items():
    print(f"{k}: {len(v)} steps")
print(f"bodies {len(expected)}; base plate {bx1.val - bx0.val:.1f} x {by1.val - by0.val:.1f} mm; "
      f"roof pitch {P['roof_ang'].val:.1f} deg")
for w in WALLS:
    print(f"  {w['code']} {w['name']:<24} {w['run'][1].val - w['run'][0].val:6.1f} mm  fingers "
          + (", ".join(f"{(a.val + b.val) / 2:.1f}/{b.val - a.val:.1f}" for a, b in w["tab_list"]) or "none (glued)"))
print("wrote", OUT)
