"""Simple meshes for everything that is not printed (carbon, electronics, keys, magnets, cut lines ...),
shared by the assembly viewer and the step-by-step build guide."""
import os
import sys
from math import sin, cos, pi, sqrt

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "cad"))
import geom as G  # noqa: E402
import params as P  # noqa: E402

GOLD, TEAL, BLUE, RED, DARK = (0.96, 0.62, 0.14), (0.10, 0.75, 0.70), (0.30, 0.55, 1.0), (0.90, 0.15, 0.15), (0.20, 0.21, 0.25)
YEL, GRN, PINK, STEEL = (0.95, 0.76, 0.22), (0.25, 0.80, 0.45), (0.90, 0.35, 0.75), (0.70, 0.72, 0.76)
W, ST, FN = G.WING, G.STAB, G.FIN


class M:
    def __init__(self, name, color, explode=(0, 0, 0)):
        self.d = dict(name=name, material="hardware", color=list(color), explode=list(explode), pos=[], idx=[])

    def v(self, p):
        self.d["pos"].extend(round(c, 2) for c in p)
        return len(self.d["pos"]) // 3 - 1

    def box(self, x0, x1, y0, y1, z0, z1):
        x0, x1, y0, y1, z0, z1 = min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), min(z0, z1), max(z0, z1)
        c = [(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)]
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 4, 7, 3)):
            i = [self.v(c[k]) for k in f]
            self.d["idx"] += [i[0], i[1], i[2], i[0], i[2], i[3]]
        return self

    def cyl(self, p0, p1, r, n=20):
        ax = [p1[i] - p0[i] for i in range(3)]
        ln = sqrt(sum(a * a for a in ax))
        ax = [a / ln for a in ax]
        ref = (0, 0, 1) if abs(ax[2]) < 0.9 else (1, 0, 0)
        u = [ax[1] * ref[2] - ax[2] * ref[1], ax[2] * ref[0] - ax[0] * ref[2], ax[0] * ref[1] - ax[1] * ref[0]]
        ul = sqrt(sum(a * a for a in u))
        u = [a / ul for a in u]
        w = [ax[1] * u[2] - ax[2] * u[1], ax[2] * u[0] - ax[0] * u[2], ax[0] * u[1] - ax[1] * u[0]]

        def ring(p):
            return [self.v([p[i] + r * (cos(2 * pi * k / n) * u[i] + sin(2 * pi * k / n) * w[i]) for i in range(3)]) for k in range(n)]
        a, b = ring(p0), ring(p1)
        for k in range(n):
            self.d["idx"] += [a[k], a[(k + 1) % n], b[(k + 1) % n], a[k], b[(k + 1) % n], b[k]]
        for p in (p0, p1):
            rg, ci = ring(p), self.v(p)
            for k in range(n):
                self.d["idx"] += [ci, rg[k], rg[(k + 1) % n]]
        return self


