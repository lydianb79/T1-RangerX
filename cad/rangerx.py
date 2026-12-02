#!/usr/bin/env python3
"""RangerX 730 - CAD build (CadQuery).  A 3D-printable 730 mm twin-motor FPV plane in the T1 class.

Run from the project root:   .venv/bin/python cad/rangerx.py
Outputs:  out/step/*.step        parts in assembly position + RangerX_assembly.step
          out/stl/<material>/    parts in PRINT orientation (bed face on z = 0)
          out/parts.json         tessellated assembly for the 3D viewers + report data

Wing panels, stabiliser halves and the fin are designed for SPIRAL VASE MODE: every internal feature (ribs,
spar tube, key slots) is connected to the outside by a 0.12 mm slit, so each layer is one closed line.
Quick loops:  RX_ONLY=wing|tail|body|small  builds one group and runs its checks.
"""
import json
import math
import os
import sys
from math import sin, cos, radians, pi, sqrt

import cadquery as cq
from cadquery import Vector, Edge, Wire, Solid, Face

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom as G  # noqa: E402
import tess as T  # noqa: E402
from params import *  # noqa: E402,F401,F403

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "out")
WHITE, ORANGE, GREY, BLACK = (0.94, 0.95, 0.96), (0.98, 0.45, 0.10), (0.62, 0.66, 0.72), (0.12, 0.13, 0.15)
RED, BLUE = (0.85, 0.2, 0.18), (0.20, 0.45, 0.85)
VASE = "LW-PLA-VASE"
W, ST, FN = G.WING, G.STAB, G.FIN
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)


# ---------------------------------------------------------------- helpers
def V(p):
    return p if isinstance(p, Vector) else Vector(*p)


def box(x0, x1, y0, y1, z0, z1):
    x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
    return Solid.makeBox(x1 - x0, y1 - y0, z1 - z0, Vector(x0, y0, z0))


def cyl(p0, p1, r):
    d = V(p1) - V(p0)
    return Solid.makeCylinder(r, d.Length, V(p0), d)


def cone(p0, p1, r0, r1=0.0):
    d = V(p1) - V(p0)
    return Solid.makeCone(r0, r1, d.Length, V(p0), d)


def prism(pts, z0=-90.0, z1=160.0):
    """polygon in the x-y plane extruded along z."""
    return cq.Workplane("XY").polyline(pts).close().extrude(z1 - z0).translate((0, 0, z0)).val()


def prism_xz(pts, y0, y1):
    """polygon in the x-z plane extruded along y."""
    v = [Vector(x, y0, z) for x, z in pts]
    f = Face.makeFromWires(Wire.makePolygon(v, close=True))
    return Solid.extrudeLinear(f, Vector(0, y1 - y0, 0))


def prism_yz(pts, x0, x1):
    """polygon in the y-z plane extruded along x."""
    v = [Vector(x0, y, z) for y, z in pts]
    f = Face.makeFromWires(Wire.makePolygon(v, close=True))
    return Solid.extrudeLinear(f, Vector(x1 - x0, 0, 0))


def plate(pts, thick):
    """thin solid: planar 3D polygon extruded +-thick/2 along its normal."""
    v = [V(p) for p in pts]
    n = (v[1] - v[0]).cross(v[2] - v[1]).normalized()
    w = Wire.makePolygon([p - n * (thick / 2) for p in v], close=True)
    return Solid.extrudeLinear(Face.makeFromWires(w), n * thick)


def cut_all(body, cutters):
    for c in cutters:
        body = body.cut(c)
    return body


def fuse_all(shapes):
    s = shapes[0]
    for o in shapes[1:]:
        s = s.fuse(o)
    return s.clean()


def biggest(shape):
    sols = shape.Solids()
    return max(sols, key=lambda s: s.Volume()) if sols else shape


def mirror_y(s):
    return s.mirror("XZ")


def up(s, dz):
    return s.translate(Vector(0, 0, dz))


def sec_wire(S, s, flip=False, **kw):
    pts = [Vector(p[0], -p[1] if flip else p[1], p[2]) for p in S.section(s, **kw)]
    return Wire.assembleEdges([Edge.makeSpline(pts), Edge.makeLine(pts[-1], pts[0])])


def loft(S, stations, ruled=True):
    """Ruled loft between sections: the taper is linear, so two sections describe the surface exactly and every
    part cut from it (panels, stubs, root ribs, nacelle saddles) matches to the micron."""
    s = Solid.makeLoft([sec_wire(S, a) for a in stations], ruled)
    assert s.isValid() and s.Volume() > 0
    return s


def clip_loft(S, stations, off, xc0, xc1, n=16, flip=False):
    """surface-shaped block: both skins moved inward by off, between chord fractions xc0 and xc1."""
    fr = [xc0 + (xc1 - xc0) * k / n for k in range(n + 1)]
    wires = []
    sg = -1 if flip else 1
    for a in stations:
        upp = [Vector(x, sg * a, z) for x, z in (S.local(a, xc, 1, off) for xc in reversed(fr))]
        low = [Vector(x, sg * a, z) for x, z in (S.local(a, xc, -1, off) for xc in fr)]
        wires.append(Wire.assembleEdges([Edge.makeSpline(upp), Edge.makeLine(upp[-1], low[0]), Edge.makeSpline(low), Edge.makeLine(low[-1], upp[0])]))
    s = Solid.makeLoft(wires, True)
    assert s.isValid()
    return s


def halfspace(origin, h, n, length):
    """big block on the +n side of the plane through origin containing h."""
    pl = cq.Plane(origin=origin, xDir=h, normal=n)
    return cq.Workplane(pl).center(length / 2, 0).rect(length + 160, 300).extrude(260).val()


def slot(c, d, wide, thin, half, Wd, T, anchor, slit=True, dn=None):
    """Slot for a key / bar centred on joint point c.  d = insertion (and print-up) direction.
    The slot grows at 45 deg from where its slit meets it, so in vase mode every new layer is supported.
    anchor 'end': slit joins the -wide end (upright key).  anchor 'mid': slit joins the middle (flat key).
    Returns [slot, slit] (slit = thin plate from the slot out through the -wide / -thin side)."""
    c, d, wide, thin = V(c), V(d).normalized(), V(wide).normalized(), V(thin).normalized()
    if anchor == "end":
        prof = [(-half - Wd, -Wd / 2), (-half, Wd / 2), (half, Wd / 2), (half, -Wd / 2)]
        s0, dn, lead = c + wide * (-Wd / 2), wide * -1, Wd
    else:
        prof = [(-half - Wd / 2, 0), (-half, Wd / 2), (half, Wd / 2), (half, -Wd / 2), (-half, -Wd / 2)]
        s0, dn, lead = c, (V(dn) if dn is not None else thin * -1), Wd / 2
    out = [plate([c + d * a + wide * b for a, b in prof], T)]
    if slit:
        pa, pb = s0 - d * (half + lead + 2.0), s0 + d * half      # the slit starts before the slot does
        out.append(plate([pa, pb, pb + dn * 30, pa + dn * 30], SLIT))
    return out


def key_slot(c, d, wide, thin, anchor, slit=True, dn=None):
    return slot(c, d, wide, thin, KEY["l"] / 2 + 0.4, KEY["w"] + KEY["fit"], KEY["t"] + KEY["fit"], anchor, slit, dn)


def key_box(c, axis, wide):
    """plain pocket for half a joint key in a normally printed part.  axis: 'x' | 'y' | 'z' = insertion direction,
    wide: the axis the 8 mm side lies along."""
    h, w, t = KEY["l"] / 2 + 0.4, (KEY["w"] + KEY["fit"]) / 2, (KEY["t"] + KEY["fit"]) / 2
    ext = {a: t for a in "xyz"}
    ext[axis], ext[wide] = h, w
    return box(c[0] - ext["x"], c[0] + ext["x"], c[1] - ext["y"], c[1] + ext["y"], c[2] - ext["z"], c[2] + ext["z"])


def hinge_frame(S, s0, s1, hx):
    p0 = Vector(hx(s0), s0, S.surf(s0, hx(s0), 1))
    p1 = Vector(hx(s1), s1, S.surf(s1, hx(s1), 1))
    h = (p1 - p0).normalized()
    nv = Vector(h.y, -h.x, 0).normalized()          # horizontal, pointing aft
    w = h.cross(nv).normalized()
    if w.z < 0:
        w = w * -1
    return p0, p1, h, nv, w


def rib_slits(S, under, s_lo, s_hi, x_front, x_rear, clear, s_ref, fams):
    """diagonal ribs: slits from the underside up to the top skin, clipped to the planform and kept clear of every
    feature that has its own slit (two slits meeting the same hole would cut the material between them loose)."""
    ys = [s_lo + (s_hi - s_lo) * k / 24 for k in range(25)]
    planform = prism([(x_front(y), y) for y in ys] + [(x_rear(y), y) for y in reversed(ys)])
    zone = cut_all(under.intersect(planform), clear)
    out = []
    for fam in fams:
        c = fam["c0"]
        while c <= fam["c1"]:
            xa, xb = c + fam["slope"] * (s_lo - s_ref), c + fam["slope"] * (s_hi - s_ref)
            s = plate([(xa, s_lo, -90), (xb, s_hi, -90), (xb, s_hi, 160), (xa, s_lo, 160)], SLIT).intersect(zone)
            if s.Volume() > 0.5:
                out.append(s)
            c += fam["step"]
    return out


def hinge_groove(S, under, s0, s1, hx, s_cut0, s_cut1):
    """V-groove from below along the hinge line; the top skin stays and is cut through after printing."""
    p0, p1, h, nv, w = hinge_frame(S, s0, s1, hx)
    beta = radians(32)
    nt = (nv * cos(beta) + w * sin(beta)).normalized()
    apex = p0 + w * 0.5
    span = (p1 - p0).Length
    wedge = halfspace(apex, h, nv, span).cut(halfspace(apex, h, nt, span))
    return wedge.intersect(under).intersect(box(-50, 900, s_cut0, s_cut1, -90, 160))


