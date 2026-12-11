# Façades first: 2D sketches proofed on the photos

The 3D model is mostly façades. Get them right in 2D, on top of the photos, and most correction rounds disappear.
On an earlier house most of the user's corrections (window heights, a window far too high, a ridge 0.55 m too high,
missing piers) were façade errors an overlay would have caught.

## Per façade

1. **Skeleton from the plan:** façade length, corners, and the side positions of the openings. Side positions from
   a measurement report are usually right to a few cm.
2. **Heights from the listing:** ceiling height, floor-to-floor, stated ridge or eave heights, national height data
   where it exists (`sources.md`). Rules of thumb: a door is 2.1–2.3 m; a brick course is about 6.5 cm (count them).
3. **Draw the elevation as data:** an outline polygon plus openings `[s0, s1, z0, z1, label]` in real mm, s along
   the façade from its left end as seen from outside, z up from ground-floor level. Keep it in
   `facades/<name>.json`; the generator reads the same numbers.
4. **Overlay it on every photo that shows the façade:**
   - **Near-frontal photo:** `scripts/rectify.py facades/<name>-rectify.json`. Give it four photo points whose
     façade coordinates you trust (outer corners at ground level, sides of a door). It writes the photo as a true
     elevation with the sketch in red on top. Every red edge should sit on a real edge. The input format is in the
     script's header.
   - **Oblique photo:** perspective makes pixel ratios useless. Use `scripts/photo_fit.py`:
     1. Mark the image columns of vertical edges with a known plan position (corners, window sides) on two
        façades; six or more points.
     2. It fits camera position, direction and focal length (pitch 0). A good fit has an rms of a few px and a field
        of view of 40–90°. A degenerate fit (field of view near 180°, rms of 10+ px) means bad points: drop the
        photo.
     3. Give the horizon row (where façade horizontals stay level) and one point of known height (a threshold at
        z = 0); then any row gives a height.
     Try it on `examples/photo_fit_example.json` (synthetic points from the example house; it recovers the heights
     to the millimetre).
   - **Gables:** an oblique view can make a sloped gable look flat. Measure ridge and eaves on a frontal photo.
5. **Correct the sketch to the photos.** When two good photos agree against the plan, the photos win. When one
   blurry photo disagrees with a measured dimension, keep the dimension and note it.
6. **Proof:** re-run the overlays until every photo agrees. Show the user the most uncertain ones (Gate C).
7. Write what came from where in `docs/decisions.md`, and the leftovers in `docs/open-questions.md`.

## What plans and estimates alone got wrong before

- **Ridge height and roof slopes** estimated from a sales render or a sketch: measure them on photos.
- **Window sills and heads:** plans don't show them; every one has to come from photos.
- **Piers between openings:** the plan shows them as wall bands. Don't merge a window and a door into one opening
  unless a photo shows one frame.
- **Roof overhangs:** often larger than assumed.
- **Large feature windows:** easily drawn too high or too large.