def extras(layout):
    """returns a list of mesh dicts; names are used by the build steps."""
    out = []
    kw, kl, kt = P.KEY["w"] / 2, P.KEY["l"] / 2, P.KEY["t"] / 2
    floor = P.BAY_FLOOR
    nz, nle, ny = layout["nac_z"], layout["nac_le"], P.NAC["y"]

    # ---- carbon
    s = P.SPAR
    out.append(M("spar", DARK, (0, 0, 0)).cyl((s["x"], -s["half"], s["z"]), (s["x"], s["half"], s["z"]), s["d"] / 2))
    b = P.BOOM
    out.append(M("boom", DARK, (60, 0, 0)).cyl((b["x0"], 0, b["z"]), (b["x1"], 0, b["z"]), b["d"] / 2))
    r = P.STAB_ROD
    out.append(M("stab_rod", DARK, (0, 0, -40)).cyl((r["x"], -r["half"], G.Z_STAB), (r["x"], r["half"], G.Z_STAB), r["d"] / 2, n=10))
    r = P.FIN_ROD
    out.append(M("fin_rod", DARK, (0, 0, 40)).cyl((r["x"], 0, r["z0"]), (r["x"], 0, r["z1"]), r["d"] / 2, n=10))

    # ---- keys, pins, magnets, screw
    k = M("keys_stab", TEAL, (0, 0, -40))
    for sg in (-1, 1):
        k.box(P.S_KEY_X - kw, P.S_KEY_X + kw, sg * (G.Y_SSTUB - kl), sg * (G.Y_SSTUB + kl), G.Z_STAB - kt, G.Z_STAB + kt)
    out.append(k)
    out.append(M("key_fin", TEAL, (0, 0, 40)).box(P.F_KEY_X - kw, P.F_KEY_X + kw, -kt, kt, G.Z_FSTUB - kl, G.Z_FSTUB + kl))
    m = P.LID_MAG
    mg = M("magnets", BLUE, (0, 0, 30))
    for sy in (-1, 1):
        for mx in (m["x1"], m["x2"]):
            mg.cyl((mx, sy * m["y"], P.DECK_Z - m["t"]), (mx, sy * m["y"], P.DECK_Z + m["t"]), m["d"] / 2, n=14)
    out.append(mg)
    out.append(M("lock_screw", STEEL, (0, 0, 60)).cyl((P.LOCK["x"], 0, layout["lock_z"] - 5), (P.LOCK["x"], 0, layout["lock_z"] + 5), 1.5, n=10)
               .cyl((P.LOCK["x"], 0, layout["lock_z"] + 4), (P.LOCK["x"], 0, layout["lock_z"] + 6.5), 2.8, n=14))
    for sg, tag in ((1, "R"), (-1, "L")):
        ex = (0, 70 * sg, 0)
        k = M("keys_split_" + tag, TEAL, ex)
        for x in P.SPLIT_KEYS_X:
            z = W.zmid(G.Y_SPLIT, x)
            k.box(x - kt, x + kt, sg * (G.Y_SPLIT - kl), sg * (G.Y_SPLIT + kl), z - kw, z + kw)
        out.append(k)
        p = M("pins_" + tag, TEAL, (0, 50 * sg, 0))
        for x in (190.0, 308.0):
            z = W.zmid(G.Y_W, x)
            p.cyl((x, sg * (G.Y_W - 2), z), (x, sg * (G.Y_W + 5), z), 1.5, n=10)
        out.append(p)
        # hinge cut lines
        hl = M("cut_aileron_" + tag, RED, ex)
        y0, y1 = G.Y_SPLIT, G.Y_OUT
        h0, h1 = G.ail_hinge_x(y0), G.ail_hinge_x(y1)
        hl.cyl((h0, sg * y0, W.surf(y0, h0, 1) + 0.6), (h1, sg * y1, W.surf(y1, h1, 1) + 0.6), 0.9, n=8)
        out.append(hl)
        hl = M("cut_elevator_" + tag, RED, (0, 60 * sg, 0))
        hl.cyl((G.X_SHINGE, sg * G.Y_SSTUB, ST.surf(G.Y_SSTUB, G.X_SHINGE, 1) + 0.6), (G.X_SHINGE, sg * G.S_OUT, ST.surf(G.S_OUT, G.X_SHINGE, 1) + 0.6), 0.9, n=8)
        out.append(hl)
        # motor, prop, ESC
        x0 = layout["motor_face_x"]
        mot = M("motor_" + tag, DARK, (-100, 70 * sg, -10))
        mot.cyl((x0 - 15, sg * ny, nz), (x0, sg * ny, nz), 10.5).cyl((x0 - 23, sg * ny, nz), (x0 - 15, sg * ny, nz), 2.5, n=10)
        mot.box(x0 - 20, x0 - 18.5, sg * ny - 5, sg * ny + 5, nz - P.PROP_D / 2, nz + P.PROP_D / 2)
        out.append(mot)
        out.append(M("esc_" + tag, GRN, (-30, 70 * sg, -45)).box(nle + 2, nle + 30, sg * ny - 6, sg * ny + 6, nz - 9.5, nz - 5))
        # aileron servo + pushrod
        sx, sy = P.W_SERVO["x0"], P.W_SERVO["y0"]
        zb = W.surf(sy + 12, sx + 16, -1)
        sv = M("servo_ail_" + tag, PINK, (0, 130 * sg, -45))
        sv.box(sx + 4.8, sx + 28, sg * (sy + 0.5), sg * (sy + 23), zb + 0.3, zb + 12.3)
        ya = sg * (sy + P.SERVO["h"] + 1.5)
        sv.box(sx + 20, sx + 24, ya - 1, ya + 1, zb - 12, zb + 6)
        out.append(sv)
        hx = G.ail_hinge_x(P.W_HORN_Y)
        pr = M("pushrod_ail_" + tag, STEEL, (0, 130 * sg, -45))
        pr.cyl((sx + 22, ya, zb - 11), (hx, sg * P.W_HORN_Y, W.surf(P.W_HORN_Y, hx + 10, -1) - 12.5), 0.8, n=8)
        out.append(pr)
    # ---- elevator servo (underside of the right stabiliser half) + pushrod, clamp screw
    sx, sy = P.S_SERVO["x0"], P.S_SERVO["y0"]
    zb = ST.surf(sy + 12, sx + 16, -1)
    sv = M("servo_elev", PINK, (0, 60, -45))
    sv.box(sx + 4.8, sx + 28, sy + 0.5, sy + 23, zb - 2.5, zb + 9.5)
    ya = sy + P.SERVO["h"] + 1.5
    sv.box(sx + 20, sx + 24, ya - 1, ya + 1, zb - 14, zb + 4)
    out.append(sv)
    out.append(M("pushrod_elev", STEEL, (0, 60, -45)).cyl((sx + 22, ya, zb - 13), (G.X_SHINGE, ya, ST.surf(ya, G.X_SHINGE + 10, -1) - 12.5), 0.8, n=8))
    xc = G.X_END + P.SOCKET["clamp_l"] / 2
    zs = P.BOOM["z"] + P.SOCKET["clamp_od"] / 2 + 2.6
    out.append(M("clamp_screw", STEEL, (70, 0, 30)).cyl((xc, -9, zs), (xc, 7, zs), 1.5, n=10).cyl((xc, -11.5, zs), (xc, -9, zs), 2.8, n=14))

    # ---- electronics in the bay
    bt = P.BAT
    z0 = P.bay_floor_at(P.BAT_PLATE["x0"], P.BAT_PLATE["x1"], P.BAT_PLATE["w"] / 2) + 0.15 + P.BAT_PLATE["t"]
    out.append(M("battery", YEL, (-25, 0, 150)).box(bt["x0"], bt["x0"] + bt["l"], -bt["w"] / 2, bt["w"] / 2, z0, z0 + bt["h"]))
    c = P.CAM
    o = P.O4CAM
    out.append(M("camera", BLUE, (-130, 0, 0)).box(G.X_FACE + 4.5, G.X_FACE + 4.5 + o["d"], -o["w"] / 2, o["w"] / 2, c["z"] - o["h"] / 2, c["z"] + o["h"] / 2).cyl((G.X_FACE + 1.0, 0, c["z"]), (G.X_FACE + 4.5, 0, c["z"]), 5.0))
    xv = G.X_FACE + 30
    out.append(M("vtx", BLUE, (-25, 0, 120)).box(xv, xv + 34, -16.5, 16.5, G.f_zb(xv) + 4.5, G.f_zb(xv) + 17))
    f = P.FC_TRAY
    cx = (f["x0"] + f["x1"]) / 2
    zf = max(P.BAY_FLOOR, max(G.f_zb(x) for x in (f["x0"], f["x1"])) + 3.5) + 2.6      # same height as the printed tray
    out.append(M("fc", GRN, (0, 0, 135)).box(cx - 15, cx + 15, -15, 15, zf + 6.2, zf + 12.5))
    out.append(M("gps", GRN, (0, 0, 110)).box(190, 210, -10, 10, P.DECK_Z - 6, P.DECK_Z - 1))
    cg = M("cg_marks", RED, (0, 0, -40))
    for sg in (-1, 1):
        z = W.surf(G.Y_STUB + 3, G.X_CG, -1) - 4
        cg.cyl((G.X_CG, sg * (G.Y_STUB + 3), z - 14), (G.X_CG, sg * (G.Y_STUB + 3), z), 3.5, n=16)
    out.append(cg)
    return [m.d for m in out]
