"""Diagnose vase-mode layers: python cad/vasediag.py <step file> [s values...]
Sections at y = const (wing / stab, assembly coords) or z = const when the first argument after the file is 'z' (fin)."""
import sys
import cadquery as cq
from cadquery import Face, Vector
s = cq.importers.importStep(sys.argv[1]).val()
args = sys.argv[2:]
axis = "y"
if args and args[0] == "z":
    axis, args = "z", args[1:]
bb = s.BoundingBox()
c = bb.center
lo, n = (bb.ymin, bb.ylen) if axis == "y" else (bb.zmin, bb.zlen)
if axis == "y" and bb.ymax <= 0:
    lo = bb.ymin
vals = [float(v) for v in args] or [lo + 0.85 + k for k in range(int(n))]
for v in vals:
    o, nrm = (Vector(c.x, v, c.z), Vector(0, 1, 0)) if axis == "y" else (Vector(c.x, c.y, v), Vector(0, 0, 1))
    sec = Face.makePlane(1200, 1200, o, nrm).intersect(s)
    fs = sec.Faces()
    loops = sum(1 + len(f.innerWires()) for f in fs)
    if loops != 1 or args:
        desc = []
        for f in fs:
            b = f.BoundingBox()
            desc.append("F[x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f area %.1f]" % (b.xmin, b.xmax, b.ymin, b.ymax, b.zmin, b.zmax, f.Area()))
            for w in f.innerWires():
                wb = w.BoundingBox()
                desc.append("  hole[x %.1f..%.1f y %.1f..%.1f z %.1f..%.1f]" % (wb.xmin, wb.xmax, wb.ymin, wb.ymax, wb.zmin, wb.zmax))
        print("%s=%.2f loops=%d  %s" % (axis, v, loops, " ".join(desc)))
