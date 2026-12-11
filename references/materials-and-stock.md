# Material, thickness and sheet size

Ask which material the user wants if they did not say. Then look up what is actually stocked: ranges change, so
never assume. The tables below were checked on 2026-12-10; treat them as a starting point and check again.

## Choosing a material

| Material | Good for | Notes |
|---|---|---|
| Birch plywood | The default: stiff, clean edges, a warm wood look | Has a face grain: plan its direction (`cutting-files.md`). Laser edges come out dark brown. |
| MDF | A cheaper, even look, painting | No grain, so nesting is free. Dark edges; dust when sanded. |
| Acrylic (PMMA) | Glass, water, a show model with transparent parts | Polished edges, no grain. Glue with acrylic cement, not wood glue. Fit values differ from wood: run the test strip. |
| Cardboard / board | Quick study models | Not checked at Snijlab: look it up. Fingers in thin board are weak; glue instead. |

Mixing is fine: for example plywood walls with acrylic glazing panels. Every material and thickness is a separate
cutting file.

## Snijlab (checked 2026-12-10)

Snijlab (snijlab.nl) is an online laser-cutting service in the Netherlands: upload a drawing, get an instant price,
choose a delivery speed. Facts from its website, its shop and its material data:

- **Sheet size:** most materials up to 1200 × 600 mm; some up to 2400 × 1200 mm. Assume 1200 × 600 unless the
  material page says more.
- **Birch plywood** thicknesses and Snijlab material codes:

  | Thickness | Code | Note |
  |---|---|---|
  | 0.5 mm | MS0521 | |
  | 1 mm | MS0294 | |
  | 2 mm | MS0289 | |
  | 3 mm | MS0043 | FSC mix credit |
  | 4 mm | MS0523 | |
  | 6 mm | MS0058 | FSC mix credit |
  | 9 mm | MS0295 | |

- **MDF (brown)** thicknesses and codes: 1 mm MS0149, 2 mm MS0041, 3 mm MS0040, 4 mm MS0059, 6 mm MS0060,
  9 mm MS0061 (3–9 mm FSC mix 70%).
- **Grain of birch plywood:** the main grain runs along the long side of the sheet (along 1200 on a 1200 × 600
  sheet). The 400 × 300 mm sheet is the exception, with its grain along the short side (300). *The 400 × 300
  exception comes from Snijlab's own working knowledge; it is not on the public site.*
- **Acrylic and other materials:** look them up on snijlab.nl (materials overview). Their codes were not checked
  for this skill.
- **What the code is for:** Snijlab's portal reads the code from the file name on upload and assigns the
  material by itself (`MS0295_9mm_sheet1_grain_horizontal.dxf` sets birch plywood 9 mm, and the grain option).
  Still check the material and thickness of every file in the portal before ordering.

Where to check: the material's page on snijlab.nl (thicknesses, sheet size, grain), or ask Snijlab. Never guess a
code: a wrong code orders the wrong material. Without codes the scripts still work (`--codes` is optional).

## Thickness per part, by scale

Real walls are thick: an exterior cavity wall is about 30 cm, an interior wall about 10 cm. Divide by the scale and
round to what is stocked. Thicker than true is fine for the exterior; thinner makes the model flimsy.

| Part | 1:25 | 1:50 | 1:100 |
|---|---|---|---|
| Base plate, floor plates | 9 mm | 6 mm | 4 mm |
| Exterior walls | 9 mm (true: 12) | 4–6 mm | 3 mm |
| Interior walls | 4 mm | 3 mm | 2 mm (or leave them out) |
| Roof plates | 4 mm | 3 mm | 2 mm |

These are starting points, not tested at every scale. Fingers need depth to hold: below about 3 mm plate
thickness, glue instead of finger joints. Make every thickness a parameter (`t_base`, `t_floor`, `t_ext`, `t_int`,
`t_roof`) so the user can compare stock later.

## Size on the table

At 1:25 a 10 × 8 m house is 40 × 32 cm, and a 30 m apartment block 1.2 m. Check the user's expectation against the
scale: people mix up 1:25 and 1:50. At 1:25 furniture is a handy size to place and print; 1:50 is a desk model;
1:100 shows a whole building or a street.

## Sheet size limits the design

- The largest part (usually the base plate) must fit inside the sheet minus the edge margin. On a 1200 × 600 sheet
  with a 5 mm margin that is 1190 × 590 mm.
- If the base plate would be too big, split it under a wall (a finger or dovetail joint, or a straight joint glued
  to a batten underneath), or ask the user to change the scale.
- Check it with the grain too: with vertical façade grain, a façade's height runs along the sheet's grain, so on a
  1200 × 600 sheet whose grain runs along 1200 the widest façade (or split façade pair) must fit across 590 mm. A
  part that only fits the other way forces its whole group (all façades, or all roofs) to that direction. Decide
  it now, not at nesting.
- Do this check in phase 1: the margin around the house on the base plate follows from it.
