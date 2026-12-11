#!/usr/bin/env python3
"""Preflight: check that everything the house-scale-model skill needs is installed, before any modelling.

  python3 preflight.py              # prints one line per item: OK, MISSING (required) or optional
  python3 preflight.py --json       # the same as JSON, for the agent

Checks: Python version, Pillow, SolidCraft (solidcraft-cli), whether the SolidCraft app's control port answers,
a headless SolidCraft engine, and the optional helpers (PyMuPDF for PDFs, ffmpeg or macOS swift for the flyover
video). Exit code 1 when something required is missing. It installs nothing.
"""
import argparse, json, os, platform, shutil, socket, subprocess, sys

APP_CLI = "/Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli"
HERE = os.path.dirname(os.path.abspath(__file__))


def check():
    res = []
    def add(name, ok, required, detail, fix=""):
        res.append(dict(name=name, ok=bool(ok), required=required, detail=detail, fix=fix))

    v = sys.version_info
    add("Python 3.9+", v >= (3, 9), True, platform.python_version(), "install Python 3 from python.org or your package manager")
    try:
        import PIL
        add("Pillow", True, True, PIL.__version__)
    except ImportError:
        add("Pillow", False, True, "not installed", f"{sys.executable} -m pip install pillow")

    cli = os.environ.get("SOLIDCRAFT_CLI") or shutil.which("solidcraft-cli") or (APP_CLI if os.path.exists(APP_CLI) else None)
    ver = ""
    if cli:
        try:
            ver = subprocess.run([cli, "--version"], capture_output=True, text=True, timeout=30).stdout.strip()
        except Exception as e:      # noqa: BLE001
            ver = f"found but does not run: {e}"
    install = ("brew install --cask tangency-labs/tap/solidcraft" if platform.system() == "Darwin"
               else "see https://solidcraft.io/ for the installer for this platform")
    add("SolidCraft (solidcraft-cli)", bool(cli) and ver.startswith("solidcraft"), True, ver or "not found",
        f"{install}; then connect it to your agent: solidcraft-cli mcp setup --client claude-code "
        "(add --live to drive the open app as well)")

    if cli and ver.startswith("solidcraft"):
        try:
            r = subprocess.run([sys.executable, os.path.join(HERE, "mcpcall.py"), "version", "{}"], capture_output=True,
                               text=True, timeout=120, env=dict(os.environ, SC_HEADLESS="1"))
            ok = r.returncode == 0 and r.stdout.strip()
            txt = " ".join(r.stdout.split("----")[0].split())
            add("SolidCraft headless engine", ok, True, (txt or "no reply")[:80],
                "run `solidcraft-cli mcp --headless` by hand and read the error")
        except Exception as e:      # noqa: BLE001
            add("SolidCraft headless engine", False, True, str(e)[:80])
    port = int(os.environ.get("SOLIDCRAFT_PORT", "27878"))
    try:
        socket.create_connection(("127.0.0.1", port), timeout=1).close()
        add(f"SolidCraft app on port {port}", True, False, "answers: you can watch the model being built")
    except OSError:
        add(f"SolidCraft app on port {port}", False, False, "not running (fine: the scripts can work headless)",
            f"open SolidCraft and enable its control server, or run `solidcraft --control {port}`")

    try:
        import fitz  # noqa: F401
        add("PyMuPDF (PDF pages)", True, False, "installed")
    except ImportError:
        mac = platform.system() == "Darwin" and shutil.which("swiftc")
        add("PyMuPDF (PDF pages)", bool(mac), False, "not installed" + ("; pdfrender.swift works instead" if mac else ""),
            f"{sys.executable} -m pip install pymupdf")
    ff = shutil.which("ffmpeg")
    sw = platform.system() == "Darwin" and shutil.which("swift")
    add("Video encoder (flyover)", bool(ff or sw), False, "ffmpeg" if ff else "macOS swift (png2mp4.swift)" if sw else "none",
        "install ffmpeg (only needed for the optional flyover video)")
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    res = check()
    if a.json:
        print(json.dumps(res, indent=1))
    else:
        for r in res:
            tag = "OK     " if r["ok"] else ("MISSING" if r["required"] else "option ")
            print(f"{tag} {r['name']:<32} {r['detail']}")
            if not r["ok"] and r["fix"]:
                print(f"        -> {r['fix']}")
    missing = [r for r in res if r["required"] and not r["ok"]]
    print("\nready" if not missing else f"\n{len(missing)} required item(s) missing: fix them before modelling")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
