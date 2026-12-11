#!/usr/bin/env python3
"""Make a finger-joint fit test (DXF) for one sheet thickness, to cut before the whole model.

  python3 test_strip.py --t 4 [--plate 9] [--finger 6] [--code MS0523] [--out cutfiles]

The fit of a finger in its slot depends on the material, the batch and the laser, so test it: order this small
part with (or before) the model, push the test finger into every slot, and pick the values that feel right.
Drawn geometry, no kerf compensation, like the model.

What it draws, all on layer "cut" (blue):
  - a test plate (--plate thick, default the same as --t) with two rows of 7 slots:
      row 1 (top, one marker hole at its left end): the slot WIDTH varies. Slot width = t + clr for clr =
        -0.05, 0, 0.05, 0.10, 0.15, 0.20, 0.25 mm; slot length = finger - 0.15 mm.
      row 2 (bottom, two marker holes): the slot LENGTH varies. Slot length = finger - c for c =
        0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30 mm; slot width = t + 0.10 mm.
    Under each slot, 1 to 7 small holes number it from the left.
  - two test fingers: a small wall piece (--t thick) with one finger, drawn exactly --finger long.
How to read it: a good slot takes the finger with a light tap or firm thumb pressure and holds it upside down.
  row 1 -> slot_clr   = the clr of the best width slot        (in the model: mat_tol - kerf)
  row 2 -> slot_clamp = the c of the best length slot         (in the model: 2 * kerf + press)
Set those two values as parameters in the model (references/construction.md). Too wide is solved with glue; too
narrow means sanding: when in doubt, take the wider one.
"""
import argparse, math, os

CLR = [-0.05, 0.0, 0.05, 0.10, 0.15, 0.20, 0.25]
CLAMP = [0.0, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30]


def rect(x0, y0, x1, y1):
    return [(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)]


def circle(cx, cy, r):
    return [(cx - r, cy, 1.0), (cx + r, cy, 1.0)]          # two half circles (bulge 1)


def finger_piece(x0, y0, t_plate, finger, w=None, h=20.0):
    """outline of a wall stub with one finger at the bottom, the finger hanging t_plate below y0 + t_plate"""
    w = w or finger + 24
    fx0 = x0 + (w - finger) / 2
    yb = y0 + t_plate                                     # underside of the wall = top of the plate
    return [(x0, yb, 0), (fx0, yb, 0), (fx0, y0, 0), (fx0 + finger, y0, 0), (fx0 + finger, yb, 0),
            (x0 + w, yb, 0), (x0 + w, yb + h, 0), (x0, yb + h, 0)]


def write_dxf(path, loops, W, H):
    o = ["0", "SECTION", "2", "HEADER", "9", "$ACADVER", "1", "AC1009", "9", "$INSUNITS", "70", "4",
         "9", "$EXTMIN", "10", "0.0", "20", "0.0", "9", "$EXTMAX", "10", f"{W:.3f}", "20", f"{H:.3f}", "0", "ENDSEC",
         "0", "SECTION", "2", "TABLES", "0", "TABLE", "2", "LAYER", "70", "1",
         "0", "LAYER", "2", "cut", "70", "0", "62", "5", "6", "CONTINUOUS",
         "0", "ENDTAB", "0", "ENDSEC", "0", "SECTION", "2", "ENTITIES"]
    for loop in loops:
        o += ["0", "POLYLINE", "8", "cut", "66", "1", "70", "1", "10", "0.0", "20", "0.0", "30", "0.0"]
        for x, y, b in loop:
            o += ["0", "VERTEX", "8", "cut", "10", f"{x:.4f}", "20", f"{y:.4f}", "30", "0.0"]
            if b: o += ["42", f"{b:.8f}"]
        o += ["0", "SEQEND", "8", "cut"]
    o += ["0", "ENDSEC", "0", "EOF"]
    open(path, "w").write("\n".join(o) + "\n")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--t", type=float, required=True, help="thickness of the sheet the fingers are cut from (mm)")
    ap.add_argument("--plate", type=float, help="thickness of the plate the slots are cut in (default: --t)")
    ap.add_argument("--finger", type=float, help="finger length along the wall (default: t + 2 mm)")
    ap.add_argument("--code", default="", help="Snijlab material code for the file name, e.g. MS0523")
    ap.add_argument("--out", default="cutfiles", help="output folder (default: cutfiles)")
    a = ap.parse_args()
    t, tp = a.t, a.plate or a.t
    F = a.finger or t + 2
    pitch = max(F, t) + 12
    W = 7 * pitch + 16
    H = 2 * (t + 0.3 + 12) + 22
    loops = []
    rows = [(H - 10 - (t + 0.3) / 2, "width"), (H / 2 - 8, "length")]
    for r, (yc, kind) in enumerate(rows):
        for m in range(r + 1):                                   # row marker holes at the left end
            loops.append(circle(4.5, yc if r == 0 else yc - 2.5 + 5 * m, 1.0))
        for i in range(7):
            xc = 12 + pitch * (i + 0.5)
            if kind == "width":
                sw, sl = t + CLR[i], F - 0.15
            else:
                sw, sl = t + 0.10, F - CLAMP[i]
            loops.append(rect(xc - sl / 2, yc - sw / 2, xc + sl / 2, yc + sw / 2))
            for k in range(i + 1):                               # 1..7 label holes under the slot
                loops.append(circle(xc - (i * 2.2) / 2 + k * 2.2, yc - sw / 2 - 3.5, 0.6))
    loops.append(rect(0, 0, W, H))                               # the plate outline last (inner cuts first)
    # two test fingers beside the plate
    fw = F + 24
    for k in range(2):
        loops.append(finger_piece(W + 6 + k * (fw + 6), 0, tp, F, w=fw))
    total_w = W + 6 + 2 * (fw + 6)
    os.makedirs(a.out, exist_ok=True)
    name = (f"{a.code}_" if a.code else "") + f"{t:g}mm_fit-test" + (f"_plate{tp:g}mm" if tp != t else "") + ".dxf"
    path = os.path.join(a.out, name)
    write_dxf(path, loops, total_w, H)
    print(f"wrote {path} ({total_w:.0f} x {H:.0f} mm)")
    print("row 1 (one marker hole), slot width = t + clr:   " + ", ".join(f"{i + 1}: {c:+.2f}" for i, c in enumerate(CLR)))
    print("row 2 (two marker holes), slot length = F - c:   " + ", ".join(f"{i + 1}: {c:.2f}" for i, c in enumerate(CLAMP)))
    if tp != t:
        print(f"note: the slots are in a {tp:g} mm plate and the fingers in {t:g} mm sheet: order the plate part in "
              f"{tp:g} mm and the fingers in {t:g} mm (split the file, or draw two files)")


if __name__ == "__main__":
    main()