# clip-on pin horn (two parts, like the usual moulded micro horns): a horn with base plate, arm and a toothed stem
# that goes through the control surface, and a backplate with an I-shaped slot that snaps onto the stem from the other
# side.  Positions are relative to the hinge line (x) and the control surface underside (z, pointing away from it).
HORN = dict(base=(4.0, 16.0), base_w=9.0, base_t=1.5,      # base plate: x range behind the hinge line, width, thickness
            stem_x=10.0, stem=(4.0, 2.0), stem_l=13.0,      # stem: centre behind the hinge, section (chord x span), length
            tooth=0.35, pitch=1.4,                          # saw teeth on both narrow sides of the stem
            arm_t=1.6, arm_h=21.0, holes=(9.0, 12.0, 15.0, 18.0), hole_d=1.4)   # arm with four pushrod holes
BACKPLATE = dict(a=10.0, b=9.0, t=1.5)


def horn_pocket(S, raw, hx, s):
    """guide pocket for the horn stem: from below up to just under the top skin, pointed at its start so it prints in
    vase mode.  A through hole cannot be printed in vase mode: open the top skin over it with a knife tip."""
    xc = hx + HORN["stem_x"]
    a, b = HORN["stem"][0] / 2 + 0.25, HORN["stem"][1] / 2 + 0.2
    pts = [(xc - a, s - b), (xc, s - b - a), (xc + a, s - b), (xc + a, s + b), (xc - a, s + b)]
    zb = min(S.surf(s, xc - a, -1), S.surf(s, xc + a, -1))
    return prism(pts, zb - 5, zb + 40).intersect(up(raw, -0.85))


def build_horn(S, hx, s):
    """clip-on horn in place under a control surface (base plate on the underside, stem up through the surface)."""
    h = HORN
    xs = hx + h["stem_x"]
    zb = min(S.surf(s, hx + h["base"][0], -1), S.surf(s, hx + h["base"][1], -1)) - 0.05
    bw = h["base_w"] / 2
    base = box(hx + h["base"][0], hx + h["base"][1], s - bw, s + bw, zb - h["base_t"], zb)
    base = cq.Workplane(obj=base).edges("|Z").fillet(1.5).val()
    t = h["arm_t"] / 2
    arm_pts = [(h["base"][0], 0.0), (h["base"][1], 0.0), (h["base"][1] - 3.0, -h["arm_h"] + 4.0), (2.6, -h["arm_h"]),
               (-2.6, -h["arm_h"]), (-2.6, -h["holes"][0] + 2.4)]
    arm = prism_xz([(hx + a, zb - h["base_t"] + 0.01 + b) for a, b in arm_pts], s - t, s + t)
    for d in h["holes"]:                                  # holes vertically below the hinge line
        arm = arm.cut(cyl((hx, s - 3, zb - d), (hx, s + 3, zb - d), h["hole_d"] / 2))
    sx, sy = h["stem"][0] / 2, h["stem"][1] / 2
    stem = box(xs - sx, xs + sx, s - sy, s + sy, zb - 0.5, zb + h["stem_l"])
    tooth = []
    z = zb + 3.0
    while z < zb + h["stem_l"] - 1.0:                     # saw teeth: flat face down, so the backplate slides on but not off
        for sg in (-1, 1):
            x0 = xs + sg * sx
            tooth.append(prism_xz([(x0, z), (x0 + sg * h["tooth"], z), (x0, z + h["pitch"] * 0.85)], s - sy, s + sy))
        z += h["pitch"]
    stem = stem.fuse(prism_xz([(xs - sx, zb + h["stem_l"]), (xs + sx, zb + h["stem_l"]), (xs, zb + h["stem_l"] + 2.0)], s - sy, s + sy))
    return fuse_all([base, arm, stem] + tooth)


def build_backplate():
    """snaps onto the horn stem from the top of the control surface (flat, I-shaped slot with flexible ends)."""
    b = BACKPLATE
    p = cq.Workplane("XY").box(b["a"], b["b"], b["t"]).edges("|Z").fillet(1.5).val()
    sx, sy = HORN["stem"][0] / 2, HORN["stem"][1] / 2
    p = p.cut(box(-sx - 0.05, sx + 0.05, -sy - 0.1, sy + 0.1, -5, 5))                 # the stem itself
    for sg in (-1, 1):                                    # I ends: thin lips that flex over the teeth and catch them
        p = p.cut(box(sg * (sx + 0.9), sg * (sx + 1.6), -sy - 1.6, sy + 1.6, -5, 5))
    return p.clean()


def tip_cap(S, s_tip, depth, x_rear, xc1):
    """rounded tip for the fixed part of a surface, with a plug that drops into the open end of the vase part."""
    ds = [depth * f for f in (0, 0.27, 0.53, 0.73, 0.9, 1.0)]
    wires = []
    for d in ds:
        f = sqrt(1 - (d / (depth + 1.2)) ** 2)
        wires.append(sec_wire(S, s_tip, scale=f, shift=(1 - f) * 0.2 * S.chord(s_tip), at=s_tip + d))
    cap = Solid.makeLoft(wires)
    assert cap.isValid()
    cap = cap.intersect(box(-50, x_rear, s_tip - 1, s_tip + depth + 1, -90, 200))
    plug = clip_loft(S, [s_tip - TIP_PLUG + 0.3, s_tip + 0.2], 0.95, 0.06, xc1)
    return cap.fuse(plug).clean()


def tip_section(S, stations, anchor, xc1, flip=False):
    """Full-chord tip section (fixed, no control surface): stations = [(s, chord factor)], the first one is the
    joint.  anchor 0.75 keeps the trailing edge in place (the leading edge curves back), 0.25 shrinks about mid chord.
    A plug at the joint drops into the open end of the vase panel, ahead of its hinge line."""
    # flip=True builds the left-hand part directly: a mirrored copy of this loft does not survive a STEP round trip
    wires = [sec_wire(S, a, flip=flip, scale=f, shift=anchor * S.chord(a) * (1 - f)) for a, f in stations]
    tip = Solid.makeLoft(wires, True)          # ruled: a smooth loft overshoots and flares where the chord factor changes fast
    assert tip.isValid() and tip.Volume() > 0
    s0 = stations[0][0]
    plug = clip_loft(S, [s0 - TIP_PLUG + 0.3, s0 + 0.2], 0.95, 0.06, xc1, flip=flip)
    return tip.fuse(plug).clean()


def to_world_fin(s):
    """canonical (x, s, zl) -> world (x, -zl, s): the fin stands on the tail, its 'top' skin faces left."""
    return s.rotate(Vector(0, 0, 0), Vector(1, 0, 0), 90)


# ---------------------------------------------------------------- derived layout numbers
def layout():
    L = {}
    sx, sz = SPAR["x"], SPAR["z"]
    L["spar_wall"] = min(min(sz - SPAR["d"] / 2 - W.surf(y, sx, -1), W.surf(y, sx, 1) - sz - SPAR["d"] / 2) for y in range(0, int(SPAR["half"]) + 1, 10))
    L["lock_z"] = round(W.zmid(G.Y_STUB, LOCK["x"]), 1)
    L["lock_wall"] = W.thick(G.Y_STUB, LOCK["x"]) / 2 - LOCK["t"] - 0.2
    L["wire_z0"] = W.surf(G.Y_STUB, WIRE["x"], -1) - 0.3
    xs, ys = (W_SERVO["x0"], W_SERVO["x0"] + SERVO["ears"]), (W_SERVO["y0"], W_SERVO["y0"] + SERVO["h"] + SERVO["arm"])
    L["ail_servo_room"] = min(W.thick(y, x) for x in xs for y in ys) - 1.0
    L["stab_rod_wall"] = min(ST.thick(s, STAB_ROD["x"]) for s in (G.Y_SSTUB, STAB_ROD["half"])) / 2 - STAB_ROD["d"] / 2
    xs, ys = (S_SERVO["x0"], S_SERVO["x0"] + SERVO["ears"]), (S_SERVO["y0"], S_SERVO["y0"] + SERVO["h"] + SERVO["arm"])
    L["elev_servo_proud"] = SERVO["t"] - (min(ST.thick(y, x) for x in xs for y in ys) - 1.0)
    L["fin_rod_wall"] = min(FN.thick(s, FIN_ROD["x"]) for s in (G.Z_FSTUB, FIN_ROD["z1"])) / 2 - FIN_ROD["d"] / 2
    L["joiner_wall"] = min(ST.thick(s, x) for x in (JOINER["x0"], JOINER["x1"]) for s in (G.Y_SSTUB, G.Y_SSTUB + JOINER["reach"])) / 2 - JOINER["t"] / 2 - 0.15
    L["nac_z"] = W.local(NAC["y"], 0, 1)[1] - NAC["drop"]
    L["nac_le"] = W.le(NAC["y"])
    L["motor_face_x"] = L["nac_le"] - NAC["ahead"] - MOTOR_PLATE["t"]
    L["prop_gap"] = NAC["y"] - PROP_D / 2 - G.HW
    L["bat_room_under_spar"] = sz - SPAR["d"] / 2 - BAY_FLOOR - BAT_PLATE["t"]
    return L


L = layout()
assert L["spar_wall"] > 2.0 and L["lock_wall"] > 1.5 and L["ail_servo_room"] >= SERVO["t"], L
assert L["stab_rod_wall"] > 1.5 and L["fin_rod_wall"] > 1.2 and L["joiner_wall"] > 0.8 and L["prop_gap"] > 8 and L["elev_servo_proud"] < 2.9, L


def spar_hole(y0, y1):
    return cyl((SPAR["x"], y0, SPAR["z"]), (SPAR["x"], y1, SPAR["z"]), (SPAR["d"] + FIT) / 2)


def lock_slot(sign):
    z = L["lock_z"]
    y0, y1 = sorted((sign * 21.0, sign * (G.Y_STUB + 0.1)))
    return box(LOCK["x"] - LOCK["w"] / 2 - 0.3, LOCK["x"] + LOCK["w"] / 2 + 0.3, y0, y1, z - LOCK["t"] - 0.2, z + LOCK["t"] + 0.2)


