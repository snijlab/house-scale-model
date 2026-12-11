# Gates and review: what to show, how to ask for changes

A gate is a stop: show something concrete, say what you need from the user, and wait. Each gate below says what to
show. Keep every gate message short: a picture or a table first, then at most a few questions.

## The gates

| Gate | After phase | Show | The user decides |
|---|---|---|---|
| A | 1 Intake | Scale and size on the table, material and thicknesses, what is in and out, the sources you have and the gaps | Go, or change the brief |
| B | 3 Separation plan | A list or exploded sketch: which levels and roofs lift off, finger joints vs glue, façade panels and splits, the largest part against the sheet | The construction (changing it later means rebuilding most parts) |
| C | 4 Façades | The overlays of the most uncertain façades on their photos (sketch in red on the photo) | The façade heights and openings |
| D | 7 Review rounds | Renders from the photo viewpoints, the photo next to each render | "It looks like my house" |
| E | 8 Photo check | What was checked (photo count), what was fixed, what is still uncertain with photo references | Accept the remaining uncertainty, or measure it |
| F | 9 Cutting files | Sheet overviews (PNG), sheet count per thickness, the grain plan with its numbers, the fit-test choice, the order checklist | Order (the user places the order, never you) |

Before every gate, look at what you show yourself. A render you have not looked at is not ready.

## Renders that help

- Put the photo and the render from the same viewpoint side by side, with the same crop. The user compares, you
  don't have to describe.
- One state per picture: complete, roofs off, upper level off. The levels lift off, so show that.
- Use the birch look and dark laser edges (`color_edges.py`): the user judges the model as the real thing.
- Label views with the façade or room name the user uses, not your internal codes.

## How the user asks for changes

Tell the user at the first review gate how to give feedback; it saves rounds:

1. **Annotated screenshots work best.** Take a screenshot of the render (or of the SolidCraft window), draw on it
   (circle, arrow, a line where the edge should be) and paste it into the chat. A note on the screenshot like
   "window 30 cm lower" or "this wall stops here" is enough.
2. **Name the part.** Every part has a code (W01, F03, ...) in its body name in SolidCraft and on the sheet overviews.
   "W05: the door is 20 cm too far left" is unambiguous.
3. **Point at the evidence.** "See photo 12" or the photo itself: the photos are the truth, so a photo reference
   settles most questions.
4. **Measurements win.** If the user can measure something in the real house, that beats every photo.
5. **Say what not to model.** Users often sketch bars, frames or furniture on a screenshot to explain the room;
   ask whether they want them modelled before you add them.

The user can also change a parameter directly in SolidCraft (a thickness, a fit value). Before the next rebuild,
compare the live parameters with the generator and carry their change over (`solidcraft.md`), or the rebuild
overwrites it.

## Keeping track

Log every round in `docs/decisions.md`: the date, what the user asked, what you changed, and where the evidence
came from. Unresolved items go to `docs/open-questions.md` with the photo references. Read `lessons.md` before the
first review round: most first-round corrections are predictable.
