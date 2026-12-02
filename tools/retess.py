#!/usr/bin/env python3
"""Re-mesh the viewer data in out/parts.json from the STEP files, with exact surface normals (see cad/tess.py),
without rebuilding the CAD.      .venv/bin/python tools/retess.py
"""
import glob
import json
import os
import sys

import cadquery as cq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "cad"))
import tess  # noqa: E402


def main():
    path = os.path.join(ROOT, "out", "parts.json")
    with open(path) as f:
        data = json.load(f)
    for p in data["parts"]:
        f = glob.glob(os.path.join(ROOT, "out", "step", "%s_%s.step" % (p["name"], p["material"])))
        if not f:
            continue                                   # view-only copies (mirrored horns) keep their old mesh
        shape = cq.importers.importStep(f[0]).val()
        pos, idx, nrm = tess.tessellate(shape)
        p.update(pos=pos, idx=idx, nrm=nrm)
        print("%-22s %7d triangles" % (p["name"], len(idx) // 3))
    with open(path, "w") as f:
        json.dump(data, f, separators=(",", ":"))


if __name__ == "__main__":
    main()