def wire_window(sign, open_bottom=False, y0=21.0, y1=None):
    y1 = G.Y_STUB + 0.1 if y1 is None else y1
    a, b = sorted((sign * y0, sign * y1))
    z0 = L["wire_z0"]
    return box(WIRE["x"] - WIRE["w"] / 2 - 0.5, WIRE["x"] + WIRE["w"] / 2 + 0.5, a, b, z0 - (30 if open_bottom else 0), z0 + WIRE["d"] + 0.8)


BAY_PROFILE = [(-BAY_W + BAY_CH, BAY_FLOOR), (BAY_W - BAY_CH, BAY_FLOOR), (BAY_W, BAY_FLOOR + BAY_CH), (BAY_W, LIP["z"]), (LIP["w"], LIP["z"]), (LIP["w"], 45),
               (-LIP["w"], 45), (-LIP["w"], LIP["z"]), (-BAY_W, LIP["z"]), (-BAY_W, BAY_FLOOR + BAY_CH)]


def u_frame(x0, x1, top=18.0, gap=0.2, wall=1.6):
    """U-shaped PLA sleeve that fits inside the bay: aligns and doubles a fuselage joint."""
    a, b, f = BAY_W - gap, BAY_W - gap - wall, bay_floor_at(x0, x1, BAY_W - BAY_CH) + gap   # the floor rises with the hull
    k = BAY_CH - gap * 0.4
    pts = [(-a + k, f), (a - k, f), (a, f + k), (a, top), (b, top), (b, f + k + wall * 0.41), (b - k + wall * 0.59, f + wall),
           (-(b - k + wall * 0.59), f + wall), (-b, f + k + wall * 0.41), (-b, top), (-a, top), (-a, f + k)]
    return prism_yz(pts, x0, x1)


# ---------------------------------------------------------------- fuselage
def closed_spline(pts):
    """closed section as two open splines (a periodic spline loft does not survive a STEP round trip)."""
    h = len(pts) // 2
    return Wire.assembleEdges([Edge.makeSpline(pts[:h + 1]), Edge.makeSpline(pts[h:] + pts[:1])])


def fus_loft(off=0.0):
    # nose stations: 0 / 1.5 mm make the smooth loft overshoot at the face round-off, 0 / 2 / 5 ... is valid
    xs = [G.X_FACE + d for d in (0, 2, 5, 9, 14, 20, 30, 45, 60)] + \
         [100, 115, 130, 145, 160, 175, 200, 215, 230, 245, 265, 278, 285, 292, 300, 312, 325, 338, 350, 362, G.X_END]
    if off > 0:
        # inner (offset) lofts are only needed behind the nose (from X_NOSE - 15 on); they start and end inside the pod
        # so that no end cap is shared, and they skip the steep round-off of the face, where a smooth offset loft
        # overshoots the outer skin and the boolean shells come out invalid
        xs = [G.X_NOSE - 15.0] + [x for x in xs if G.X_NOSE - 15.0 < x < G.X_END] + [G.X_END - 0.3]
    s = Solid.makeLoft([fus_wire(x, off) for x in xs])
    assert s.isValid() and s.Volume() > 0
    return s


def fus_wire(x, off=0.0):
    """pod section: upper body and lower tub as two splines, joined by the two short ledges that form the crease."""
    u, lo = ([Vector(x, y, z) for y, z in part] for part in G.f_parts(x, off=off))
    return Wire.assembleEdges([Edge.makeSpline(u), Edge.makeLine(u[-1], lo[0]), Edge.makeSpline(lo), Edge.makeLine(lo[-1], u[0])])


def side_tongues(x0, x1):
    """two flat PLA-free tongues on the rear of the nose that slide along the bay side walls and centre it."""
    yw = min(BAY_W, G.f_halfwidth_at(G.X_NOSE, 11.0) - 3.0, G.f_halfwidth_at(G.X_NOSE, -8.0) - 3.0)
    t = [box(x0, x1, sy * (yw - 0.25), sy * (yw - 1.85), -8, 11) for sy in (-1, 1)]
    return t[0].fuse(t[1])


