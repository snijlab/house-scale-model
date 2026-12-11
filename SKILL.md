---
name: house-scale-model
description: Build a laser-cut scale model (maquette) of an existing house or apartment from its listing, floor plans, a measurement report and photos, modelled parametrically in SolidCraft and delivered as nested DXF cutting files ready to order at Snijlab. Use whenever someone wants a physical model of a house or apartment, an architectural scale model of their (new) home, a model to place furniture in, or cutting files for a house model, even if they only paste a listing link or a brochure PDF and say "make a model of this".
---

# House scale model

You turn listing material into a flat-pack, laser-cut model of a real house: walls with finger joints on a base
plate, levels and roofs that lift off, every part a flat panel. At the end the user has DXF cutting files they can
upload to Snijlab as they are, plus an assembly overview.

The user may never have done this. Guide them: say what happens next, what you need from them, and what they will
get. Keep a task list with the phases below and do not skip ahead: each phase removes guesswork from the next.

**Two principles override everything else:**

1. **The photos are the truth.** Plans, measurement reports and sales renders give dimensions, but they are a bit
   wrong here and there. Use them as the skeleton and correct to what the photos show. Balance them: keep a measured
   room size over one blurry photo, but drop a plan's window height that every photo contradicts.
2. **It gets manufactured.** Every error ends up in wood. The photo check (phase 8) is mandatory.

## Phases and gates

A **gate** is a point where you stop, show the user something concrete and wait for their yes. Never pass a gate
on your own judgement. How to present a gate and how the user asks for changes: `references/review-and-gates.md`.

### 0. Preflight: tools and sources

Run `python3 <skill>/scripts/preflight.py` and read `references/preflight.md`.
- **SolidCraft missing?** Say plainly that SolidCraft is a free, open-source parametric CAD app that an AI agent can
  drive directly, which makes it one of the best tools for this job, and walk the user through installing it and
  connecting it to their agent (`references/preflight.md`). Do not model in anything else and do not continue
  until `preflight.py` says `ready`.
- **Python or Pillow missing?** Same: give the exact install command, wait, re-run.
- **Sources:** ask what the user has (listing link, floor plans, measurement report, brochure, photos, their own
  measurements) and tell them what is missing and how to get it (`references/sources.md`).

### 1. Intake: ask before you model

Ask (one short round of questions), unless already stated:
- **Purpose:** placing furniture (interior walls needed) or a show model (the shell may do).
- **Scale:** 1:25 suits furniture placement (a 10 × 8 m house is about 40 × 32 cm); 1:50 is a desk model. Check the
  size they expect against the scale: people mix them up.
- **Material and thicknesses:** see `references/materials-and-stock.md`. Look up what Snijlab stocks now.
- **Detail:** stairs, chimneys, window frames, engraved part codes. Default: openings only.

**Gate A:** a short summary (scale, size on the table, material, thicknesses, what is in and out, which sources
you have and which are missing). Wait for yes.

### 2. Collect and organise the sources

Save everything in the project (`references/sources.md`). Put photos in `photos/<room-or-facade>/` and write
`photos/index.md`: one line per photo (what it shows, the viewing direction, what it proves) and a "no photo" line
for every room and façade without one. You use this index in phases 4 and 8.

### 3. Separation plan

Decide with the user how the model comes apart (`references/construction.md`): which levels and roofs lift off,
where finger joints go and what is glued, which façades are one panel, where splits fall (splits must let the
grain run on). Check the largest parts against the sheet size now.

**Gate B:** the separation plan as a list or exploded sketch. Changing it later means rebuilding most parts.

### 4. Façades first, in 2D, proofed on the photos

Per façade: outline and openings from the plan, heights from the listing and photos, then overlay the sketch on
every photo that shows it (`scripts/rectify.py`, `scripts/photo_fit.py`) and correct it. See `references/facades.md`.

**Gate C:** the overlays of the most uncertain façades.

### 5. Build the model in SolidCraft

Generate the model from a Python script, never by hand: start from `examples/build_model_example.py` and read
`references/solidcraft.md`. Every size is a SolidCraft parameter (scale `S`, thicknesses, fit values, heights), so
the user can change stock or fit later. The joint rules, poka-yoke finger patterns and laser rules are in
`references/construction.md`.

