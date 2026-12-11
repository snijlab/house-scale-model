#!/usr/bin/env python3
"""Minimal MCP client for SolidCraft: run tool calls against the running app, or a headless engine.

Use it when the SolidCraft MCP server is not connected in the agent session, and from the other scripts.

  python3 mcpcall.py TOOL '{json args}' [TOOL '{json args}' ...]
  python3 mcpcall.py --file calls.json        # a list of {"tool": ..., "args": {...}}
  SC_HEADLESS=1 python3 mcpcall.py ...        # a throwaway headless engine instead of the app

Each tool's text output is printed, followed by a line "----". Exit code 1 when a call returned an error.
A call may carry "save_image": "<path>" to write an image reply (a screenshot) to that file.

Settings (environment):
  SOLIDCRAFT_CLI     path to solidcraft-cli (default: on the PATH, else the macOS app bundle)
  SOLIDCRAFT_PORT    the app's control port (default 27878; start the app's control server in its settings,
                     or run `solidcraft --control 27878`)
  MAQUETTE_PROJECT   the project folder SolidCraft may read and write (default: the current folder)
"""
import base64, json, os, shutil, subprocess, sys

APP_CLI = "/Applications/SolidCraft.app/Contents/MacOS/solidcraft-cli"


def find_cli():
    cli = os.environ.get("SOLIDCRAFT_CLI") or shutil.which("solidcraft-cli") or (APP_CLI if os.path.exists(APP_CLI) else None)
    if not cli:
        sys.exit("solidcraft-cli not found. Install SolidCraft (https://solidcraft.io/; on macOS: "
                 "brew install --cask tangency-labs/tap/solidcraft) or set SOLIDCRAFT_CLI. "
                 "Run scripts/preflight.py for a full check.")
    return cli


def main():
    argv = sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print(__doc__); return 0
    if argv[0] == "--file":
        calls = json.load(open(argv[1]))
    else:
        calls = [{"tool": argv[i], "args": json.loads(argv[i + 1]) if i + 1 < len(argv) else {}}
                 for i in range(0, len(argv), 2)]
    project = os.path.abspath(os.environ.get("MAQUETTE_PROJECT", os.getcwd()))
    port = os.environ.get("SOLIDCRAFT_PORT", "27878")
    cmd = [find_cli(), "mcp"] + (["--headless"] if os.environ.get("SC_HEADLESS") else ["--connect", f"127.0.0.1:{port}"])
    cmd += ["--allow-path", project]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    nid = [0]

    def send(method, params, notify=False):
        msg = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notify:
            nid[0] += 1
            msg["id"] = nid[0]
        p.stdin.write(json.dumps(msg) + "\n"); p.stdin.flush()
        if notify:
            return None
        while True:
            line = p.stdout.readline()
            if not line:
                sys.exit("the SolidCraft MCP server closed. Is the app running with its control port open "
                         f"({port})? Or use SC_HEADLESS=1.")
            r = json.loads(line)
            if r.get("id") == nid[0]:
                return r

    send("initialize", {"protocolVersion": "2025-03-26", "capabilities": {},
                        "clientInfo": {"name": "mcpcall", "version": "1"}})
    send("notifications/initialized", {}, notify=True)
    rc = 0
    for c in calls:
        r = send("tools/call", {"name": c["tool"], "arguments": c.get("args", {})})
        res = r.get("result", r)
        if res.get("isError"):
            rc = 1
        for part in res.get("content", []):
            if part.get("type") == "text":
                print(part["text"])
            elif part.get("type") == "image" and c.get("save_image"):
                open(c["save_image"], "wb").write(base64.b64decode(part["data"]))
                print("image saved:", c["save_image"])
        if "error" in r:
            rc = 1
            print(json.dumps(r["error"]))
        print("----", flush=True)
    p.stdin.close(); p.wait(timeout=60)
    return rc


if __name__ == "__main__":
    sys.exit(main())
