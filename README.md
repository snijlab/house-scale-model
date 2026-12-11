# house-scale-model: a laser-cut scale model of your house, with an AI agent

An agent skill that turns the material of a house listing (floor plans, a measurement report, photos) into a
flat-pack, laser-cut scale model: walls with finger joints on a base plate, floors and roofs that lift off, every
part a flat panel. At the end you have DXF cutting files, nested on sheets with the wood grain in line, ready to
upload to an online laser-cutting service such as [Snijlab](https://www.snijlab.nl).

![The example house, roof on and roof off](examples/example-house.png)

## What you need

- An AI coding agent that loads skills (for example Claude Code).
- [SolidCraft](https://solidcraft.io/), a free and open-source parametric CAD application the agent drives through
  its MCP server. The agent builds the whole model from a script, with every size a parameter.
- Python 3.9+ with Pillow. Optional: PyMuPDF (PDF pages), ffmpeg (the flyover video).
- The sources for your house: floor plans (ideally with dimensions), photos of every façade, and whatever else you
  can find. The skill tells you what is missing and how to get it.

## Quick start

1. Put this folder where your agent finds skills (for Claude Code: `~/.claude/skills/house-scale-model/`).
2. Make an empty project folder for your house and start the agent there.
3. Say what you want, for example: "Make a 1:25 scale model of this house" with the listing link or the PDFs.

The agent first runs `scripts/preflight.py` to check the tools, then walks you through intake, sources, the
construction plan, façades, the build, review rounds and a photo-by-photo check, with a stop for your approval at
each step. It ends with the cutting files, a fit test strip and a step-by-step order list.

To check your setup yourself:

```
python3 scripts/preflight.py
```

To try the machinery without a house of your own, build the example (see `examples/README.md`).

## What is in here

| Path | What |
|---|---|
| `SKILL.md` | The process the agent follows, in phases with approval gates |
| `references/` | Detail per phase: sources, materials, construction and fit, façades, SolidCraft, cutting files and ordering |
| `scripts/` | Preflight, build checks, flat export, nesting with grain, fit test strip, photo measurement, flyover |
| `examples/` | A complete generator for a simple two-storey house, sample photo-fit data, example renders |

![A nested 9 mm sheet with part codes and grain arrows](examples/example-sheet-9mm.png)

## Good to know

- The model is only as good as the sources. Photos beat plans: the process checks every façade against the photos
  before building, and every photo against the model before cutting.
- Joint fit depends on the material, the batch and the laser. The values in the skill worked for birch plywood
  cut at Snijlab; cut the test strip to tune them for yours.
- The skill never places an order. You upload the files and choose the delivery yourself.
- Listing photos and plans belong to their owners: keep them in your private project folder.

## Licence

MIT, see [LICENSE](LICENSE). Made by [Snijlab](https://www.snijlab.nl).
