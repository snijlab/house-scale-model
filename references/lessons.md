# Lessons from earlier houses

Read this before the first renders and fix these pre-emptively. Add to it after every project. The round-by-round
list comes from one example house (a detached two-storey house with a garage wing, at 1:25 in birch plywood).

## What the user corrected, round by round (example house)

1. **Ground floor.** Scale confusion: the user said 1:50 but expected about 70 cm, which is 1:25.
2. **Fingers and first floor.** The user set the finger rule (finger at its true size, slot a bit wider and a bit
   shorter); a fireplace and door frames were added.
3. **First floor and roofs**, from the upper-floor plan and a cut-away in the brochure.
4. **Details from photos:** two roof parts that are one plane in reality didn't align; finger ends showed in the
   upper-floor façades (now glued against the plate edge); a balcony wall with a pattern of holes was missing; a
   window needed a sloped top; a large window was far too high; upper-floor window sides didn't line up with the
   ground floor; an interior wall ran too far and split an L-shaped space in two; the user drew bars on screenshots
   but didn't want them modelled.
5. **More from photos:** north-façade window heights; a missing pier between a garage door and a window; the ridge
   0.55 m too high (found with the camera fit); a glass panel that should reach the floor.
6. **Cutting files:** the sheet size had to be the supplier's, not a guess; the exact fit formula; another missing
   pier; the model should show in a wood colour.
7. **The per-photo check** (three reviewers, 33 photos and pages) still found seven errors after six rounds:
   piers far too slim (two plans disagreed and the wrong one was used), a window clashing with an interior wall, a
   solid band in a glass screen, a window too high, a sill on glazing that runs almost to the floor, a hole pattern,
   and a carport height. It is worth the effort.

## Generalised

- **Photos beat plans** for every height, sill, head, overhang and slope. Plans are right about side positions and
  room sizes to a few cm.
- **Do the façades in 2D on the photos first** (`facades.md`). Rounds 4 and 5 above were almost all façade fixes.
- **Keep the piers.** Where an interior wall meets the façade there is a pier; the plan's wall band gives its width.
- **Check every room's shape** on the upper-floor plan and photos: an interior wall drawn too long merges or splits
  rooms.
- **Roofs:** measure ridge and eaves on a frontal gable photo or with the camera fit, never on a 3D sales render.
  Roof planes that are one plane in reality are modelled as one plane.
- **Hidden joints:** the user cares how the finished model looks. No visible joints in façades; glue where fingers
  would show.
- **Don't model** window bars, frames or furniture unless asked. Do model distinctive features.
- **Sheet size and thicknesses** come from the supplier's actual stock, checked at the start.
- **After a user tweak in the app**, diff the live parameters before you rebuild, or you overwrite their change.
- **Colour the model** (a wood look plus dark laser edges, `color_edges.py`) so every render looks like the parts.
- **When two floor plans disagree on a façade**, check which one the photos support before aligning one to the
  other.
- **Exterior-wall openings must never cross the end of an interior wall** that meets the façade. A generator check
  catches it cheaply.
- **Reviewers disagree on low-confidence items.** Act on what two agree on or what you can see yourself; put the
  rest in `open-questions.md` with the photo references.
- **Butting roof plates:** a tilted plate's square end leans by `t·sin(angle)` at the top. Shorten the plate by
  `t·tan(angle)` so the neighbouring plate doesn't overlap it (`check_interference.py` finds this).
- **Equal, evenly spread fingers make assembly a puzzle.** Everything fitted, but 20 of 33 walls also fitted
  somewhere else. Poka-yoke the fingers from the start (`construction.md`) and run `check_pokayoke.py`.
- **The fit formula held** in birch plywood: 9 mm joints needed a light tap, 4 mm were slightly too easy. Run the
  test strip for your material (`construction.md`).
- **Check which face gets an engraving.** A laser engraves the sheet's top face. A DXF drawn as seen from the wrong
  side mirrors every part, with the codes on the outside. Assert in the generator which face is up.
- **Chimneys** are rarely on the plans: measure them on aerial or oblique photos with a camera fit on known model
  points from two façades. Four glued walls per chimney; the walls across the slope get a flat bottom.
- **Printed parts in a laser-cut model** (a stair, railings): keep them in their own batch and their own expected-
  volume file, so the cutting export skips them. Decide which level each one belongs to, and check that every level
  still lifts off.