def build_body():
    raw_f = fus_loft()
    wing_stub = loft(W, [-G.Y_STUB, G.Y_STUB])
    raw = fuse_all([raw_f, wing_stub])

    # hatches: the domed top of the pod itself, as on the original.  Each is a single-skin shell with a thicker rim,
    # an end plate at the deck bridge (magnets) and a thin tongue at the other end that slides under the fixed skin.
    g, h = LID_GAP, HATCH
    m = LID_MAG
    top = box(0, 400, -80, 80, DECK_Z + 0.15, 90)
    lofts = {}

    def split_z(x):
        """parting line of the front hatch: the crease, rising at 45 deg to the deck bridge before the hoop."""
        return DECK_Z

    def above(gap, x0=G.X_NOSE - 12, x1=LID_SPLIT + 2):
        """everything above the parting line (+ gap) between x0 and x1."""
        xs = [x0 + (x1 - x0) * k / 60 for k in range(61)]
        return prism_xz([(x, split_z(x) + gap) for x in xs] + [(x1, 90), (x0, 90)], -80, 80)

    def band(lo, hi, x0=G.X_NOSE - 12, x1=LID_SPLIT + 2):
        """slab between parting line + lo and parting line + hi (one polygon, no boolean)."""
        xs = [x0 + (x1 - x0) * k / 60 for k in range(61)]
        return prism_xz([(x, split_z(x) + lo) for x in xs] + [(x, split_z(x) + hi) for x in reversed(xs)], -80, 80)

    def inset_loft(d):
        if d not in lofts:
            lofts[d] = fus_loft(d)
        return lofts[d]

    def hatch(xa, xb, plate_at_xb, tongue_under, region=None, rim_band=None):
        """xa..xb: skin range.  The end plate is at xb (plate_at_xb) or xa; the tongue sticks out at the other end,
        inset by tongue_under (thickness of the fixed skin it slides under + clearance)."""
        region = top if region is None else region
        rim_band = box(0, 400, -80, 80, DECK_Z + 0.15, DECK_Z + 0.15 + h["rim_h"]) if rim_band is None else rim_band
        shell = raw_f.cut(inset_loft(h["t"])).intersect(region).intersect(box(xa, xb, -80, 80, -80, 90))
        rim = raw_f.cut(inset_loft(h["rim"])).intersect(rim_band).intersect(box(xa, xb, -80, 80, -80, 90))
        xp = (xb - h["plate"], xb) if plate_at_xb else (xa, xa + h["plate"])
        plate = raw_f.intersect(top).intersect(box(xp[0], xp[1], -80, 80, 0, 90))
        pad_x = (xb - 7.6, xb) if plate_at_xb else (xa, xa + 7.6)
        pad = raw_f.intersect(box(pad_x[0], pad_x[1], -m["y"] - 5, m["y"] + 5, DECK_Z + 0.15, DECK_Z + 0.15 + m["t"] + 1.4))
        xt = (xa - h["tongue"], xa) if plate_at_xb else (xb, xb + h["tongue"])
        tongue = inset_loft(tongue_under).cut(inset_loft(tongue_under + h["t"])).intersect(region).intersect(box(xt[0], xt[1], -80, 80, -80, 90))
        xs_ = (xa, xa + 1.2) if plate_at_xb else (xb - 1.2, xb)                              # step ring joining skin and tongue
        step = raw_f.cut(inset_loft(tongue_under + h["t"])).intersect(region).intersect(box(xs_[0], xs_[1], -80, 80, -80, 90))
        part = fuse_all([shell, rim, plate, pad, tongue, step])
        mx = m["x1"] if plate_at_xb else m["x2"]
        for sy in (-1, 1):
            part = part.cut(cyl((mx, sy * m["y"], DECK_Z), (mx, sy * m["y"], DECK_Z + 0.15 + m["t"] + 0.2), m["d"] / 2 + 0.1))
        return part

    x_hood = G.X_NOSE + h["hood"]                        # the nose carries a short fixed hood over the front of the bay
    front_region = above(0.15)
    lid1 = hatch(x_hood + g, LID_SPLIT - g / 2, True, 1.0 + 0.2, front_region, band(0.15, 0.15 + h["rim_h"]))
    hd = HANDLE                                          # carry handle: two slots with pads under the skin
    for xh in (hd["x0"], hd["x1"]):
        zs = G.f_zt(xh)
        lid1 = lid1.fuse(box(xh - 5.5, xh + 5.5, -6.5, 6.5, zs - 4.0, zs).intersect(raw_f))
        lid1 = lid1.cut(box(xh - hd["t"] / 2 - 0.15, xh + hd["t"] / 2 + 0.15, -hd["w"] / 2 - 0.15, hd["w"] / 2 + 0.15, zs - 3.0, zs + 5))
    lid2 = hatch(LID_SPLIT + g / 2, G.X_F34 - g, False, SKIN_T + 0.2)
    for vy in (-9.0, 0.0, 9.0):                          # warm air leaves through three slots in the rear hatch
        lid2 = lid2.cut(box(250, 282, vy - 1.3, vy + 1.3, DECK_Z + 2, 90))

    cut = []
    # bay inside the frames: a 3.5 mm shell is kept (the floor follows the hull); the opening under the hatches leaves
    # a rim that follows the hull (the gunwale)
    lower = prism_yz(BAY_PROFILE[:4] + [(BAY_W, 45), (-BAY_W, 45)] + BAY_PROFILE[-2:], G.X_NOSE, BAY_X1)
    for t in ((0, 0, 3.5), (0, 3.0, 0), (0, -3.0, 0)):                           # floor and both side walls
        lower = lower.intersect(raw_f.translate(Vector(*t)))
    lower = lower.intersect(box(0, 400, -80, 80, -80, LIP["z"]))
    opening = inset_loft(LIP["rim"]).intersect(box(G.X_NOSE, BAY_X1, -LIP["w"], LIP["w"], LIP["z"] - 1, 90))
    hoop = box(HOOP["x0"], HOOP["x1"], -80, 80, HOOP["z"], DECK_Z)
    cut += [lower.cut(hoop), opening.cut(hoop)]
    cut.append(front_region.intersect(box(G.X_NOSE, LID_SPLIT, -80, 80, -80, 90)))          # front hatch: upper shell
    cut.append(box(LID_SPLIT, G.X_F34, -80, 80, DECK_Z, 90))                                 # rear hatch: above the deck
    for sy in (-1, 1):
        for mx in (m["x1"], m["x2"]):                                             # magnets in the deck bridge
            cut.append(cyl((mx, sy * m["y"], DECK_Z - m["t"] - 0.2), (mx, sy * m["y"], DECK_Z + 1), m["d"] / 2 + 0.1))
    v = VENTS                                                                     # flush grille panel on top of the nose
    cut.append(box(v["x0"], v["x1"], -15.0, 15.0, -80, 90).cut(up(raw_f, -v["depth"])))
    for vy in v["ys"]:
        cut.append(box(v["x0"] + 3, v["x1"] - 3, vy - v["w"] / 2, vy + v["w"] / 2, CAM["z"] + 12, 90))
    # camera: recessed "mouth" in the blunt nose face, pocket for a 19 / 20 mm camera, cable funnel into the bay
    cz = CAM["z"]
    # round lens opening in the egg nose, the square camera pocket starts behind it
    xf = G.X_FACE
    cut.append(box(xf - 1, xf + 3.0, -15.0, 15.0, cz - 17.0, cz + 17.0))                     # recessed window in the face
    cut.append(cyl((xf - 1, 0, cz), (xf + CAM_X0 + 0.5, 0, cz), CAM["lens"] / 2).fuse(cone((xf + CAM_X0 + 0.5, 0, cz), (xf + CAM_X0 + 0.5 + CAM["lens"] / 2, 0, cz), CAM["lens"] / 2)))
    cut.append(box(xf + CAM_X0, xf + CAM["d"], -CAM["w"] / 2, CAM["w"] / 2, cz - CAM["h"] / 2, cz + CAM["h"] / 2))
    r0 = Wire.makePolygon([Vector(xf + CAM["d"] - 0.5, y, cz + z) for y, z in ((-8, -8), (8, -8), (8, 12), (-8, 12))], close=True)
    zf = G.f_zb(G.X_NOSE) + 4.5
    r1 = Wire.makePolygon([Vector(G.X_NOSE + 0.5, y, z) for y, z in ((-25, zf), (25, zf), (25, LIP["z"] - 1), (-25, LIP["z"] - 1))], close=True)
    cut.append(Solid.makeLoft([r0, r1], True))
    for sy in (-1, 1):
        cut.append(cyl((xf + 9.0, sy * 9, cz), (xf + 9.0, sy * 50, cz), 1.15))               # M2 camera screws
        cut.append(cyl((xf + 9.0, sy * 18.0, cz), (xf + 9.0, sy * 50, cz), 2.3))
    # wing: spar, locking tongues, wire windows, root rib bosses
    cut.append(spar_hole(-G.Y_STUB - 1, G.Y_STUB + 1))
    for sy in (-1, 1):
        cut += [lock_slot(sy), wire_window(sy)]
        for bx in ROOT_BOSS_X:
            cut.append(cyl((bx, sy * (G.Y_STUB - 2.3), W.zmid(G.Y_STUB, bx)), (bx, sy * (G.Y_STUB + 0.1), W.zmid(G.Y_STUB, bx)), 3.75))
    # boom socket (PLA sleeve) through the rear of the pod, keys in the centre / rear joint
    cut.append(cyl((SOCKET["x0"] - 1, 0, BOOM["z"]), (G.X_END + 1, 0, BOOM["z"]), SOCKET["od"] / 2 + 0.15))
    core = cut_all(raw, cut).clean()

    # ---- light pod: hollow the three body sections down to a single skin.  What stays solid:
    #   the gunwales (everything above the lip, where the lids sit), a frame at the bed end of every section,
    #   two floor rails, two stringers per side, the end plates of the wing stubs and the boom tube with its webs.
    # the inside of the skin is lofted from the same sections moved inward (shifted copies of one loft cannot be
    # intersected reliably at half a millimetre), plus the inside of the wing stub
    xr = box(G.X_NOSE, G.X_END + 1, -80, 80, -80, 80)
    inner = fus_loft(SKIN_T).intersect(xr).fuse(clip_loft(W, [-G.Y_STUB - 1, G.Y_STUB + 1], SKIN_T, 0.02, 0.97))
    f = FC_TRAY
    zt_tray = max(BAY_FLOOR, max(G.f_zb(x) for x in (f["x0"], f["x1"])) + 3.5) + 2.6
    x_fin0, x_fin1 = G.X_NOSE + LIPRING["l"] + 1.5, G.X_F34 - LIPRING["l"] - 1.5       # rails stop short of the spigot rings
    keep = [box(0, G.X_F34, -80, 80, LIP["z"], 80)]
    keep += [box(*FRAME[k], -80, 80, -80, 80) for k in ("front", "centre")]
    keep.append(band(-3.5, 0.0, G.X_NOSE + LIPRING["l"] + 0.5, LID_SPLIT).cut(inset_loft(3.0)))   # rim the front hatch sits on (clear of the nose ring)
    fr = FRAME["rear"]                                   # rear body: a 1 mm bulkhead plate on the bed and a ring frame behind it
    keep += [box(fr[0], fr[0] + 1.0, -80, 80, -80, DECK_Z), box(fr[0], fr[1], -80, 80, -80, DECK_Z).cut(fus_loft(5.5))]
    # floor rails: their top follows the (curved) hull floor, flat under the battery plate, then up to the FC tray
    b = BAT_PLATE
    zbp = bay_floor_at(b["x0"], b["x1"], b["w"] / 2)
    xr0 = f["x0"] - 11
    rail = [(x_fin0, -80)] + [(x, max(bay_floor_at(x, x), zbp if b["x0"] <= x <= b["x1"] else -80)) for x in
                              [x_fin0 + (xr0 - x_fin0) * k / 24 for k in range(25)]] + [(xr0 + max(zt_tray - bay_floor_at(xr0, xr0), 0), zt_tray), (x_fin1, zt_tray), (x_fin1, -80)]
    for sy in (-1, 1):
        keep.append(prism_xz(rail, sy * RAIL_Y - 0.3, sy * RAIL_Y + 0.3))
        keep.append(box(G.X_F23, x_fin1, sy * (G.Y_STUB - 3.5), sy * 80, -80, 80))                 # wing stub end plates
    for zs in STRINGER_Z:
        keep.append(box(x_fin0, x_fin1, -80, 80, zs - 0.3, zs + 0.3))
    bz = BOOM["z"]
    keep.append(cyl((G.X_F34, 0, bz), (G.X_END + 1, 0, bz), SOCKET["od"] / 2 + 1.6))                 # tube around the boom socket
    keep += [box(G.X_F34, G.X_END + 1, -0.3, 0.3, -80, bz), box(G.X_F34 + HATCH["tongue"] + 2, G.X_END + 1, -0.3, 0.3, bz, 80),
             box(G.X_F34, G.X_END + 1, -80, 80, bz - 0.3, bz + 0.3)]                                 # its four webs (clear of the hatch tongue)
    hollow = cut_all(inner, keep)
    core = core.cut(hollow)

    def lipring(x0, x1, ztop=LIP["z"] - 0.5):
        """thin ring just inside the skin: aligns the joint and gives it a wide glue area."""
        # short ruled lofts over the ring length only: the full-length offset lofts do not cut cleanly at the egg nose
        xs = [x0 + (x1 - x0) * k / 4 for k in range(5)]
        a = Solid.makeLoft([fus_wire(x, SKIN_T + LIPRING["gap"]) for x in xs], True)
        b = Solid.makeLoft([fus_wire(x, SKIN_T + LIPRING["gap"] + LIPRING["t"]) for x in xs], True)
        r = a.cut(b).intersect(box(x0, x1, -80, 80, -80, ztop))
        assert r.Volume() < 0.25 * a.Volume(), ("lip ring came out solid", r.Volume(), a.Volume())
        return r

    hood = raw_f.cut(inset_loft(1.0)).intersect(above(0.3)).intersect(box(G.X_NOSE - 0.5, x_hood, -80, 80, -80, 90))
    nose = core.intersect(box(-5, G.X_NOSE, -80, 80, -80, 80)).fuse(lipring(G.X_NOSE - 0.5, G.X_NOSE + LIPRING["l"], LIP["z"] - 0.5))      # below the gunwale (the hatch tongue goes above it).fuse(hood).clean()
    seg = lambda a, b: biggest(core.intersect(box(a, b, -80, 80, -80, 200)))
    front, centre, rear = seg(G.X_NOSE, G.X_F23), seg(G.X_F23, G.X_F34), seg(G.X_F34, G.X_END + 1)
    rear = rear.fuse(lipring(G.X_F34 - LIPRING["l"], G.X_F34 + 0.5)).clean()
    joiner = u_frame(G.X_F23 - 8, G.X_F23 + 8)
    return dict(nose=nose, front=front, centre=centre, rear=rear, lid1=lid1.clean(), lid2=lid2.clean(), joiner=joiner)


def build_handle():
    """carry handle on the front hatch, modelled in place: a flat U loop (printed lying on its side)."""
    hd = HANDLE
    za, zb = G.f_zt(hd["x0"]), G.f_zt(hd["x1"])
    ztop = max(za, zb) + hd["h"]
    t = hd["t"]
    pts = [(hd["x0"] - t / 2, za - 2.8), (hd["x0"] + t / 2, za - 2.8), (hd["x0"] + t / 2, ztop - t), (hd["x1"] - t / 2, ztop - t),
           (hd["x1"] - t / 2, zb - 2.8), (hd["x1"] + t / 2, zb - 2.8), (hd["x1"] + t / 2, ztop), (hd["x0"] - t / 2, ztop)]
    return prism_xz(pts, -hd["w"] / 2, hd["w"] / 2)


CAM_X0 = 4.0            # the square camera pocket starts here; ahead of it only the round lens opening


