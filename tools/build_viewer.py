#!/usr/bin/env python3
"""Build preview/index.html (interactive assembly viewer) from out/parts.json.

Run after cad/rangerx.py:   .venv/bin/python tools/build_viewer.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "cad"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import massprops as MP  # noqa: E402
import meshes  # noqa: E402


def main():
    with open(os.path.join(ROOT, "out", "parts.json")) as f:
        data = json.load(f)
    mass = MP.compute(data)
    skip = ("keys_", "key_", "pins_", "cut_", "magnets", "cg_marks")
    hw = [m for m in meshes.extras(data["geo"]["layout"]) if not m["name"].startswith(skip)]
    for m in hw:                                   # carbon is structure, not electronics: always shown
        if m["name"] in ("spar", "boom", "stab_rod", "fin_rod"):
            m["material"] = "carbon"
    parts = [dict(p, name=p["name"].lstrip("_")) for p in data["parts"]]
    payload = dict(geo=data["geo"], mass=mass, parts=parts + hw)
    with open(os.path.join(ROOT, "tools", "assembly_template.html")) as f:
        html = f.read()
    html = html.replace("/*DATA*/null", json.dumps(payload, separators=(",", ":"), ensure_ascii=False))
    os.makedirs(os.path.join(ROOT, "preview"), exist_ok=True)
    with open(os.path.join(ROOT, "preview", "index.html"), "w") as f:
        f.write(html)
    print("preview/index.html  %.1f MB" % (len(html) / 1e6))


if __name__ == "__main__":
    main()
