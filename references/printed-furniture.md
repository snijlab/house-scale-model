# Optional: 3D-printed furniture and stairs

A laser-cut house is empty. Printed furniture at the same scale makes it useful for planning a room, and a printed
stair or railing fills the one part that flat panels do badly. Offer it after the house is final.

## Where the shapes come from

- **Simple pieces** (tables, beds, cupboards, sofas as blocks): model them parametrically in SolidCraft from the
  real sizes, in their own design file, not in the house design. One script per piece, like the house generator.
- **Shop furniture:** some shops publish a 3D model of a product (a viewer on the product page, or a download).
  Such a model is a render mesh: thin skins, open seams, hollow voids. It is not printable as it is: it must be made
  solid (voxelise and fill, or rebuild it from its main sizes). Rebuilding from the stated sizes is often quicker
  and prints better.
- **The user's own furniture:** ask for width, depth, height and a photo; a block with the right footprint is
  already useful for planning.

## Rules that work at 1:25 (FDM, 0.4 mm nozzle)

- **Layer height 0.20 mm** with the printer maker's own profiles. 0.10 mm takes far longer and adds nothing visible
  at this scale.
- **Keep detail coarse.** Features under about 1 mm (handles, pipe stubs) print as ragged blobs. Prefer a flat
  bottom over small features hanging off a face.
- **Legs and posts at least 2 mm across.** Thinner legs print, but come out jagged at the feet (the last layers are
  tiny spots with no time to cool).
- **No supports where possible.** Choose the print orientation per piece; split a piece that has no good
  orientation (for example a chair's side frames as flat plates, glued into slots under the cushions).
- **Read the slicer's warnings** with the real printer profile. A suggestion to enable supports is a stop sign: fix
  the piece or enable supports deliberately.
- **Show a print plan before printing:** the plate picture, profile, time, filament and warnings. Starting the
  print is the user's action.

## Printed parts inside the house design

A stair or railing that must fit exactly can live in the house design, but in its own batch with its own
expected-volume file, so `export_flat.py`, `nest_sheets.py` and `color_edges.py` skip it. Decide which level each
printed part belongs to, leave about 0.5 mm clearance, and check that every level still lifts off.