def view_backplates(bp):
    """backplates in place on the left aileron and on the elevator (preview only; the print plate has all of them)."""
    xw = G.ail_hinge_x(W_HORN_Y) + HORN["stem_x"]
    left = mirror_y(bp.translate(Vector(xw, W_HORN_Y, W.surf(W_HORN_Y, xw, 1) + 0.05 + BACKPLATE["t"] / 2)))
    xe = G.X_SHINGE + HORN["stem_x"]
    elev = bp.translate(Vector(xe, S_HORN_Y, ST.surf(S_HORN_Y, xe, 1) + 0.05 + BACKPLATE["t"] / 2))
    return [("_backplate_ail_L", left, (0, -130, 30)), ("_backplate_elev", elev, (0, 60, 30))]


COVER = dict(t=0.8, margin=3.0, slot=(20.0, 6.0), arm_dx=22.0, gap=0.6)   # servo covers: skin, overlap, arm slot (x by y)


def build_servo_cover(S, raw, pts, x0, y0, proud=0.0):
    """PLA cover for a servo pocket in the underside of a surface.  The face against the wing follows the surface, the
    outer face is flat (prints flat on the bed, no support).  A slot leaves room for the servo arm to swing fore and
    aft; where the servo stands proud of the surface the cover becomes a shallow tub around it."""
    c = COVER

    def grown(d, z0, z1):
        return cq.Workplane("XY").polyline(pts).close().offset2D(d, "arc").extrude(z1 - z0).translate((0, 0, z0)).val()

    bb = grown(c["margin"], 0, 1).BoundingBox()
    zs = [S.surf(bb.ymin + (bb.ymax - bb.ymin) * j / 10, bb.xmin + (bb.xmax - bb.xmin) * i / 10, -1) for i in range(11) for j in range(11)]
    zf, zt = min(zs) - c["t"] - proud, max(zs) + 1.0                 # flat outer face / above the surface
    cov = grown(c["margin"], zf, zt).cut(raw)
    if proud > 0:                                                    # tub: room for the protruding servo body
        cov = cov.cut(grown(c["gap"], zf + c["t"], zt))
    xa, ya = x0 + c["arm_dx"], y0 + SERVO["h"] + 1.5
    cov = cov.cut(box(xa - c["slot"][0] / 2, xa + c["slot"][0] / 2, ya - c["slot"][1] / 2, ya + c["slot"][1] / 2, zf - 1, zt + 1))
    return biggest(cov.clean())


def build_boom_socket():
    """PLA sleeve glued into the pod.  The boom slides in up to the lip and is clamped by one M3 screw in the
    collar: loosen it, unplug the elevator lead in the bay and the whole tail comes off."""
    z, x0, x1 = BOOM["z"], SOCKET["x0"], G.X_END
    xc = x1 + SOCKET["clamp_l"]
    ri = (BOOM["d"] + 0.25) / 2
    s = cyl((x0, 0, z), (x1, 0, z), SOCKET["od"] / 2).fuse(cyl((x1, 0, z), (xc, 0, z), SOCKET["clamp_od"] / 2))
    s = s.fuse(box(x1, xc, -5.5, 5.5, z, z + SOCKET["clamp_od"] / 2 + 6.5))                # clamp ears
    s = s.cut(cyl((BOOM["x0"], 0, z), (xc + 1, 0, z), ri))
    s = s.cut(cone((BOOM["x0"] - 0.9, 0, z), (BOOM["x0"], 0, z), ri - 0.9, ri)).cut(cyl((x0 - 1, 0, z), (BOOM["x0"], 0, z), ri - 0.9))   # stop lip; the lead passes
    s = s.cut(box(x1 - 14, xc + 1, -0.8, 0.8, z, z + 40))                                  # clamp slit
    zs = z + SOCKET["clamp_od"] / 2 + 2.6
    s = s.cut(cyl(((x1 + xc) / 2, -8, zs), ((x1 + xc) / 2, 0, zs), 1.7)).cut(cyl(((x1 + xc) / 2, 0, zs), ((x1 + xc) / 2, 8, zs), 1.35))   # M3: clearance / thread
    return s.clean()


def mount_loft():
    xs = [G.X_T0, 530, 536, 544, 552, 562, 572, 584, 595, G.X_T1]
    s = Solid.makeLoft([closed_spline([Vector(x, y, z) for y, z in G.m_section(x)]) for x in xs])
    assert s.isValid() and s.Volume() > 0
    return s


def build_tail_mount():
    """LW-PLA block glued onto the rear end of the boom: carries both stabiliser halves and the fin."""
    stab_stub = loft(ST, [-G.Y_SSTUB, G.Y_SSTUB]).intersect(box(0, G.X_T1, -50, 50, -50, 50))
    fin_stub = to_world_fin(loft(FN, [G.Z_FSTUB - 18.0, G.Z_FSTUB])).intersect(box(G.X_T0 + 4, G.X_T1, -50, 50, -50, 200))
    raw = fuse_all([mount_loft(), stab_stub, fin_stub])
    r = (BOOM["d"] + FIT) / 2
    z = BOOM["z"]
    cut = [cyl((G.X_T0 - 1, 0, z), (BOOM["x1"], 0, z), r)]
    sw = S_WIRE
    cut.append(box(BOOM["x1"] - 1, sw["x"] + sw["w"] / 2, -4, 4, z - 5, z + 5))                     # room behind the tube end
    zl = ST.surf(G.Y_SSTUB, sw["x"], -1)
    cut.append(box(sw["x"] - sw["w"] / 2, sw["x"] + sw["w"] / 2, -3, 3, zl + 0.8, z))               # shaft down to the stab
    cut.append(box(sw["x"] - sw["w"] / 2, sw["x"] + sw["w"] / 2, 0, G.Y_SSTUB + 1, zl - 2, zl + sw["d"] + 0.5))   # out under the right stub
    cut.append(cyl((FIN_ROD["x"], 0, FIN_ROD["z0"]), (FIN_ROD["x"], 0, G.Z_FSTUB + 30), (FIN_ROD["d"] + FIT) / 2))
    cut.append(cyl((STAB_ROD["x"], -30, G.Z_STAB), (STAB_ROD["x"], 30, G.Z_STAB), (STAB_ROD["d"] + FIT) / 2))
    for sy in (-1, 1):
        cut.append(key_box((S_KEY_X, sy * G.Y_SSTUB, G.Z_STAB), "y", "x"))
    cut.append(key_box((F_KEY_X, 0, G.Z_FSTUB), "z", "x"))
    return biggest(cut_all(raw, cut).clean())


# ---------------------------------------------------------------- wing (right side), vase mode
def servo_pocket_pts(grow=0.0):
    """pointed at the upper end, so the pocket closes at 45 deg in the print."""
    x0, x1 = W_SERVO["x0"] - grow, W_SERVO["x0"] + SERVO["ears"] + grow
    y0, y1 = W_SERVO["y0"] - grow, W_SERVO["y0"] + SERVO["h"] + SERVO["arm"] + grow
    return [(x0, y0), (x1, y0), (x1, y1), ((x0 + x1) / 2, y1 + (x1 - x0) / 2), (x0, y1)]


NAC_PEG = None           # (x, y) of the locating diamond, set in build_wing


def diamond(x, y, r):
    return [(x - r, y), (x, y - r), (x + r, y), (x, y + r)]


def build_wing():
    global NAC_PEG
    raw = loft(W, [G.Y_STUB, G.Y_TIP])
    # Tools are copies of the wing itself moved up or down, never a separately lofted surface.
    under = up(raw, -TOP_SKIN)
    yw, ys, yt = G.Y_W, G.Y_SPLIT, G.Y_OUT
    hx = G.ail_hinge_x
    cut = []

    # 1. ribs
    clear = [prism(servo_pocket_pts(2.5)), box(SPAR["x"] - 4.7, SPAR["x"] + 4.7, 0, SPAR["half"] + 7, -90, 160)]
    clear += [box(x - 3.2, x + 3.2, ys - 19, ys + 11, -90, 160) for x in SPLIT_KEYS_X]
    clear += [box(x - 3.6, x + 3.6, 0, yw + 9, -90, 160) for x in ROOT_PIN_X]
    ribs = rib_slits(W, under, yw - 1, yt - TIP_PLUG - 1.0, lambda y: W.le(y) + 7, lambda y: (hx(y) - 9) if y > ys - 1 else W.te(y) - 14, clear, yw, W_RIBS)
    cut += ribs

    # 2. spar tube + keyhole slit; the tube ends in a cone so its roof prints
    r = (SPAR["d"] + FIT) / 2
    sx, sz, sh = SPAR["x"], SPAR["z"], SPAR["half"]
    cut.append(spar_hole(yw - 1, sh + 0.6).fuse(cone((sx, sh + 0.6, sz), (sx, sh + 0.6 + r, sz), r)))
    cut.append(plate([(sx, yw - 1, sz), (sx, sh + 0.6 + r, sz), (sx, sh + 0.6 + r, -60), (sx, yw - 1, -60)], SLIT))

    # 3. open wire trough in the underside, from the root to the aileron servo pocket
    wx, ww = WIRE["x"], WIRE["w"] / 2
    cut.append(box(wx - ww, wx + ww, yw - 1, W_SERVO["y0"] + 2, -90, 160).cut(up(raw, WIRE["d"])))
    # 4. aileron servo pocket, open to the underside
    cut.append(prism(servo_pocket_pts()).intersect(up(raw, -1.0)))
    # 5. aileron: V-groove under the hinge line, horn slot, and clearance to the neighbours at both ends
    cut.append(hinge_groove(W, under, ys, yt, hx, ys, yt + 1))
    cut.append(horn_pocket(W, raw, hx(W_HORN_Y), W_HORN_Y))
    cut.append(box(hx(ys) - 1.0, 400, ys - CS_GAP, ys, -90, 160))         # top of the inner panel, behind the hinge line
    cut.append(box(hx(yt) + 0.3, 400, yt - CS_GAP, yt + 1, -90, 160))     # tip end of the aileron
    # 6. joint keys between the panels
    for x in SPLIT_KEYS_X:
        assert W.thick(ys, x) > KEY["w"] + 2.0, x
        cut += key_slot((x, ys, W.zmid(ys, x)), (0, 1, 0), (0, 0, 1), (1, 0, 0), "end")
    # 7. wing root: sockets for the two dowel pins of the root rib
    for x in ROOT_PIN_X:
        z = W.zmid(yw, x)
        cut.append(cyl((x, yw - 0.2, z), (x, yw + 5.5, z), 1.65).fuse(cone((x, yw + 5.5, z), (x, yw + 7.1, z), 1.65)))
        cut.append(plate([(x, yw - 0.2, z), (x, yw + 7.1, z), (x, yw + 7.1, -60), (x, yw - 0.2, -60)], SLIT))
    # 8. locating diamond for the nacelle
    NAC_PEG = (W.le(NAC["y"]) + 34.0, NAC["y"])
    cut.append(prism(diamond(*NAC_PEG, 3.0)).cut(up(raw, 1.6)))

    body = cut_all(raw, cut)          # no .clean(): merging faces across the 0.12 mm slits corrupts the solid
    inner = biggest(body.intersect(box(-50, 900, yw, ys, -90, 160)))
    outer = biggest(body.intersect(box(-50, 900, ys, yt, -90, 160)))
    half = G.SPAN / 2
    st = [(y, G.wing_tip_scale(y)) for y in (yt, 316, 322, 328, 334, 340, 346, 351, 356)] + [(half - 6, 0.67), (half - 3.5, 0.63), (half - 1.8, 0.57), (half - 0.6, 0.49), (half, 0.40)]
    tip = [tip_section(W, st, 0.75, G.AIL_HINGE - 0.07, flip=fl) for fl in (False, True)]
    print("wing ribs: %d" % len(ribs))
    return raw, inner, outer, tip


