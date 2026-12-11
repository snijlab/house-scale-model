# SolidCraft: generator, commands, checks

## Driving SolidCraft

- Use the SolidCraft MCP server if it is connected in the session (`preflight.md`). If it isn't, the scripts use
  `scripts/mcpcall.py`, a minimal MCP client:
  - `mcpcall.py TOOL '{json}'`, or `mcpcall.py --file calls.json` with `[{"tool": ..., "args": {...}}, ...]`.
  - By default it connects to the running app (control port 27878, or `SOLIDCRAFT_PORT`).
  - `SC_HEADLESS=1` uses a throwaway headless engine instead: try commands there without touching the user's design.
  - It may only read and write inside the project folder (`MAQUETTE_PROJECT`, or the current folder).
- **SolidCraft's own reference is built in:** `skill_reference {"skill": "solidcraft-modeling"}` (also `-editing`,
  `-checking`). Read it once before the first build.
- **Unknown command names** return "closest:" suggestions. `describe_command {"id": "solid.box"}` gives one
  command's parameters.
- **Batch files:** `batch {"path": "<absolute path inside the project>", "verbose": false}` runs
  `{"commands": [{"command": ..., "params": {...}}, ...]}`. A batch is checked before its first step, and a failing
  step rolls the whole batch back.
- **`new_design` discards the open design.** Save or back up the `.sc` file first (`build/backup/`).
- **Renders without touching the app:**
  `solidcraft-cli snapshot --in design.sc --out x.png --width 1600 --height 1000 --no-grid --no-axes --camera
  '{"target":[x,y,z],"yaw":..,"pitch":..,"distance":..,"fov":..}'` (mm and radians).
  - `--body NAME:opacity=0.3` shows a body see-through; `--section z=100` cuts the model.
  - To hide bodies completely, pass a script: `solidcraft-cli snapshot hide.json --in design.sc ...` with
    `{"commands":[{"command":"browser.visibility","params":{"visible":false,"items":[...]}}]}`. It runs on a copy;
    the `.sc` file is never changed. (`opacity=0` still draws the outlines.)

## The generator (`examples/build_model_example.py`)

Copy it to the project's `tools/build_model.py` and replace its HOUSE DATA section with your house.

- **`E`** holds a SolidCraft expression string together with its value for the default parameters. All geometry is
  written as expressions, so every size follows the parameters in SolidCraft; the values feed the generator's own
  checks.
- **`param(name, expr, value, comment)`.** A parameter can only refer to parameters added before it.
  Thicknesses `t_*`; fit `kerf`, `mat_tol`, `press`, `slot_clr`, `slot_clamp`; scale `S` (real sizes are written
  `"<mm> mm / S"`); heights, sills and heads.
- **`wall(code, name, level, axis, band, span, top, kind, openings, ...)`:**
  - `top`: `("flat", h)` or `("roof", h)` (cut by the roof cutters);
  - `openings`: `(along0, along1, z0, z1)` in real mm;
  - `bottom=`, `tabs=False` (glued, no fingers).
- **Batches**, in order: `00_params`, `01_plates`, `02_walls`, `03_cutters`, `04_openings`, `05_tabs`, `06_slots`,
  `07_extras`, `08_roofs`, `09_cleanup_groups`. Plus `expected.json`, `press_fit.json`, `fingers.json`,
  `grain.json`, `groups.json`, `scene.json` and `run_all.json` (all batches in order, then a `measure`).
- It checks what it can before SolidCraft sees anything: openings must stay below the wall top and at least 4 mm
  from the wall ends (assertions); a finger whose slot would run into another slot is dropped, and a wall without a
  unique finger pattern is named (notes on stderr).

## Rebuild

In the running app (the user watches):

```
python3 tools/build_model.py
python3 tools/mcpcall.py new_design '{"name":"<name>"}'
python3 tools/mcpcall.py --file build/run_all.json > build/log_all.txt
python3 tools/check_volumes.py
python3 tools/check_interference.py
python3 tools/check_pokayoke.py build/fingers.json
python3 tools/make_groups.py
python3 tools/color_edges.py
python3 tools/mcpcall.py save '{"path":"<absolute project path>/<name>.sc"}'
```

Headless (no app; good for checks and for agents working in parallel): add a save step to the end of
`build/run_all.json` (`{"tool": "save", "args": {"path": "<abs>/<name>.sc"}}`) and run it with `SC_HEADLESS=1`,
then pass `--design <name>.sc` to `check_interference.py` (checks the saved file), `make_groups.py` and
`color_edges.py` (change it and save it again); `--help` on each.

**When the user tunes a value in the app** (a parameter), compare the live parameters
(`execute {"command": "parameters.list"}`) with the generator before rebuilding, and carry their change over. A
rebuild overwrites the live design.

## Commands that worked

| Need | Command |
|---|---|
| Box, cut, join | `solid.box {name, base:[x,y,z], length, width, height, operation:"new"/"cut"/"join", targets:[...]}` |
| Round hole through a wall | `solid.cylinder {diameter, height, base, axis:"X"/"Y", operation:"cut", targets}` |
| Tilt a plate | `solid.move` with a rotation about `[0,1,0]`. Compare volumes after every cut: a cut with the wrong sense "succeeds" while removing nothing. |
| Parameters | `parameters.add {name, expression, comment}`; `set_parameter` for one change, a `batch` of `parameters.change` for several. |
| Volumes | `measure {summary:true}` |
| Overlaps | `inspect.interference` (via `execute`). Every finger press fit shows up as one. |
| Faces | `model.faces {body}`: the largest planar face for the cutting export |
| Laser edges | `color_edges.py` after the build. It always passes `body`: without it, a face point touching another part colours that part. |
| Colour | `appearance.assign {"appearance": ..., "bodies": [...]}`; `appearance.library` lists the looks. |
| Groups | `browser.group {folder:"bodies", name, items, parent?}`. Nested groups need the parent's id: `make_groups.py` makes them round by round. |
| Cutting outline | `sketch.create {plane:{face:point, body, index}}` (projects the face's loops), `sketch.export_dxf {path, layers:"roles", join:true}`, `sketch.finish` |
| Check a DXF | Headless: `sketch.create {plane:"XY"}`, `sketch.insert_dxf {path}`, `sketch.finish`; the reply's `profiles` is the closed-loop count |

## Checks after every build

- `check_volumes.py`: every body's volume equals the generator's number (within 0.05%). A mismatch means a cut
  missed, a finger didn't join, or a panel split (an extra body `... (1)`).
- `check_interference.py`: every overlap is an intended press fit. Anything else is a real collision.
- `check_pokayoke.py`: no wall fits in a wrong place or turned round.
- **Renders:** look at them yourself from the photo viewpoints before the user sees them.
