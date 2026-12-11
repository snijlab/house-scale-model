#!/usr/bin/env python3
"""Show-off flyover of the model: an orbiting camera in three states (complete, roof off, roof and upper level
off), as an MP4 and a GIF. Optional; make it only once the design is final.

It only reads the saved design: every frame is a `solidcraft-cli snapshot` of the .sc file with a small script
that hides the bodies of a state (`browser.visibility`), so it never touches the running SolidCraft app and never
saves the design. (`--body NAME:opacity=0` is not used: it still draws the hidden bodies' outlines.)

    python3 flyover.py --preview       # a contact sheet of keyframes only: check the cameras first
    python3 flyover.py                 # render, then write media/model-flyover.mp4 and .gif
    python3 flyover.py --frames DIR    # keep the frames in DIR (re-running skips frames already there)

Run it in the project folder (or --project). The states and the camera come from build/scene.json, written by the
generator: "center" and "size" of the base plate (model mm), "height" of the model, and "states", a list of group
lists to hide (groups from build/groups.json), e.g. [[], ["Roof"], ["Roof", "First floor"]]. --target, --distance
and --states override them. The MP4 is encoded with ffmpeg when it is installed, else with png2mp4.swift
(AVFoundation, macOS only). The GIF is made with Pillow.
"""
import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = DESIGN = GROUPS = None     # set in main()

# ---- the sequence --------------------------------------------------------
DURATION = 21.0           # s of camera motion
END_HOLD = 0.6            # s the last frame is held
FADE = 1.0                # s cross-fade between states
STATE_STARTS = [0.0, 7.0, 14.0]   # the state changes are centred on these times (one per state)
STATE_HIDE = [[], [], []]         # groups hidden in each state: from build/scene.json or --states
TARGET_XY = (0.0, 0.0)            # middle of the base plate, mm: from build/scene.json or --target
YAW_START = 0.35                  # rad; pi looks at the facade on the +y side
YAW_SPAN = 2 * math.pi + 0.4      # a bit more than one turn over the whole film
YAW_EASE = 0.8                    # 0 = constant speed, 1 = starts and stops from standstill
# (time, pitch rad, distance as a factor of --distance, target z as a factor of the model height)
KEY_SHAPE = [
    (0.0, 0.42, 1.00, 0.25),
    (6.5, 0.50, 1.00, 0.22),
    (13.5, 0.72, 1.05, 0.15),
    (DURATION, 0.95, 1.10, 0.04),
]
KEYS = []                 # filled in main(): (time, pitch, distance mm, target z mm)
FOV = None                # None: snapshot's default


def smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def camera(t):
    u = t / DURATION
    yaw = YAW_START + YAW_SPAN * (u - YAW_EASE * math.sin(2 * math.pi * u) / (2 * math.pi))
    for (t0, *a), (t1, *b) in zip(KEYS, KEYS[1:]):
        if t <= t1:
            s = smooth((t - t0) / (t1 - t0))
            pitch, dist, tz = (x + (y - x) * s for x, y in zip(a, b))
            break
    cam = {"target": [TARGET_XY[0], TARGET_XY[1], tz], "yaw": yaw, "pitch": pitch, "distance": dist}
    if FOV:
        cam["fov"] = FOV
    return cam


def states_at(t):
    """[(state, weight)] for time t: one state, or two during a cross-fade."""
    for i in range(len(STATE_STARTS) - 1, 0, -1):
        c = STATE_STARTS[i]
        if t >= c + FADE / 2:
            return [(i, 1.0)]
        if t > c - FADE / 2:
            w = smooth((t - (c - FADE / 2)) / FADE)
            return [(i - 1, 1 - w), (i, w)]
    return [(0, 1.0)]


# ---- rendering -----------------------------------------------------------
def write_state_scripts(workdir):
    groups = json.load(open(GROUPS))
    paths = []
    for i, hide in enumerate(STATE_HIDE):
        bodies = [b for g in hide for b in groups[g]]
        p = os.path.join(workdir, f"state{i}.json")
        cmds = [{"command": "browser.visibility", "params": {"visible": False, "items": bodies}}] if bodies else []
        json.dump({"commands": cmds}, open(p, "w"))
        paths.append(p)
    return paths