ROOT_PIN_X = (190.0, 308.0)


def build_nacelle(wing_raw):
    """Short PLA motor mount: clips over the leading edge, the motor sits right in front of the wing on a small
    plate with two ears, the ESC lies under the wing inside the mount and its leads run back into the wire trough."""
    y, r, wl = NAC["y"], NAC["r"], NAC["wall"]
    zc, le = L["nac_z"], L["nac_le"]
    x0, xk, x1 = le - NAC["ahead"], le + 8.0, le + NAC["len_aft"]

    def pod(rr, xa):
        n = 16
        pts = [Vector(xa, y, zc), Vector(xa, y, zc + rr), Vector(xk, y, zc + rr)]
        curve = [Vector(xk + (x1 - xk - (r - rr)) * u / n, y, zc + rr * (1 - (u / n) ** 2) ** 0.75) for u in range(0, n + 1)]
        w = Wire.assembleEdges([Edge.makeLine(pts[0], pts[1]), Edge.makeLine(pts[1], pts[2]), Edge.makeSpline(curve), Edge.makeLine(curve[-1], pts[0])])
        return Solid.revolve(Face.makeFromWires(w), 360.0, Vector(xa, y, zc), Vector(xa + 1, y, zc))

    outer = pod(r, x0)
    sd = NAC["saddle"]
    fat = fuse_all([wing_raw.translate(Vector(*t)) for t in ((0, 0, -sd), (0, 0, sd), (-sd, 0, 0), (-0.75 * sd, 0, 0.75 * sd), (-0.75 * sd, 0, -0.75 * sd))])
    cavity = pod(r - wl, x0 + 4.0).cut(fat).fuse(cyl((x0 - 1, y, zc), (x0 + 5, y, zc), r - 3.0))     # thicker rim at the front
    nac = outer.cut(wing_raw).cut(cavity)
    ey = MOTOR_PLATE["ear"]
    for sg in (-1, 1):                                   # lugs for the two motor plate screws
        lug = cyl((x0, y + sg * ey, zc), (x0 + 10, y + sg * ey, zc), 3.3).fuse(box(x0, x0 + 10, y + sg * (r - 1), y + sg * ey, zc - 3.3, zc + 3.3))
        nac = nac.fuse(lug.cut(cavity)).cut(cyl((x0 - 1, y + sg * ey, zc), (x0 + 9, y + sg * ey, zc), 0.85))
    # ESC hatch in the belly (pointed at the rear end: that is its roof when the mount prints nose-down)
    nac = nac.cut(prism([(x0 + 12, y - 7), (le + 30, y - 7), (le + 37, y), (le + 30, y + 7), (x0 + 12, y + 7)], -90, zc - 5))
    # way out for the leads: up through the saddle into the wing's wire trough
    nac = nac.cut(box(WIRE["x"] - WIRE["w"] / 2, WIRE["x"] + WIRE["w"] / 2, y - 6, y + 6, zc - 3, W.surf(y, WIRE["x"], -1) + 1))
    peg = prism(diamond(*NAC_PEG, 2.6)).intersect(wing_raw).cut(up(wing_raw, 1.3))
    nac = biggest(nac.clean()).fuse(peg).clean()
    xp = x0 - MOTOR_PLATE["t"]
    mp = cyl((xp, y, zc), (x0, y, zc), r)
    for sg in (-1, 1):
        mp = mp.fuse(cyl((xp, y + sg * ey, zc), (x0, y + sg * ey, zc), 3.3)).fuse(box(xp, x0, y + sg * (r - 3), y + sg * ey, zc - 3.3, zc + 3.3))
    mp = mp.cut(cyl((xp - 1, y, zc), (x0 + 1, y, zc), 4.0))
    for sg in (-1, 1):
        mp = mp.cut(cyl((xp - 1, y + sg * ey, zc), (x0 + 1, y + sg * ey, zc), 1.15))
    for k in range(4):
        a = radians(45 + 90 * k)
        for rr in (4.5 * sqrt(2), 6.0 * sqrt(2)):                                         # 9 x 9 and 12 x 12 mm, M2
            c = (y + rr * cos(a), zc + rr * sin(a))
            mp = mp.cut(cyl((xp - 1, c[0], c[1]), (x0 + 1, c[0], c[1]), 1.15))
    return nac, mp.clean()


def build_cam_mount():
    """TPU cradle that holds a DJI O4 Lite camera in the 20 mm camera pocket of the nose (same two M2 side screws)."""
    cz, c = CAM["z"], O4CAM
    x0, x1 = G.X_FACE + CAM_X0 + 0.2, G.X_FACE + CAM_X0 + 0.2 + c["d"] + 1.2
    m = box(x0, x1, -CAM["w"] / 2 + 0.15, CAM["w"] / 2 - 0.15, cz - CAM["h"] / 2 + 0.15, cz + CAM["h"] / 2 - 0.15)
    m = m.cut(box(x0 - 1, x1 - 1.2, -c["w"] / 2 + 0.1, c["w"] / 2 - 0.1, cz - c["h"] / 2 + 0.1, cz + c["h"] / 2 - 0.1))   # camera, slightly tight
    m = m.cut(box(x0, x1 + 1, -4.5, 4.5, cz - 6.5, cz + 6.5))                                # cable window in the rear wall
    for sy in (-1, 1):
        m = m.cut(cyl((G.X_FACE + 9.0, sy * (c["w"] / 2 + 1.0), cz), (G.X_FACE + 9.0, sy * 20, cz), 0.9))             # the M2 screws bite into the TPU
    return m.clean()


def build_adaptors():
    """PLA root ribs.  Body rib: glued to the fuselage stub.  Wing rib: glued to the wing root, carries the locking
    tongue.  The two tongues overlap in the middle of the bay and one M3 screw locks both wings."""
    ys, t = G.Y_STUB, G.AD_T
    root = loft(W, [ys, ys + 2 * t])
    spar = spar_hole(ys - 3, ys + 8)
    body = root.intersect(box(-50, 900, ys, ys + t, -90, 160))
    for bx in ROOT_BOSS_X:
        body = body.fuse(cyl((bx, ys - 2.0, W.zmid(ys, bx)), (bx, ys, W.zmid(ys, bx)), 3.5))
    body = body.cut(spar).cut(lock_slot(1).translate(Vector(0, 5, 0))).cut(wire_window(1, y1=ys + t + 1)).clean()
    lz, lx, lw = L["lock_z"], LOCK["x"], LOCK["w"] / 2

    def wing_rib(sign):
        """built on the right side; sign = +1: upper tongue with the clearance hole, -1: lower tongue with the thread."""
        rib = root.intersect(box(-50, 900, ys + t, ys + 2 * t, -90, 160))
        z0, z1 = (lz, lz + LOCK["t"]) if sign > 0 else (lz - LOCK["t"], lz)
        tongue = box(lx - lw, lx + lw, -LOCK["reach"], ys + t + 0.5, z0, z1)
        tongue = tongue.cut(cyl((lx, 0, lz - 20), (lx, 0, lz + 20), 1.7 if sign > 0 else 1.3))
        rib = rib.fuse(tongue).cut(spar).cut(wire_window(1, open_bottom=True, y0=ys + t - 1, y1=ys + 2 * t + 1))
        for px in ROOT_PIN_X:
            z = W.zmid(ys + 2 * t, px)
            rib = rib.cut(cyl((px, ys + t - 1, z), (px, ys + 2 * t + 1, z), 1.6))
        zl = W.surf(ys + t, G.X_CG, -1) + 0.4                                    # CG pointer under the root
        rib = rib.fuse(prism_xz([(G.X_CG - 4, zl), (G.X_CG + 4, zl), (G.X_CG, zl - 4.5)], ys + t, ys + 2 * t))
        return rib.clean()

    right = wing_rib(1)
    left = mirror_y(wing_rib(-1))
    x = ROOT_PIN_X[0]
    z = W.zmid(G.Y_W, x)
    pin = cyl((x, G.Y_W - 2.0, z), (x, G.Y_W + 5.0, z), 1.5)
    return body, mirror_y(body), right, left, pin


# ---------------------------------------------------------------- tail, vase mode
def stab_servo_pts(grow=0.0):
    x0, x1 = S_SERVO["x0"] - grow, S_SERVO["x0"] + SERVO["ears"] + grow
    y0, y1 = S_SERVO["y0"] - grow, S_SERVO["y0"] + SERVO["h"] + SERVO["arm"] + grow
    return [(x0, y0), (x1, y0), (x1, y1), ((x0 + x1) / 2, y1 + (x1 - x0) / 2), (x0, y1)]


S_HORN_Y = S_SERVO["y0"] + SERVO["h"] + 1.5          # elevator horn in line with the servo arm


