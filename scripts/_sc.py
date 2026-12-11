"""Shared helpers for the house-scale-model scripts: the project folder and calls through mcpcall.py.

Every script works on a project folder: --project DIR, else $MAQUETTE_PROJECT, else the current folder. Calls go to
the running SolidCraft app, or, with a design file, to a fresh headless engine that opens it first (and saves it
back when asked), so the app is never touched.
"""
import json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def project_dir(arg=None):
    return os.path.abspath(arg or os.environ.get("MAQUETTE_PROJECT") or os.getcwd())


def calls(cs, project, design=None, save=False):
    """Run tool calls in one MCP session; returns the text reply of each call (in order).
    With `design`, a headless engine opens it first; with save=True it saves it back afterwards."""
    pre = [{"tool": "open", "args": {"path": os.path.abspath(design)}}] if design else []
    post = [{"tool": "save", "args": {"path": os.path.abspath(design)}}] if design and save else []
    fd, path = tempfile.mkstemp(suffix=".json", dir=os.path.join(project, "build") if os.path.isdir(os.path.join(project, "build")) else None)
    with os.fdopen(fd, "w") as f:
        json.dump(pre + cs + post, f)
    env = dict(os.environ, MAQUETTE_PROJECT=project, **({"SC_HEADLESS": "1"} if design else {}))
    try:
        r = subprocess.run([sys.executable, os.path.join(HERE, "mcpcall.py"), "--file", path],
                           capture_output=True, text=True, env=env)
    finally:
        os.remove(path)
    out = r.stdout.split("----\n")
    if out and not out[-1].strip():
        out = out[:-1]
    out = [o.strip() for o in out]
    if design:
        if not out or '"errors": 0' not in out[0].replace(" ", "").replace('"errors":0', '"errors": 0'):
            sys.exit("could not open the design:\n" + (out[0][:500] if out else r.stderr[-500:]))
        out = out[1:]
        if save:
            out = out[:-1]
    if len(out) < len(cs):
        sys.exit("SolidCraft stopped early:\n" + r.stderr[-1500:])
    return out


def as_json(txt):
    try:
        d = json.loads(txt)
    except ValueError:
        raise SystemExit("unexpected reply from SolidCraft:\n" + txt[:500])
    return d.get("result", d) if isinstance(d, dict) else d
