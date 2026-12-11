# Compare every photo with the model (phase 8)

The model will be manufactured, so this step is not optional. Do it once the model looks right to you and the
user, and before the cutting files. Do it again after any substantial correction.

## Procedure

1. List every photo: `photos/index.md`, the brochure pages, Street View screenshots, and photos the user pasted in
   the chat (save those into `photos/` first).
2. Split the list into 3–4 batches of about 10 photos and give each batch to a parallel reviewer (a subagent, if
   your agent has them) with the brief below. Independent reviewers find more than you will, because they aren't
   anchored on your model decisions. Without subagents, do the batches yourself, one at a time, as if new to the
   model.
3. While they run, don't touch the `.sc` file. Reviewers only read it through `solidcraft-cli snapshot`.
4. Collect the reports. Verify each claimed discrepancy yourself: look at the photo and the render, and drop what
   you can't see.
5. Fix the confirmed ones in the generator, rebuild, re-check, re-render the affected views.
6. Report to the user (Gate E): what was checked (the photo count), what was fixed, what is still uncertain, with
   the photo references.

## Reviewer brief (fill in the < >)

> You are checking a laser-cut architectural scale model against photos of the real house, before it is
> manufactured. Find every place where the model disagrees with the photos. Report only; do not change any project
> file.
>
> PROJECT: `<project path>`. The model is `<name>.sc`, made by `tools/build_model.py`, at 1:<S> in mm.
> Coordinates: <x axis direction and range, y axis, z up, floor levels, roof description>.
>
> YOUR PHOTOS: <file list or page range>. Look at every photo.
>
> HOW TO SEE THE MODEL: `solidcraft-cli snapshot --in "<name>.sc" --out OUT.png --width 1600 --height 1000
> --no-grid --no-axes --camera '{"target":[x,y,z],"yaw":..,"pitch":..,"distance":..,"fov":..}'` (mm and radians).
> <Known good cameras.> For interiors, hide bodies with a script file
> `{"commands":[{"command":"browser.visibility","params":{"visible":false,"items":[<bodies>]}}]}` passed as
> `solidcraft-cli snapshot script.json --in ...`, or use `--section`. Groups and body names are in
> `build/groups.json`. Write renders only to <scratch folder>. Never run `tools/mcpcall.py`, and never open or save
> the `.sc` file.
>
> KNOWN AND INTENTIONAL: <simplifications: no frames or bars, no stairs, ...>. Read `docs/decisions.md` and
> `docs/open-questions.md` first.
>
> THE PHOTOS ARE THE TRUTH. For each photo, work out where it was taken, render the model from a similar viewpoint
> and compare: window and door positions, counts, widths, sills and heads; walls and openings between rooms;
> ceilings, roof slopes, overhangs, eaves and ridge; special features. Estimate sizes from known references (a door
> is 2.1–2.3 m; a brick course is about 6.5 cm).
>
> REPORT, per photo: file or page, where it was taken, what it shows, and "matches" or a list of discrepancies. Each
> discrepancy: where; what the photo shows and what the model shows (real mm); your confidence; the render path.
> End with a ranked list of the discrepancies most worth fixing. Be concrete and skeptical.

## What tends to be found late

- the ridge too high;
- a large window too high or too large;
- glazing that should reach the floor;
- an interior wall that runs too far and splits a space;
- piers missing between openings.
