# Construction: separation plan, panels, joints

## Separation plan (agree before modelling)

Write it down and get the user's yes (Gate B). These choices worked on earlier houses:

- **Base plate:** one plate a little larger than the house (a 20–40 mm margin). Ground-floor walls stand on it
  with fingers.
- **Ground-floor walls** of the main volume are cut off flat at ceiling height. The next floor plate lies loose on
  top, so a level lifts off to look inside.
- **Floor plates** cover the volume below, with holes for the stair and any double-height voids. Keep about 3 mm of
  plate (`void_lip`) between a hole and a wall slot, or the slot becomes an open notch.
- **Upper-floor façades glued against the edge of the floor plate,** with no fingers: the plate is one wall
  thickness smaller on those sides. No finger ends then show in the façade. Interior walls keep their fingers.
- **Roofs:** each roof plane is a separate plate resting on the gables and walls below, and lifts off. Planes
  meeting at the ridge have square edges and leave a small V. Lower wings get their own removable roof. Planes that
  are one plane in reality are modelled as one plane: same angle, no step, derived from the same parameters.
- **One façade panel can run across several volumes** (house plus garage) when the real façade is continuous:
  stiffer, and no seam.
- **Corners:** the long façades run through and the cross walls butt against them. Walls are glued to walls; there
  are no fingers between walls.
- **Small add-ons** (a door frame between two walls, a fireplace breast, a carport roof) are glued, no fingers.

Discuss with the user what must be visible inside (interior walls, door openings), what may be left out (stairs,
chimneys, railings) and whether part codes should be engraved (it costs cutting time).

## Panels: laser rules

- Every part is a flat panel. Every edge is a 90° cut; never model a bevel through the thickness.
- A sloped outline in the panel's own plane is fine, for example a gable following the roof.
- **Walls parallel to the ridge** under a sloped roof would need a bevel on top. Give them a flat top at the height
  of their lower face; the 1–2 mm gap on the high side does not show.
- **Tilted plates** (roofs) get their notches and edges cut while still flat, then they are rotated. A vertical cut
  on a tilted plate leaves bevels.
- **An opening that runs up to a wall end, or leaves only slivers, cuts the panel apart.** Give it a sill, keep a
  post of at least about 6 mm, or let the posts go through the base plate as fingers. Check the body count after
  every change: a split panel shows up as an extra body named `... (1)`.
- **Keep the piers.** Real brickwork between openings, or where an interior wall meets the façade, stays in the
  model. A window and door merged into one L-shaped opening looks wrong; read the pier width from the plan.

## Finger joints and fit

Walls join their plate (base plate or floor plate) with fingers. The DXF is drawn geometry: the laser removes about
half its cut width on each side of every line, and nothing compensates for that. So:

- **Finger:** drawn at its true size. Length along the wall `tab_w` (for example the wall thickness + 2 mm), the wall's
  thickness across, the plate's thickness deep, ending flush underneath.
- **Slot width** = plate thickness + `slot_clr`. The plate's thickness varies a little per sheet; a slot a bit
  wider takes the thick ones.
- **Slot length** = finger length − `slot_clamp`. The laser-cut ends are accurate, so the joint clamps on these.
- **Too wide is solved with glue; too narrow means sanding.** When in doubt, go wider.

Make them parameters. One way to derive them, from a cut width and a material tolerance:

```
param kerf     0.075 mm     effective, not the measured cut width
param mat_tol  0.175 mm     thickness tolerance of the sheet
param press    0 mm         extra clamp, 0 to 0.1 mm
param slot_clr   = mat_tol - kerf        drawn slot wider than the plate thickness   (here 0.10 mm)
param slot_clamp = 2 * kerf + press      drawn slot shorter than the finger          (here 0.15 mm)
```

**These are inputs to test, not constants.** The values above gave, in birch plywood cut at Snijlab: a light tap for
9 mm (the fit to aim for), and slightly too easy for 4 mm (try `press` 0.05 mm for the 4 mm walls only). Another
material, another batch or another laser gives another fit, so:

**Cut a test strip first** (or with the model): `python3 scripts/test_strip.py --t 4 --plate 9 --code MS0523`
draws a plate with two rows of seven slots (one row varying the width, one the length) and two test fingers. Push
a finger into each slot, pick the slot that takes a light tap and holds upside down, and set `slot_clr` and
`slot_clamp` to its values. It is a small part on the same order; see the script's header for how to read it.

More rules:

- **Number of fingers:** 2 on walls under 250 mm, 3 from 250 mm, 4 from 400 mm (model mm). Move them off door
  openings.
- **Posts between floor-level openings** get a finger over the full post width if it is at least 4 mm.
- **A slot within 2 mm of another wall's slot is dropped.** The generator keeps a registry of all slots per plate.
- In the model each finger overlaps its plate by `slot_clamp / 2` at each end. That is the only overlap
  `check_interference.py` should find; the generator lists every intended overlap in `build/press_fit.json`.

## Poka-yoke: one place, one way round

Poka-yoke is mistake-proofing: shape the parts so a wrong assembly does not go together. With equal, evenly spread
fingers everything fits, and that is the problem: on an earlier house, 20 of 33 walls also dropped into slots that
were not theirs, and 17 went into their own slots turned end for end. Sorting 50 parts became a puzzle.

The principle: **code with position, not with length.** A finger in the wrong position meets solid plate, which
blocks both ways. A finger of the wrong length blocks one way only: too short still drops into a longer slot.

The rules, in the order the example generator applies them:

1. **A symmetric wall gets a symmetric pattern.** If the panel is the same turned end for end, put the fingers at
   equal distances from both ends: then there is no wrong way round.
2. **Any other wall gets three equal fingers with unequal spacing** (four from 400 mm). `finger_codes` takes the
   candidate furthest from symmetric and from every pattern already used (a pattern and its mirror count as the
   same). Two slots keep at least 10 mm of plate between them.
3. **A wall too short for three gets one narrow and one wide finger** (`PK_KEY` = 1.5 times the normal length),
   with the spacing varied in steps of `PK_STEP` = 4 mm. Two equal fingers always fit turned end for end.
4. **Identical parts may share a pattern.** Swapping two identical walls is not a mistake.
5. **Thickness is a key too.** A 9 mm finger does not enter a 4 mm slot.

What it does not solve: a wall with one finger (located by its neighbours), and short walls without room for their
own pattern. Engrave the part code on those, or mark them in the parts overview.

`check_pokayoke.py` (on `build/fingers.json`) tries every wall in every line of slots, both ways round, and lists
each wrong fit. Run it with the other build checks.

## Detail level

- **Windows:** one rectangular hole per window. No frames or bars unless asked.
- **Distinctive features** are worth modelling: a pattern of round holes, a sloped glass pane, a balcony.
- **Left out unless asked:** stairs, railings, chimneys, furniture. List them in `docs/open-questions.md`. Stairs
  and furniture can be 3D-printed later (`printed-furniture.md`).
