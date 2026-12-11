# Preflight: tools, project folder and sources

Do this before anything else. A missing tool found halfway costs the user a lot more than five minutes now.

## 1. Run the check

```bash
python3 <skill>/scripts/preflight.py
```

It prints one line per item (`OK`, `MISSING` for required items, `option` for optional ones) with the fix, and
ends with `ready` or the number of missing items. It installs nothing. Tell the user in plain words what is
missing and what you will do about it; give install commands for them to run when the agent cannot (an installer
that needs their password, a download they must approve).

## 2. SolidCraft

**What to tell the user when it is missing.** SolidCraft is a free, open-source parametric 3D CAD application. An
AI agent can drive it directly through its MCP server, so the whole model is built from a script with every size
as a parameter, checked by measuring volumes, and exported to exact DXF outlines. That makes it one of the best
tools for this job: you see the house appear in the app while it is built, and a change of scale or sheet
thickness is one parameter instead of a redraw. This skill depends on it.

**Install** (checked 2026-12-10; the website is the authority):
- Website and downloads: https://solidcraft.io/
- macOS with Homebrew: `brew install --cask tangency-labs/tap/solidcraft`. This installs `SolidCraft.app` and the
  command-line tool `solidcraft-cli` on the PATH.
- Other platforms: see the website. The Homebrew cask is macOS only; whether Windows and Linux builds exist is not
  verified here.

**Connect it to the agent.** `solidcraft-cli mcp setup` adds a `solidcraft` MCP server to the AI clients it finds:

```bash
solidcraft-cli mcp setup --client claude-code          # or claude-desktop, cursor, opencode; --dry-run to preview
solidcraft-cli mcp setup --client claude-code --live   # also `solidcraft-live`, which drives the open app
```

Restart the agent session afterwards so the new server loads. Two ways of working, both fine:
- **Headless** (`solidcraft` server, or `SC_HEADLESS=1 scripts/mcpcall.py`): no window; the model is built, saved
  and rendered to images. Good for checks and renders.
- **Live** (the app is open with its control port, default 27878): the user watches the model being built and can
  click around in it. Start the control server from the app's settings, or `solidcraft --control 27878`.
  `preflight.py` reports whether the port answers.

When the MCP server is not connected in the session, `scripts/mcpcall.py` talks to SolidCraft by itself; every
script here uses it. `skill_reference {"skill": "solidcraft-modeling"}` gives SolidCraft's own modelling
reference (command shapes, known traps).

## 3. Python and packages

- Python 3.9 or newer. Pillow for every image step: `python3 -m pip install pillow`.
- Optional: PyMuPDF for PDF pages on any platform (`python3 -m pip install pymupdf`); on macOS
  `scripts/pdfrender.swift` works without it.
- Optional, only for the flyover video: ffmpeg, or on macOS the built-in `swift` (`scripts/png2mp4.swift`).

## 4. The project folder

Make one folder per house, outside the skill folder. The layout is in `project-docs.md`. Scripts work on the
current folder, so run them from the project folder (or pass `--project`). SolidCraft's MCP server may only read
and write inside the folders it is allowed (`mcpcall.py` allows the project folder); keep batch files and designs
inside it.

## 5. What the user has: sources

Ask, and tick off:

| Source | Why | If missing |
|---|---|---|
| Floor plans, ideally with dimensions | Wall positions and room sizes | Listing's plan images; the brochure; the seller or agent; the municipality's building file; measure it yourself |
| Measurement report (e.g. a Dutch NEN 2580 report) | The best dimensions: inner faces to the cm | Ask the agent; else plans plus a few tape measurements |
| Listing photos, all of them | Heights, windows, roof: the truth | The listing (opened in the user's browser), the brochure |
| Façade views | Every façade, ideally straight on | Street View screenshots, the user's own photos (see `sources.md`) |
| Brochure PDF | Larger photos, plans with dimensions | The listing's "brochure" link or the agent's website |
| Heights (ceiling, ridge, eaves) | Plans rarely show them | Listing text; national height data (3D BAG in NL); camera fit on photos |
| The user's own photos and measurements | Fills every gap | A short shopping list: which room, which wall, which height |

Tell the user which gaps matter for their purpose (furniture placement needs interior walls and door positions; a
show model needs façades and roof) and which you will estimate and mark as open questions.