def build_stab(servo):
    """one stabiliser half (right side).  servo=True: with the elevator servo pocket, wire trough and horn slot."""
    s0, s1 = G.Y_SSTUB, G.S_OUT
    raw = loft(ST, [s0, s1])
    under = up(raw, -TOP_SKIN)
    hx = lambda s: G.X_SHINGE
    cut = []
    rx, rz, rh = STAB_ROD["x"], G.Z_STAB, STAB_ROD["half"]
    r = (STAB_ROD["d"] + FIT) / 2
    clear = [box(rx - 2.8, rx + 2.8, 0, rh + 5, -90, 160), box(S_KEY_X - 4.6, S_KEY_X + 4.6, 0, s0 + 12, -90, 160)]
    if servo:
        clear.append(prism(stab_servo_pts(2.5)))
    ribs = rib_slits(ST, under, s0 - 1, s1 - TIP_PLUG - 1.0, lambda s: ST.le(s) + 6, lambda s: G.X_SHINGE - 8, clear, s0, S_RIBS)
    cut += ribs
    cut.append(cyl((rx, s0 - 1, rz), (rx, rh + 0.6, rz), r).fuse(cone((rx, rh + 0.6, rz), (rx, rh + 0.6 + r, rz), r)))
    cut.append(plate([(rx, s0 - 1, rz), (rx, rh + 0.6 + r, rz), (rx, rh + 0.6 + r, -60), (rx, s0 - 1, -60)], SLIT))
    cut += key_slot((S_KEY_X, s0, rz), (0, 1, 0), (1, 0, 0), (0, 0, 1), "mid")
    cut.append(hinge_groove(ST, under, s0, s1, hx, s0 - 1, s1 + 1))
    if servo:
        sw = S_WIRE
        cut.append(box(sw["x"] - sw["w"] / 2, sw["x"] + sw["w"] / 2, s0 - 1, S_SERVO["y0"] + 2, -90, 160).cut(up(raw, sw["d"])))
        cut.append(prism(stab_servo_pts()).intersect(up(raw, -1.0)))
        cut.append(horn_pocket(ST, raw, G.X_SHINGE, S_HORN_Y))
    jx = (JOINER["x0"] + JOINER["x1"]) / 2
    # no slit here: the front edge of this slot opens into the hinge groove, which already connects it to the outside
    # (a slit as well would cut the skin between groove and slit loose)
    cut += slot((jx, s0, rz), (0, 1, 0), (1, 0, 0), (0, 0, 1), JOINER["reach"] + 0.4, JOINER["x1"] - JOINER["x0"] + 0.3, JOINER["t"] + 0.3, "mid", slit=False)
    cut.append(box(G.X_SHINGE + 0.3, 700, s1 - CS_GAP, s1 + 1, -90, 160))   # tip end of the elevator
    half = biggest(cut_all(raw, cut))
    print("stab ribs: %d" % len(ribs))
    return half


def build_stab_extras():
    s0, s1, rz = G.Y_SSTUB, G.S_OUT, G.Z_STAB
    e = G.Y_STIP
    st = [(s1, 1.0), (e - 7, 1.0), (e - 5, 0.992), (e - 3.2, 0.972), (e - 1.8, 0.94), (e - 0.7, 0.90), (e, 0.85)]   # squared tip, small corner radius
    tip = [tip_section(ST, st, 0.25, (G.X_SHINGE - ST.le(s1)) / ST.chord(s1) - 0.08, flip=fl) for fl in (False, True)]
    joiner = box(JOINER["x0"], JOINER["x1"], -(s0 + JOINER["reach"]), s0 + JOINER["reach"], rz - JOINER["t"] / 2, rz + JOINER["t"] / 2)
    joiner = cq.Workplane(obj=joiner).edges("|Z").chamfer(2.0).val()
    return tip, joiner


def build_fin():
    """fixed fin (no rudder), built lying down in the canonical frame (span along y), then stood up on the tail."""
    s0, s1 = G.Z_FSTUB, G.Z_FTIP
    raw = loft(FN, [s0, s1])
    under = up(raw, -TOP_SKIN)
    cut = []
    rx, rh = FIN_ROD["x"], FIN_ROD["z1"]
    r = (FIN_ROD["d"] + FIT) / 2
    clear = [box(rx - 2.8, rx + 2.8, 0, rh + 5, -90, 160), box(F_KEY_X - 4.6, F_KEY_X + 4.6, 0, s0 + 12, -90, 160)]
    ribs = rib_slits(FN, under, s0 - 1, s1 - TIP_PLUG - 1.0, lambda s: FN.le(s) + 6, lambda s: FN.te(s) - 12, clear, s0, F_RIBS)
    cut += ribs
    cut.append(cyl((rx, s0 - 1, 0), (rx, rh + 0.6, 0), r).fuse(cone((rx, rh + 0.6, 0), (rx, rh + 0.6 + r, 0), r)))
    cut.append(plate([(rx, s0 - 1, 0), (rx, rh + 0.6 + r, 0), (rx, rh + 0.6 + r, -60), (rx, s0 - 1, -60)], SLIT))
    cut += key_slot((F_KEY_X, s0, 0), (0, 1, 0), (1, 0, 0), (0, 0, 1), "mid")
    fin = biggest(cut_all(raw, cut))
    tip = tip_cap(FN, s1, 2.5, 700, 0.80)                # flat top
    print("fin ribs: %d" % len(ribs))
    return fin, tip


# ---------------------------------------------------------------- small PLA / TPU parts
def build_plates():
    b = BAT_PLATE
    zbp = bay_floor_at(b["x0"], b["x1"], b["w"] / 2) + 0.15        # on the rails, at the highest point of the floor
    bat = box(b["x0"], b["x1"], -b["w"] / 2, b["w"] / 2, zbp, zbp + b["t"])
    n = 2
    for k in range(n):                                      # strap slots; glue the plate down between them only
        xs = b["x0"] + 12 + (b["x1"] - b["x0"] - 24) * k / (n - 1)
        for sy in (-1, 1):
            a, c = sorted((sy * 15.0, sy * 19.5))
            bat = bat.cut(box(xs - 8, xs + 8, a, c, -60, 60))
    for k in range(n - 1):                                  # lightening windows
        bat = bat.cut(box((b["x0"] + b["x1"]) / 2 - 12, (b["x0"] + b["x1"]) / 2 + 12, -8, 8, -60, 60))
    f = FC_TRAY
    # the floor rises towards the tail and is dished there: the flat tray bridges it, resting on its two long edges
    zf = max(BAY_FLOOR, max(G.f_zb(x) for x in (f["x0"], f["x1"])) + 3.5) + 2.6
    fc = box(f["x0"], f["x1"], -f["w"] / 2, f["w"] / 2, zf, zf + f["t"])
    cx = (f["x0"] + f["x1"]) / 2
    fc = fc.cut(box(cx - 9, cx + 9, -6, 6, -60, 60))
    for dx in (-17, -6, 6, 17):                             # zip-tie / velcro slots
        for sy in (-1, 1):
            a, c = sorted((sy * 11.5, sy * 15.5))
            fc = fc.cut(box(cx + dx - 2.5, cx + dx + 2.5, a, c, -60, 60))
    for sx in (-1, 1):
        for sy in (-1, 1):                                  # posts: 30.5 x 30.5 M3 (self-tapping), 20 x 20 M2 between them
            p = (cx + sx * 15.25, sy * 15.25)
            fc = fc.fuse(cyl((p[0], p[1], zf), (p[0], p[1], zf + 6.0), 2.7)).cut(cyl((p[0], p[1], zf - 1), (p[0], p[1], zf + 7), 1.3))
            q = (cx + sx * 10.0, sy * 10.0)
            fc = fc.fuse(cyl((q[0], q[1], zf), (q[0], q[1], zf + 6.0), 2.4)).cut(cyl((q[0], q[1], zf - 1), (q[0], q[1], zf + 7), 0.85))
    skid = box(SKID["x0"], SKID["x1"], -SKID["w"], SKID["w"], G.Z_KEEL - SKID["t"], G.Z_KEEL)        # flat strip; it bends to the belly
    skid = cq.Workplane(obj=skid).edges("|Z").chamfer(4.5).val()
    key = cq.Workplane("XY").box(KEY["t"], KEY["l"], KEY["w"]).edges("|X").chamfer(1.2).val()
    key = key.translate(Vector(SPLIT_KEYS_X[0], G.Y_SPLIT, W.zmid(G.Y_SPLIT, SPLIT_KEYS_X[0])))
    return bat.clean(), fc.clean(), skid, key


# ---------------------------------------------------------------- checks + export
def vase_check(ps, name, step=2.0):
    """slice the print-oriented part and count closed loops per layer: vase mode needs exactly one."""
    bb = ps.BoundingBox()
    bad, n, z = [], 0, 0.85
    while z < bb.zmax - 0.3:
        sec = Face.makePlane(900, 900, Vector(0, 0, z), Vector(0, 0, 1)).intersect(ps)
        loops = sum(1 + len(f.innerWires()) for f in sec.Faces())
        n += 1
        if loops != 1:
            bad.append((round(z, 1), loops))
        z += step
    print("vase check %-18s %3d layers sampled, %d not single-loop %s" % (name, n, len(bad), bad[:10]))
    return bad


def export_stl(shape, path, lin=0.015, ang=0.1):
    """binary STL with an ABSOLUTE chord tolerance (CadQuery's own export is relative to the face size, which on a
    200 mm wing skin is several tenths of a millimetre - more than the skin over a rib)."""
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.BRepTools import BRepTools
    from OCP.StlAPI import StlAPI_Writer
    BRepTools.Clean_s(shape.wrapped)
    BRepMesh_IncrementalMesh(shape.wrapped, lin, False, ang, True)
    w = StlAPI_Writer()
    w.ASCIIMode = False
    assert w.Write(shape.wrapped, path)


def to_print(shape, rot=None):
    s = shape
    for axis, deg in rot or []:
        s = s.rotate(Vector(0, 0, 0), Vector(*axis), deg)
    bb = s.BoundingBox()
    return s.translate(Vector(-(bb.xmin + bb.xmax) / 2, -(bb.ymin + bb.ymax) / 2, -bb.zmin))


