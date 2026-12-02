"""Viewer meshes with exact surface normals.

The browser previews shade every triangle corner with a normal.  Averaging the normals of neighbouring triangles (the
old way) gives patchy, blotchy shading where the mesh has long thin triangles - on the curved pod skin and on the wing
next to its 0.12 mm rib slits - although the CAD surface is smooth.  Here every mesh node gets the normal of the true
surface at that point, computed by OpenCascade, so the preview shows the surface as it really is.
"""
from OCP.BRep import BRep_Tool
from OCP.BRepLib import BRepLib_ToolTriangulatedShape
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.TopAbs import TopAbs_FACE, TopAbs_REVERSED
from OCP.TopExp import TopExp_Explorer
from OCP.TopLoc import TopLoc_Location
from OCP.TopoDS import TopoDS


def tessellate(shape, lin=0.05, ang=0.15):
    """returns (pos, idx, nrm) as flat lists; pos rounded to 0.01 mm, normals to 0.001."""
    s = shape.wrapped if hasattr(shape, "wrapped") else shape
    BRepMesh_IncrementalMesh(s, lin, False, ang, True)
    pos, nrm, idx = [], [], []
    exp = TopExp_Explorer(s, TopAbs_FACE)
    while exp.More():
        face = TopoDS.Face_s(exp.Current())
        exp.Next()
        loc = TopLoc_Location()
        tri = BRep_Tool.Triangulation_s(face, loc)
        if tri is None:
            continue
        if not tri.HasNormals():
            BRepLib_ToolTriangulatedShape.ComputeNormals_s(face, tri)
        trsf = loc.Transformation()
        flip = face.Orientation() == TopAbs_REVERSED
        base = len(pos) // 3
        for i in range(1, tri.NbNodes() + 1):
            p = tri.Node(i).Transformed(trsf)
            n = tri.Normal(i).Transformed(trsf)
            sg = -1.0 if flip else 1.0
            pos += [round(p.X(), 2), round(p.Y(), 2), round(p.Z(), 2)]
            nrm += [round(sg * n.X(), 3), round(sg * n.Y(), 3), round(sg * n.Z(), 3)]
        for i in range(1, tri.NbTriangles() + 1):
            a, b, c = tri.Triangle(i).Get()
            if flip:
                b, c = c, b
            idx += [base + a - 1, base + b - 1, base + c - 1]
    return pos, idx, nrm
