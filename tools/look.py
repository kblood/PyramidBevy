#!/usr/bin/env python3
"""Lets the game play by itself, without window and sound: tools/look.py <name> <arguments of the program>

Pictures and log go to test-results/<name>/, and a contact sheet to test-results/<name>.jpg.
E = the program, T = seconds until it is stopped, COLS = pictures side by side. Runs before other programs, or its frame times
would tell how busy the computer is."""
import os, subprocess, sys
from pathlib import Path

root = Path(__file__).resolve().parent.parent
name, *args = sys.argv[1:]
out = root / "test-results" / name
out.mkdir(parents=True, exist_ok=True)
for old in out.glob("*.png"):
    old.unlink()
env = dict(os.environ, CARGO_MANIFEST_DIR=str(root), NO_COLOR="1")
program = os.environ.get("E", str(root / "target/release/HollowPyramid"))
flags = subprocess.HIGH_PRIORITY_CLASS if os.name == "nt" else 0
with open(out / "log.txt", "w") as log:
    try:
        end = subprocess.run([program, "--smoke", "--out", str(out), *args], env=env, stdout=log, stderr=log, creationflags=flags, timeout=float(os.environ.get("T", 100))).returncode
    except subprocess.TimeoutExpired:
        end = "stopped"
print(f"{name}: exit {end}")
lines = [l.rstrip()[:240] for l in open(out / "log.txt", encoding="utf8", errors="replace") if " INFO" not in l and "ShadowLodOrigin" not in l]
print("\n".join(lines[-int(os.environ.get("TAIL", 40)):]))
pictures = sorted(out.glob("*.png"))
if pictures:
    from PIL import Image
    cols = int(os.environ.get("COLS", 2 if len(pictures) < 5 else 3))
    w, h = (960, 540) if cols < 3 else (640, 360)
    sheet = Image.new("RGB", (w * cols, h * ((len(pictures) + cols - 1) // cols)))
    for i, p in enumerate(pictures):
        sheet.paste(Image.open(p).convert("RGB").resize((w, h)), (i % cols * w, i // cols * h))
    sheet.save(root / "test-results" / f"{name}.jpg", quality=88)
    print(len(pictures), "pictures")
