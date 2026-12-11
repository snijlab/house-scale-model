# Cutting files and ordering at Snijlab

## 1. Export the flat parts (`export_flat.py`)

```
python3 tools/export_flat.py --design "<name>.sc"     # headless, from the saved design (preferred)
python3 tools/export_flat.py                          # against the running app, with the design open
```

For each body in `build/expected.json` it finds the largest planar face, puts a sketch on it (which projects the
outline, windows, slots and holes), and writes `build/flat/<part>.dxf`. `build/flat/faces.json` records per part the
face normal, the sketch frame and the grain direction the part wants (vertical for a wall, up-slope for a roof,
none for a plate). Nothing is redrawn by hand, so fingers and slots are exactly the modelled sizes.

With `--design` it leaves nothing behind. Against the running app it leaves one temporary sketch per body in the
open design: rebuild afterwards, or close without saving.

## 2. Plan the grain (wood only)

Plywood shows its face grain, and a model reads as one house when the grain runs the same way over a surface. It is
a strong preference, not a hard rule: the parts still have to fit without wasting a lot of material. Skip this for
MDF and acrylic (`--grain none`).

- **Find the sheet's grain first.** Birch plywood at Snijlab: along the long side of the sheet, except the
  400 × 300 mm sheet (along the short side). For other suppliers, ask; don't assume.
- **Default directions:** façades and exterior walls vertical; roofs from ridge to eave; interior walls vertical
  but low priority; base and floor plates free (they are the nester's slack).
- **Consistency beats the ideal direction.** All façades one way, all roofs one way. A mix looks worse than all of
  them horizontal.
- **Splits continue the grain.** A façade split into a ground-floor and an upper-floor panel is cut as one block:
  the upper panel directly above the lower one, in its assembled position, with only the part gap between them.
  The same for roof planes that meet in one plane.
- **When the rule costs too much, relax it in this order:** interior walls free; small parts free; roofs across
  (all of them); façades across (all at once, never one panel). Keep split pairs together even then.
- **Tell the user what you chose, with numbers:** sheets and fill with and without the rule, and which parts run
  against the default. `grain.txt` has them.

The generator writes the roles in `build/grain.json` (`facade`, `roof`, `interior`, `small`, `plate`, plus `pairs`).
Without it the nester guesses the roles from the geometry.

## 3. Nest the sheets (`nest_sheets.py`)

```
python3 tools/nest_sheets.py --sheet 1200x600 --gap 4 --margin 5 \
    --material "birch plywood" --codes 4=MS0523,9=MS0295
```

- `--codes` maps thickness to the Snijlab material code (`materials-and-stock.md`); the code goes at the start of
  each file name. Look the codes up for every project; never guess one. Leave `--codes` out for other suppliers.
- `--grain long` (default) is Snijlab's birch plywood; `none` for materials without grain.
- `--layers cut` (default) puts everything on one layer "cut" in blue (RGB 0,0,255), which is Snijlab's drawing
  rule for cutting lines. Holes and slots are written before outlines, so inner cuts come first.
  `--layers inner-outer` splits them over INNER (red) and OUTER (blue) for cutters that want that; at Snijlab red
  means *engrave*, so don't send that version there.
- Per part it checks that outline area minus holes, times the thickness, equals the body volume: proof that the
  part is a flat panel and the face is its full profile.
- It packs the parts with MaxRects (several placement rules and sort orders, a few hundred shuffles), keeps the
  fewest sheets and then the emptiest last sheet. A one-part spill-over sheet is common: first try a smaller edge
  margin (5 mm). Keep the gap between parts at least 3–4 mm.

Output in `cutfiles/`:
- `<code>_<t>mm_sheet<n>_grain_horizontal.dxf`: R12 DXF, mm, scale 1:1, closed polylines with true arcs, the grain
  along X;
- the same name as `.png`: an overview with part codes and grain arrows (green along the grain, orange across), for
  checking, sorting and assembly;
- `parts.csv` (part, thickness, size, sheet, role, grain, pair) and `grain.txt` (the grain plan).

## 4. Verify before ordering

- The area × thickness check passed for every part (the script stops otherwise).
- Re-import each sheet DXF headless: `sketch.create {plane:"XY"}`, `sketch.insert_dxf {path}`, `sketch.finish`.
  Its `profiles` must equal the number of polylines in the file (`grep -c '^POLYLINE' file.dxf`).
- Look at every PNG: nothing overlaps, nothing is missing, the part count matches the body count, split pairs sit
  in their assembled position, the grain arrows are as planned.
- No kerf compensation anywhere. Snijlab cuts on the centre of the line and does not compensate for kerf, so the
  fit is in the drawing: the finger fit parameters already allow for the cut width (`construction.md`). With
  another cutter that compensates kerf itself, set `kerf` to 0 in the model and rebuild.

## 5. The fit test strip

Make one per thickness pair that has fingers: `python3 tools/test_strip.py --t 4 --plate 9 --code MS0523`
(fingers from 4 mm, slots in 9 mm) and `--t 9` for 9 mm walls on a 9 mm plate. Two choices for the user:

- **Test first** (safest, for a new material or a large model): order only the strips, set `slot_clr` and
  `slot_clamp` from the best slots, rebuild, then order the model.
- **Test with the model** (faster, when the values are known for this material): order the strips with the sheets.
  If the fit is off, glue (too loose) or sand (too tight).

## 6. Ordering at Snijlab, step by step

Checked on snijlab.nl on 2026-12-10. The site is the authority; re-check anything that matters.

1. **Go to snijlab.nl** and start an order.
2. **Upload the sheet files.** Snijlab takes DWG, DXF, STEP, SVG, AI and PDF, at scale 1:1 in mm. Cutting lines in
   blue (0,0,255) on a layer "cut"; red on a layer "line engraving" is engraved, magenta is area engraving. The
   `--layers cut` files already follow this.
3. **Check the material and thickness of every file.** The portal reads the Snijlab material code (`MS` and four
   digits) from the file name and picks the material by itself. Check it anyway, and pick it by hand where it did
   not (a file without a code, or a typo).
4. **Grain.** The file names end in `_grain_horizontal` (with an underscore), which the portal reads to set its
   grain option ("Keep grain direction horizontal"). Check that it is on for every plywood file, and tick it where
   it is not. The sheets are drawn with the grain along X, matching that option.
5. **Add the test strips** if the user chose to test with the model.
6. **Choose the delivery speed.** Snijlab prices by delivery time: Express (order before 12:00, next business
   day), Fast (2 business days), Standard (4) and Economical (13). Shipping starts at €6.50. There is no
   minimum order; a small wood design often starts around €20 including material. The price is shown instantly;
   tell the user to compare the tiers.
7. **The user places and pays the order.** Never do it yourself. Give them the list of files with material,
   thickness and sheet count, and the delivery choice to make.
8. **Engraved part codes** cost cutting time. If the user wants them, put small text on a "line engraving" layer on
   the hidden face of each part, and agree it with them first.

## 7. After delivery

Send the user the PNG overviews to sort the parts, and suggest this order: base plate, ground-floor walls (fingers
in, then glue the corners), floor plate, upper walls, roofs. Ask how the fit felt per thickness and write it in
`docs/decisions.md`: that is the next project's starting value.
