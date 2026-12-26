#!/usr/bin/env python3
"""Runs every demo in this folder on the pinned google-adk and writes OUTPUT.md (the run log). No API key and no network calls: _scripted.py stands in for the model.

    python3 run_all.py        # needs uv: https://docs.astral.sh/uv/
"""
import platform
import subprocess
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
ADK = "2.11.0"
cmd = ["uv", "run", "--python", "3.12", "--with", f"google-adk=={ADK}", "python"]
ver = subprocess.run(cmd + ["-c", "import sys, google.adk as a, google.genai as g; print(sys.version.split()[0], a.__version__, g.__version__)"],
                     cwd=HERE, capture_output=True, text=True, check=True).stdout.split()
out = [f"# Run log: the real output of every demo\n",
       f"Run {date.today()} on Python {ver[0]}, google-adk {ver[1]}, google-genai {ver[2]} ({platform.system()} {platform.machine()}).",
       "No model is called anywhere: `_scripted.py` is a real `BaseLlm` subclass that replays scripted turns, so the",
       "Runner, events, sessions, state, tools, callbacks and workflow agents are all real ADK. Timings in `04` vary by a",
       "few hundredths of a second between runs; the order and the overlap do not.\n",
       f"Re-run: `python3 run_all.py` (uses `uv run --with google-adk=={ADK}`).\n"]
for f in sorted(HERE.glob("[0-9][0-9]_*.py")):
    r = subprocess.run(cmd + [f.name], cwd=HERE, capture_output=True, text=True)
    text = (r.stdout + ("" if r.returncode == 0 else "\n" + r.stderr)).rstrip()
    out += [f"## {f.name}\n", "```text", text, "```\n"]
    print(f"{f.name}: exit {r.returncode}")
(HERE / "OUTPUT.md").write_text("\n".join(out) + "\n", encoding="utf-8")
print("wrote OUTPUT.md")