def main():
    os.makedirs(os.path.join(OUT, "step"), exist_ok=True)
    print("layout:", {k: round(v, 2) for k, v in L.items()})
    only = os.environ.get("RX_ONLY", "")
    P = {}      # name: (shape, material, colour, print rotation, explode vector, copies to print)

    def add(name, shape, mat, col, rot, ex, qty=1):
        assert shape.isValid(), name
        P[name] = (shape, mat, col, rot, ex, qty)

    wing_raw = None
    if only in ("", "wing", "nac"):
        wing_raw, inner, outer, tip = build_wing()
        for tag, mir, sg in (("R", lambda s: s, 1), ("L", mirror_y, -1)):
            add("08_wing_inner_" + tag, mir(inner), VASE, WHITE, [(X, 90 * sg), (Z, 90)], (0, 70 * sg, 0))
            add("09_wing_outer_" + tag, mir(outer), VASE, WHITE, [(X, 90 * sg), (Z, 90)], (0, 130 * sg, 0))
            add("10_wing_tip_" + tag, tip[0 if sg > 0 else 1], "LW-PLA", ORANGE, [(X, 90 * sg), (Z, 90)], (0, 175 * sg, 0))
        cov = build_servo_cover(W, wing_raw, servo_pocket_pts(), W_SERVO["x0"], W_SERVO["y0"])
        add("31_servo_cover_R", cov, "PLA", GREY, [], (0, 130, -70))
        add("31_servo_cover_L", mirror_y(cov), "PLA", GREY, [], (0, -130, -70))
        nac, mplate = build_nacelle(wing_raw)
        for tag, mir, sg in (("R", lambda s: s, 1), ("L", mirror_y, -1)):
            add("15_motor_mount_" + tag, mir(nac), "PLA", BLACK, [(Y, -90)], (-50, 70 * sg, -10))
            add("16_motor_plate_" + tag, mir(mplate), "PLA", GREY, [(Y, -90)], (-75, 70 * sg, -10))
    if only in ("", "tail"):
        stip, joiner = build_stab_extras()
        add("11_stab_R", build_stab(True), VASE, WHITE, [(X, 90), (Z, 90)], (0, 60, 0))
        add("32_servo_cover_elev", build_servo_cover(ST, loft(ST, [G.Y_SSTUB, G.S_OUT]), stab_servo_pts(), S_SERVO["x0"], S_SERVO["y0"],
                                                     max(L["elev_servo_proud"], 0.0) + 0.5), "PLA", GREY, [], (0, 60, -60))
        add("11_stab_L", mirror_y(build_stab(False)), VASE, WHITE, [(X, -90), (Z, 90)], (0, -60, 0))
        for tag, mir, sg in (("R", lambda s: s, 1), ("L", mirror_y, -1)):
            add("13_stab_tip_" + tag, stip[0 if sg > 0 else 1], "LW-PLA", ORANGE, [(X, 90 * sg), (Z, 90)], (0, 95 * sg, 0))
        fin_c, ftip_c = build_fin()
        add("12_fin", to_world_fin(fin_c), VASE, WHITE, [(Z, 90)], (0, 0, 70))
        add("14_fin_tip", to_world_fin(ftip_c), "LW-PLA", ORANGE, [(Z, 90)], (0, 0, 105))
        add("05_tail_mount", build_tail_mount(), "LW-PLA", GREY, [(Y, -90)], (0, 0, 0))
        add("22_elevator_joiner", joiner, "PLA", BLACK, [(Z, 90)], (50, 0, 0))
        add("23_horn_x3", build_horn(W, G.ail_hinge_x(W_HORN_Y), W_HORN_Y), "PLA", BLACK, [(X, 90)], (0, 130, -40), 4)
        bp = build_backplate()
        xw = G.ail_hinge_x(W_HORN_Y) + HORN["stem_x"]
        zt_w = W.surf(W_HORN_Y, xw, 1) + 0.05
        add("30_horn_backplate_x3", bp.translate(Vector(xw, W_HORN_Y, zt_w + BACKPLATE["t"] / 2)), "PLA", BLACK, [], (0, 130, 30), 4)
        P["_horn_ail_L"] = (mirror_y(P["23_horn_x3"][0]), "view", BLACK, None, (0, -130, -40), 0)
        P["_horn_elev"] = (build_horn(ST, G.X_SHINGE, S_HORN_Y), "view", BLACK, None, (0, 60, -40), 0)
        for nm, shp, ex in view_backplates(bp):              # preview copies: left aileron and elevator backplates
            P[nm] = (shp, "view", BLACK, None, ex, 0)
    if only in ("", "body"):
        b = build_body()
        add("01_nose", b["nose"], "LW-PLA", GREY, [(Y, -90)], (-60, 0, 0))
        add("02_body_front", b["front"], "LW-PLA", WHITE, [(Y, 90)], (-25, 0, 0))
        add("03_body_centre", b["centre"], "LW-PLA", WHITE, [(Y, -90)], (0, 0, 0))
        add("04_body_rear", b["rear"], "LW-PLA", WHITE, [(Y, -90)], (35, 0, 0))
        add("06_hatch_front", b["lid1"], "LW-PLA", ORANGE, [(Y, 90)], (-25, 0, 70))
        add("07_hatch_rear", b["lid2"], "LW-PLA", ORANGE, [(Y, -90)], (0, 0, 70))
        add("19_bay_joiner", b["joiner"], "PLA", RED, [(Y, 90)], (-12, 0, -70))
        add("27_boom_socket", build_boom_socket(), "PLA", RED, [(Y, 90)], (70, 0, 0))
        add("29_hatch_handle", build_handle(), "PLA", BLACK, [(X, 90)], (-25, 0, 95))
    if only in ("", "small"):
        ab_r, ab_l, aw_r, aw_l, pin = build_adaptors()
        add("17_body_rib_R", ab_r, "PLA", RED, [(X, -90)], (0, 25, 0))
        add("17_body_rib_L", ab_l, "PLA", RED, [(X, 90)], (0, -25, 0))
        add("18_wing_rib_R", aw_r, "PLA", RED, [(X, -90)], (0, 50, 0))
        add("18_wing_rib_L", aw_l, "PLA", RED, [(X, 90)], (0, -50, 0))
        bat, fc, skid, key = build_plates()
        add("20_battery_plate", bat, "PLA", BLUE, [(Z, 90)], (-25, 0, 95))
        add("21_fc_tray", fc, "PLA", BLUE, [(Z, 90)], (0, 0, 95))
        add("24_joint_key_x7", key, "PLA", BLACK, [(Y, 90)], (0, 100, 30), 10)
        add("28_o4lite_cam_mount", build_cam_mount(), "TPU", BLACK, [(Y, -90)], (-90, 0, 0))
        add("25_root_pin_x4", pin, "PLA", BLACK, [(X, 90)], (0, 60, 0), 6)
        add("26_belly_skid", skid, "TPU", BLACK, [(Z, 90)], (0, 0, -50))

    asm = cq.Assembly(name="RangerX_730")
    report, tess = [], []
    for name, (shape, mat, col, rot, ex, qty) in P.items():
        pos, idx, nrm = T.tessellate(shape)                  # viewer mesh with exact surface normals
        tess.append(dict(name=name, material=mat, color=list(col), explode=list(ex), pos=pos, idx=idx, nrm=nrm))
        if mat == "view":
            continue
        fname = "%s_%s" % (name, mat)
        os.makedirs(os.path.join(OUT, "stl", mat), exist_ok=True)
        cq.exporters.export(cq.Workplane(obj=shape), os.path.join(OUT, "step", fname + ".step"))
        back = cq.importers.importStep(os.path.join(OUT, "step", fname + ".step")).val()
        # catches inside-out solids (off by 100 % and more); mirrored parts read back up to ~2 % off in OCC's analytic
        # volume although the geometry is identical, hence the 4 % band
        assert abs(back.Volume() - shape.Volume()) < 0.04 * shape.Volume() + 1, ("STEP round trip failed", name, back.Volume(), shape.Volume())
        ps = to_print(shape, rot)
        export_stl(ps, os.path.join(OUT, "stl", mat, fname + ".stl"))
        asm.add(shape, name=name, color=cq.Color(*col))
        bb, c = ps.BoundingBox(), shape.Center()
        vase_bad = len(vase_check(ps, name)) if mat == VASE and not name.endswith("_L") else None
        report.append(dict(name=name, material=mat, qty=qty, volume_cm3=round(shape.Volume() / 1000, 2), area_cm2=round(shape.Area() / 100, 1),
                           cx=round(c.x, 1), cy=round(c.y, 1), cz=round(c.z, 1), print_h=round(bb.zlen, 1),
                           print_x=round(bb.xlen, 1), print_y=round(bb.ylen, 1), vase_bad=vase_bad, solids=len(shape.Solids())))
        print("%-20s %-11s vol %7.2f cm3  area %7.1f cm2  print %5.1f x %5.1f x %5.1f  solids %d" % (
            name, mat, shape.Volume() / 1000, shape.Area() / 100, bb.xlen, bb.ylen, bb.zlen, len(shape.Solids())))
    geo = dict(span=G.SPAN, length=G.LENGTH, area_dm2=round(G.AREA / 1e4, 2), mac=round(G.MAC, 1), x_lemac=round(G.X_LEMAC, 1),
               x_cg=round(G.X_CG, 1), x_face=G.X_FACE, cg_range=[round(v, 1) for v in G.CG_RANGE], stab_dm2=round(G.STAB_AREA / 1e4, 2),
               fin_dm2=round(G.FIN_AREA / 1e4, 2), layout={k: round(v, 2) for k, v in L.items()})
    if only:
        with open(os.path.join(OUT, "parts_%s.json" % only), "w") as f:
            json.dump(dict(geo=geo, report=report, parts=tess), f, separators=(",", ":"))
        return
    asm.save(os.path.join(OUT, "step", "RangerX_assembly.step"))
    with open(os.path.join(OUT, "parts.json"), "w") as f:
        json.dump(dict(geo=geo, report=report, parts=tess), f, separators=(",", ":"))
    print("geo:", geo)


if __name__ == "__main__":
    main()