def render(script, cam, out, w, h):
    if os.path.exists(out):
        return
    tmp = out + ".part.png"
    cmd = ["solidcraft-cli", "snapshot", script, "--in", DESIGN, "--out", tmp,
           "--width", str(w), "--height", str(h), "--no-grid", "--no-axes",
           "--camera", json.dumps(cam)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not os.path.exists(tmp):
        raise RuntimeError(f"snapshot failed for {out}:\n{r.stderr[-2000:]}")
    os.replace(tmp, out)


def run_jobs(jobs, n):
    done = 0
    with ThreadPoolExecutor(max_workers=n) as ex:
        for f in [ex.submit(render, *j) for j in jobs]:
            f.result()
            done += 1
            if done % 25 == 0 or done == len(jobs):
                print(f"  rendered {done}/{len(jobs)}", flush=True)


def preview(args, workdir):
    scripts = write_state_scripts(workdir)
    times = [i * DURATION / 11 for i in range(12)]
    w, h = 480, 270
    jobs, tiles = [], []
    for k, t in enumerate(times):
        st = max(states_at(t), key=lambda s: s[1])[0]
        out = os.path.join(workdir, f"preview_{k:02d}.png")
        jobs.append((scripts[st], camera(t), out, w, h))
        tiles.append(out)
    run_jobs(jobs, args.jobs)
    sheet = Image.new("RGB", (w * 4, h * 3), "white")
    for k, p in enumerate(tiles):
        sheet.paste(Image.open(p).convert("RGB"), ((k % 4) * w, (k // 4) * h))
    out = os.path.join(args.out_dir, "flyover-preview.png")
    sheet.save(out)
    print("wrote", out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--jobs", type=int, default=max(1, (os.cpu_count() or 4) // 2))
    ap.add_argument("--frames", help="folder for the frames (default: a temporary folder, removed afterwards)")
    ap.add_argument("--out-dir", help="output folder (default: media/ in the project)")
    ap.add_argument("--name", default="model-flyover")
    ap.add_argument("--gif-width", type=int, default=720)
    ap.add_argument("--gif-fps", type=int, default=15)
    ap.add_argument("--preview", action="store_true", help="only a 4x3 contact sheet of keyframes")
    ap.add_argument("--design", help="the .sc file (default: the only .sc in the project folder)")
    ap.add_argument("--project", help="project folder (default: the current folder)")
    ap.add_argument("--target", help="x,y of the orbit centre in model mm (default: build/scene.json)")
    ap.add_argument("--distance", type=float, help="camera distance in mm (default: 1.5 x the base plate diagonal)")
    ap.add_argument("--states", help='JSON list of group lists to hide per state, e.g. \'[[], ["Roof"]]\'')
    args = ap.parse_args()
    global ROOT, DESIGN, GROUPS, STATE_HIDE, STATE_STARTS, TARGET_XY, KEYS
    ROOT = os.path.abspath(args.project or os.environ.get("MAQUETTE_PROJECT") or os.getcwd())
    GROUPS = os.path.join(ROOT, "build", "groups.json")
    _sc = [f for f in os.listdir(ROOT) if f.endswith(".sc")]
    DESIGN = os.path.abspath(args.design) if args.design else os.path.join(ROOT, _sc[0]) if len(_sc) == 1 else None
    if not DESIGN:
        sys.exit("more than one (or no) .sc file in the project folder: pass --design")
    spath = os.path.join(ROOT, "build", "scene.json")
    scene = json.load(open(spath)) if os.path.exists(spath) else {}
    if args.target:
        TARGET_XY = tuple(float(v) for v in args.target.split(","))
    elif "center" in scene:
        TARGET_XY = tuple(scene["center"])
    else:
        sys.exit("no build/scene.json: pass --target x,y (and --distance, --states)")
    size = scene.get("size", [600, 400])
    dist = args.distance or 1.5 * math.hypot(*size)
    height = scene.get("height", 0.4 * max(size))
    STATE_HIDE = json.loads(args.states) if args.states else scene.get("states", [[]])
    STATE_STARTS = [i * DURATION / len(STATE_HIDE) for i in range(len(STATE_HIDE))]
    KEYS = [(t, p, f * dist, z * height) for t, p, f, z in KEY_SHAPE]
    groups = json.load(open(GROUPS))
    for st in STATE_HIDE:
        for g in st:
            if g not in groups:
                sys.exit(f"state hides group {g!r}, which build/groups.json does not have")
    args.out_dir = args.out_dir or os.path.join(ROOT, "media")
    os.makedirs(args.out_dir, exist_ok=True)

    workdir = args.frames or tempfile.mkdtemp(prefix="flyover_")
    os.makedirs(workdir, exist_ok=True)
    if args.preview:
        preview(args, workdir)
        return

    scripts = write_state_scripts(workdir)
    n = int(round(DURATION * args.fps)) + 1
    plan, jobs = [], []
    for i in range(n):
        t = i / args.fps
        parts = []
        for st, wgt in states_at(t):
            p = os.path.join(workdir, f"s{st}_{i:05d}.png")
            jobs.append((scripts[st], camera(t), p, args.width, args.height))
            parts.append((p, wgt))
        plan.append(parts)
    print(f"{n} frames, {len(jobs)} snapshots, {args.jobs} at a time")
    run_jobs(jobs, args.jobs)

    # compose: cross-fades blended, then the held end
    fdir = os.path.join(workdir, "final")
    os.makedirs(fdir, exist_ok=True)
    hold = int(round(END_HOLD * args.fps))
    k = 0
    for parts in plan + [plan[-1]] * hold:
        img = Image.open(parts[0][0]).convert("RGB")
        if len(parts) == 2:
            img = Image.blend(img, Image.open(parts[1][0]).convert("RGB"), parts[1][1])
        img.save(os.path.join(fdir, f"frame_{k:05d}.png"))
        k += 1
    print(f"composed {k} frames ({k / args.fps:.1f} s)")

    mp4 = os.path.join(args.out_dir, args.name + ".mp4")
    if shutil.which("ffmpeg"):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(args.fps),
                        "-i", os.path.join(fdir, "frame_%05d.png"), "-c:v", "libx264", "-preset", "slow",
                        "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", mp4], check=True)
    else:
        if not shutil.which("swift"):
            sys.exit("no ffmpeg and no swift: install ffmpeg to encode the MP4 (the frames are in " + fdir + ")")
        subprocess.run(["swift", os.path.join(HERE, "png2mp4.swift"), fdir, mp4, str(args.fps)], check=True)
    print("wrote", mp4, f"{os.path.getsize(mp4) / 1e6:.1f} MB")

    # GIF: every (fps/gif_fps)th frame, scaled, one shared palette
    step = max(1, round(args.fps / args.gif_fps))
    gw = args.gif_width
    gh = round(args.height * gw / args.width)
    frames = [Image.open(os.path.join(fdir, f"frame_{j:05d}.png")).convert("RGB").resize((gw, gh), Image.LANCZOS)
              for j in range(0, k, step)]
    sample = Image.new("RGB", (gw, gh * 6))
    for j, f in enumerate(frames[:: max(1, len(frames) // 6)][:6]):
        sample.paste(f, (0, j * gh))
    pal = sample.quantize(colors=255, method=Image.Quantize.MEDIANCUT)
    q = [f.quantize(palette=pal, dither=Image.Dither.NONE) for f in frames]
    gif = os.path.join(args.out_dir, args.name + ".gif")
    q[0].save(gif, save_all=True, append_images=q[1:], duration=round(1000 * step / args.fps),
              loop=0, optimize=False, disposal=1)
    print("wrote", gif, f"{os.path.getsize(gif) / 1e6:.1f} MB")

    if not args.frames:
        shutil.rmtree(workdir, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