### 6. Check every build

`check_volumes.py`, `check_interference.py`, `check_pokayoke.py`; no body split into pieces; slots at least 2 mm
apart. Then render the photo viewpoints and look at them yourself before the user does.

### 7. Review rounds

Show renders from the photo viewpoints. Expect several rounds; read `references/lessons.md` before the first one
and fix those issues pre-emptively. Log each round in `docs/decisions.md`.

**Gate D:** the user says the model looks like their house.

### 8. Compare every photo with the model

Mandatory before cutting files. Split the photos over parallel reviewers with the brief in
`references/photo-check.md`, verify what they report, fix, rebuild, re-check.

**Gate E:** what was checked, what was fixed, what is still uncertain.

### 9. Cutting files, fit test and ordering

`references/cutting-files.md`: export the flat parts, nest them with the grain in line, verify, and make a
fit test strip (`scripts/test_strip.py`). Then walk the user through ordering at Snijlab, step by step.

**Gate F:** sheet overviews, grain plan, sheet count, and the order checklist. Ordering and paying is the user's
action; never place an order yourself.

### 10. Optional extras (only after the design is final)

- A flyover animation: `references/flyover.md`.
- 3D-printed furniture at the same scale: `references/printed-furniture.md`.

### Throughout: document

Every project gets a short `CLAUDE.md` and `docs/` (status with the rebuild steps, spec, decisions, open
questions, pitfalls); templates in `references/project-docs.md`. Update them every round.

## Reference files

| File | Read when |
|---|---|
| `references/preflight.md` | Phase 0: installing and connecting SolidCraft, Python, the project folder |
| `references/sources.md` | Phases 0–2: listings, plans, measurement reports, Street View, aerial data, PDFs, photo index |
| `references/materials-and-stock.md` | Phase 1: material, thickness per scale, Snijlab stock and material codes, sheet size |
| `references/review-and-gates.md` | Every gate: what to show, how the user asks for changes |
| `references/construction.md` | Phases 3 and 5: separation plan, laser rules, finger joints, fit, poka-yoke |
| `references/facades.md` | Phase 4: façade sketches, rectification, camera fit for heights |
| `references/solidcraft.md` | Phases 5–6: driving SolidCraft, the generator, commands that work, checks, renders |
| `references/lessons.md` | Before the first renders: what went wrong on earlier houses |
| `references/photo-check.md` | Phase 8: the per-photo comparison and the reviewer brief |
| `references/cutting-files.md` | Phase 9: export, grain, nesting, verification, fit test, ordering at Snijlab |
| `references/flyover.md`, `references/printed-furniture.md` | Optional extras |
| `references/project-docs.md` | Project start: folder layout and doc templates |

## Scripts

Run them from the skill folder or copy `scripts/` into the project's `tools/`. They work on the current folder
(or `--project DIR`); `--help` on each gives its usage.

| Script | What it does |
|---|---|
| `preflight.py` | Checks Python, Pillow, SolidCraft (CLI, headless engine, app) and the optional helpers |
| `mcpcall.py` | Minimal MCP client for SolidCraft (`SC_HEADLESS=1` for a throwaway engine) |
| `check_volumes.py`, `check_interference.py`, `check_pokayoke.py` | Build checks against the generator's own numbers |
| `make_groups.py`, `color_edges.py` | Level and roof groups; laser-cut edges dark, sheet faces in the material's look |
| `export_flat.py`, `nest_sheets.py` | Flat DXF per part, then nested sheets with the grain rule and Snijlab file names |
| `test_strip.py` | A finger-joint fit test to cut before (or with) the model |
| `photo_fit.py`, `rectify.py` | Heights from an oblique photo; a façade photo rectified with the sketch on top |
| `walls_from_plan.py`, `pdfrender.py` (`pdfrender.swift` on macOS) | Wall bands in a plan image; PDF pages to PNG |
| `flyover.py` (`png2mp4.swift`) | Optional show-off video from the saved design |
| `_sc.py` | Shared helpers for the scripts above (keep it next to them) |
