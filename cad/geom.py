"""RangerX 730 - master geometry (pure python, no CAD kernel).

Coordinates (mm): x aft, y right, z up.  The nose face is at x = X_FACE (CG figures are given from there).
Lifting surfaces are described in a canonical frame (x, s, zl): s = distance along the span, zl = thickness
direction.  wing / stab: world = (x, +-s, z0 + zl).   fin: world = (x, zl, s)  (s is the world z).
"""
from math import sin, cos, pi, radians, sqrt

SPAN = 730.0
X_FACE = 30.0            # nose face; the pod has no material ahead of it
LENGTH = 662.0 - X_FACE

# ---------------------------------------------------------------- fuselage
X_NOSE = X_FACE + 45.0   # nose / front body joint
X_F23 = 170.0            # front body / centre body joint
X_F34 = 300.0            # centre body / rear body joint
X_TAPER = 285.0          # (old two-stage taper joint; kept only for reference)
X_PARALLEL = 200.0       # the sides are parallel up to here; from here ONE continuous curve closes the pod into the boom
X_END = 372.0            # rear end of the pod: the carbon boom leaves here
HW, HT = 40.0, 36.0      # half width at the widest / height of the top above the datum (the pod is ~80 x 70 mm, a rounded box)
FACE = dict(r_plan=14.0, r_side=12.0, top=25.5, bottom=-27.0)   # blunt face: rounded-rectangle front, corner radii
X_EGG = 48.0             # the nose is a round, egg-shaped end this long (round in plan view and in side view)
Z_KEEL = -34.0           # deepest point of the belly (at X_CHIN)
STEP = 2.0               # the upper body is this much narrower than the tub: the crease along the side
BOOM_Z = -5.0            # height of the tail boom axis: it leaves the pod a little below mid-height (as on the original)
X_T0, X_T1 = 526.0, 606.0   # tail mount (the part on the rear end of the boom)
X_CHIN = 140.0           # the belly reaches its full depth here
X_RISE = 160.0           # ... and starts to rise again here
X_HIGH = 150.0           # highest point of the arched top


def _sm(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def _nose(x, ln=None):
    """elliptic round-off of the nose: 0 at the nose tip, 1 from ln on."""
    ln = X_EGG if ln is None else ln
    u = min(max(x / ln, 0.0), 1.0)
    return sqrt(1 - (1 - u) ** 2)


def _tail(x, x0=None):
    """0 .. 1 along the closing rear part of the pod, from x0 (default: end of the full-width section) to X_END."""
    x0 = X_PARALLEL if x0 is None else x0
    return min(max((x - x0) / (X_END - x0), 0.0), 1.0)


def _round(xn, r):
    """quarter-circle round-off from the face: 0 at the face, 1 from r on (returns the inset factor 1 -> 0)."""
    u = min(max(xn, 0.0), r)
    return (r - sqrt(max(r * r - (r - u) ** 2, 0.0))) / r


def f_hw(x):
    """half width.  Plan view: a nearly square front with rounded corners, parallel sides to 200 mm, then the taper
    into the boom."""
    xn = x - X_FACE
    if xn < FACE["r_plan"]:
        return HW - FACE["r_plan"] * _round(xn, FACE["r_plan"])
    if x < X_PARALLEL:
        return HW
    return HW - (HW - 11.0) * _tail(x) ** 1.8            # one curve: starts tangent to the parallel sides


def f_step(x):
    """inset of the upper body at the crease; fades out at the nose and at the boom."""
    return max(0.15, STEP * _sm((x - X_FACE - 20.0) / 40.0) * (1 - _tail(x) ** 2))


def f_zc(x):
    """height of the crease along the side."""
    if x < X_FACE + 110.0:
        return -4 + 6 * _sm((x - X_FACE) / 110.0)
    return 2 + (BOOM_Z - 2) * _tail(x, X_FACE + 110.0) ** 1.8


def f_zt(x):
    """top: the blunt face ends in a rounded edge, the top rises gently to X_HIGH and falls to the boom."""
    xn = x - X_FACE
    r = FACE["r_side"]
    if xn < r:
        return FACE["top"] - r * _round(xn, r)
    if x < X_HIGH:
        return FACE["top"] + (HT - FACE["top"]) * _sm((xn - r) / (X_HIGH - X_FACE - r))
    return HT - (HT - BOOM_Z - 11.0) * _tail(x, X_HIGH) ** 3.5     # one curve from the highest point down to the boom


Z_B285 = Z_KEEL + 10.0


def f_zb(x):
    """belly: rounded lower edge of the face, then it drops to the deepest point at X_CHIN and rises in one long curve
    to the boom."""
    xn = x - X_FACE
    r = FACE["r_side"]
    if xn < r:
        return FACE["bottom"] + r * _round(xn, r)
    if x < X_CHIN:
        return FACE["bottom"] + (Z_KEEL - FACE["bottom"]) * _sm((xn - r) / (X_CHIN - X_FACE - r))
    if x < X_RISE:
        return Z_KEEL
    return Z_KEEL + (BOOM_Z - 11.0 - Z_KEEL) * _tail(x, X_RISE) ** 1.5   # one curve from the keel up to the boom


def f_n(x, lower=False):
    """superellipse exponents of the upper body / the lower tub: a rounded box (flat-ish top and bottom, near-vertical
    sides), rounder towards the boom."""
    b = 3.6 if lower else 3.0
    return b - (b - 2.5) * _tail(x) ** 2


def f_parts(x, n=28, off=0.0):
    """section as two open point lists (y, z): the upper body from the right crease over the top to the left one, and
    the tub from the left crease under the keel to the right one. The tub is f_step wider: that ledge is the crease."""
    wc, zc, zt, zb = f_hw(x) - off, f_zc(x), f_zt(x) - off, f_zb(x) + off      # off: the same section moved inward
    if off > 0:
        # inner sections: crease ledge 0.7 mm LOWER, so it never lies in the plane of the outer ledge.  (Higher would let
        # the wide inner tub poke out through the narrower outer upper body and open a slit along the whole crease.)
        zc -= 0.7
    wu = wc - f_step(x)
    eu, el = 2.0 / f_n(x), 2.0 / f_n(x, True)
    upper = [(wu * (1 if cos(t) >= 0 else -1) * abs(cos(t)) ** eu, zc + (zt - zc) * sin(t) ** eu) for t in (pi * k / n for k in range(n + 1))]
    lower = [(-wc * (1 if cos(t) >= 0 else -1) * abs(cos(t)) ** el, zc - (zc - zb) * sin(t) ** el) for t in (pi * k / n for k in range(n + 1))]
    upper[0], upper[-1] = (wu, zc), (-wu, zc)
    lower[0], lower[-1] = (-wc, zc), (wc, zc)
    return upper, lower


def m_dims(x):
    """tail mount: (half width, z top, z bottom, exponent)."""
    u = (x - X_T0) / (X_T1 - X_T0)
    a, b = _sm(u / 0.45), _sm((u - 0.45) / 0.55)
    return 8.5 + 4.5 * a - 2.0 * b, BOOM_Z + 8.5 + 4.5 * a - 1.0 * b, BOOM_Z - 8.5 - 10.5 * a + 2.0 * b, 2.5 + 0.5 * u


def _superellipse(hw, zt, zb, n_exp, n):
    e = 2.0 / n_exp
    zc, hh = (zt + zb) / 2, (zt - zb) / 2
    out = []
    for k in range(n):
        t = 2 * pi * k / n
        c, s = cos(t), sin(t)
        out.append((hw * (1 if c >= 0 else -1) * abs(c) ** e, zc + hh * (1 if s >= 0 else -1) * abs(s) ** e))
    return out


def m_section(x, n=72):
    return _superellipse(*m_dims(x), n)


def f_section(x, n=28):
    """closed loop of (y, z) points around the section."""
    u, lo = f_parts(x, n)
    return u + lo


def f_zb_at(x, y):
    """z of the pod underside at (x, y): the belly is curved across the width as well (lower superellipse)."""
    wc, zc, zb, n = f_hw(x), f_zc(x), f_zb(x), f_n(x, True)
    u = min(abs(y) / wc, 1.0)
    return zc - (zc - zb) * (1 - u ** n) ** (1 / n)


def f_halfwidth_at(x, z):
    """half width of the pod skin at height z."""
    wc, zc = f_hw(x), f_zc(x)
    if z >= zc:
        n, h, w = f_n(x), f_zt(x) - zc, wc - f_step(x)
    else:
        n, h, w = f_n(x, True), zc - f_zb(x), wc
    u = min(abs(z - zc) / h, 1.0)
    return w * (1 - u ** n) ** (1 / n)


# ---------------------------------------------------------------- lifting surfaces
class Surf:
    """straight-tapered surface with a NACA 4-digit style section."""

    def __init__(self, s0, s1, le0, le1, te0, te1, tc0, tc1, m=0.0, p=0.4, inc=0.0, wash=0.0, te_half=0.45, z0=0.0):
        self.s0, self.s1 = s0, s1                  # taper starts at s0 (constant inboard of it) and ends at s1
        self.le0, self.le1, self.te0, self.te1 = le0, le1, te0, te1
        self.tc0, self.tc1, self.m, self.p = tc0, tc1, m, p
        self.inc, self.wash, self.te_half = radians(inc), radians(wash), te_half
        self.z0 = z0                               # zl of the quarter-chord line (wing / stab: world z)

    def _u(self, s):
        return (min(max(abs(s), self.s0), self.s1 + 40) - self.s0) / (self.s1 - self.s0)

    def le(self, s):
        return self.le0 + (self.le1 - self.le0) * self._u(s)

    def te(self, s):
        return self.te0 + (self.te1 - self.te0) * self._u(s)

    def chord(self, s):
        return self.te(s) - self.le(s)

    def tc(self, s):
        return self.tc0 + (self.tc1 - self.tc0) * min(self._u(s), 1.0)

    def twist(self, s):
        """positive = nose down."""
        return -self.inc + self.wash * min(self._u(s), 1.0)

    def yt(self, x, s):
        t = self.tc(s)
        return 5 * t * (0.2969 * sqrt(x) - 0.1260 * x - 0.3516 * x ** 2 + 0.2843 * x ** 3 - 0.1036 * x ** 4) + self.te_half / self.chord(s) * x

    def yc(self, x):
        m, p = self.m, self.p
        if m == 0:
            return 0.0
        return m / p ** 2 * (2 * p * x - x * x) if x < p else m / (1 - p) ** 2 * (1 - 2 * p + 2 * p * x - x * x)

    def local(self, s, xc, side, off=0.0):
        """section point (x, zl) at chord fraction xc; side +1 upper / -1 lower; off moves the surface inward."""
        c, w = self.chord(s), self.twist(s)
        z = (self.yc(xc) + side * self.yt(xc, s)) * c - side * off
        dx = xc * c - 0.25 * c
        return self.le(s) + 0.25 * c + dx * cos(w) - z * sin(w), self.z0 + z * cos(w) + dx * sin(w)

    def surf(self, s, x, side, off=0.0):
        """zl of the upper(+1) / lower(-1) skin at span position s and absolute x."""
        c = self.chord(s)
        xc = min(max((x - self.le(s)) / c, 0.0), 1.0)
        for _ in range(4):
            xx, _z = self.local(s, xc, side, off)
            xc = min(max(xc + (x - xx) / c, 0.0), 1.0)
        return self.local(s, xc, side, off)[1]

    def zmid(self, s, x):
        return 0.5 * (self.surf(s, x, 1) + self.surf(s, x, -1))

    def thick(self, s, x):
        return self.surf(s, x, 1) - self.surf(s, x, -1)

    def section(self, s, n=30, scale=1.0, shift=0.0, at=None):
        """closed loop: upper TE -> LE -> lower TE as (x, s, zl).  scale / shift shrink the section and 'at' moves it
        along the span (tip caps)."""
        fr = [(1 - cos(pi * k / n)) / 2 for k in range(n + 1)]
        loop = [(x, 1) for x in reversed(fr)] + [(x, -1) for x in fr[1:]]
        pts = []
        xq = self.le(s) + 0.25 * self.chord(s)
        zq = self.zmid(s, xq)
        for xc, sd in loop:
            x, z = self.local(s, xc, sd)
            pts.append((xq + shift + (x - xq) * scale, s if at is None else at, zq + (z - zq) * scale))
        return pts


# wing: constant 170 mm chord through the fuselage stub, then straight taper to 120 mm at the tip joint
Y_STUB = 41.0                       # flat stub face on each side of the fuselage
AD_T = 1.4                          # PLA root rib thickness (one on the body, one on the wing)
Y_W = Y_STUB + 2 * AD_T             # wing root face
Y_SPLIT = 140.0                     # inner / outer wing panel joint = inboard end of the aileron
Y_TIP = 350.0                       # end of the straight taper (the leading edge curves back from Y_OUT on)
Y_OUT = 310.0                       # outer panel (with the aileron) / tip section joint
Z_WING = 9.0                        # height of the wing quarter-chord line
WING = Surf(Y_STUB, Y_TIP, 175.0, 183.0, 345.0, 333.0, 0.12, 0.11, m=0.03, p=0.40, inc=2.0, wash=1.5, z0=Z_WING)   # nearly constant chord: 170 -> 150 mm
AIL_HINGE = 0.75                    # aileron hinge line (chord fraction), outer panel only

# horizontal stabiliser (symmetric section, thick enough to take the elevator servo), hinge line at constant x
Y_SSTUB = 16.0
Y_STIP = 140.0
S_OUT = 112.0                       # stabiliser half (with the elevator) / tip section joint
Z_STAB = BOOM_Z - 11.0
X_SHINGE = 608.0
STAB = Surf(Y_SSTUB, Y_STIP, 550.0, 550.0, 640.0, 640.0, 0.14, 0.13, z0=Z_STAB)   # rectangular, 90 mm chord

# fin (symmetric section, fixed: yaw is done with differential thrust); s = world z
Z_FSTUB = BOOM_Z + 16.0
Z_FTIP = Z_FSTUB + 110.0
FIN = Surf(Z_FSTUB, Z_FTIP, 536.0, 588.0, 628.0, 662.0, 0.09, 0.09)             # swept on both edges, flat top


def ail_hinge_x(s):
    return WING.le(s) + AIL_HINGE * WING.chord(s)


def wing_z(y, x, side, off=0.0):
    """world z of the wing skin."""
    return WING.surf(y, x, side, off)


def wing_zmid(y, x):
    return WING.zmid(y, x)


Y_CURVE = 300.0                     # the leading edge starts to curve back here


def wing_tip_scale(y):
    """chord factor of the outer wing (1 inboard of Y_CURVE, 0.60 at the very end before the corner radius)."""
    u = min(max((abs(y) - Y_CURVE) / (SPAN / 2 - Y_CURVE), 0.0), 1.0)
    return 1 - 0.40 * u ** 2.0


def aero():
    """planform numbers: wing area (incl. the part through the fuselage and the tip caps), MAC, its leading edge."""
    n, S, c2, cx = 2000, 0.0, 0.0, 0.0
    half = SPAN / 2
    for k in range(n):
        y = (k + 0.5) * half / n
        c = WING.chord(min(y, Y_TIP))
        le = WING.le(min(y, Y_TIP))
        c, le = WING.chord(y), WING.le(y)
        f = wing_tip_scale(y)                           # shaped tip: the leading edge curves back, the trailing edge stays
        le, c = le + c * (1 - f), c * f
        S += c
        c2 += c * c
        cx += c * (le + 0.25 * c)
    dy = half / n
    return 2 * S * dy, c2 / S, cx / S


AREA, MAC, X_AC = aero()
X_LEMAC = X_AC - 0.25 * MAC
CG_FRAC = 0.29                       # recommended CG, fraction of MAC (neutral point of wing + tail is ~40 %)
X_CG = X_LEMAC + CG_FRAC * MAC
CG_RANGE = (X_LEMAC + 0.26 * MAC, X_LEMAC + 0.32 * MAC)
STAB_AREA = 2 * ((STAB.chord(Y_SSTUB) + STAB.chord(Y_STIP)) / 2 * (Y_STIP - Y_SSTUB) + Y_SSTUB * STAB.chord(Y_SSTUB))
FIN_AREA = (FIN.chord(Z_FSTUB) + FIN.chord(Z_FTIP)) / 2 * (Z_FTIP - Z_FSTUB)

if __name__ == "__main__":
    print("area %.2f dm2  MAC %.1f  LE(MAC) %.1f  CG %.1f (%.0f..%.0f)" % (AREA / 1e4, MAC, X_LEMAC, X_CG, *CG_RANGE))
    xs = STAB.le(Y_SSTUB) + 0.25 * STAB.chord(Y_SSTUB)
    print("stab %.2f dm2  Vh %.2f   fin %.2f dm2  Vv %.3f" % (STAB_AREA / 1e4, STAB_AREA * (xs - X_AC) / (AREA * MAC),
                                                         FIN_AREA / 1e4, FIN_AREA * (xs - X_AC) / (AREA * SPAN)))
    for y in (32, 36, 110, 200, 270, 350):
        print("wing y=%3d le %.1f chord %.1f  z at spar(221): %.2f .. %.2f  at 248: %.2f .. %.2f" % (
            y, WING.le(y), WING.chord(y), wing_z(y, 221, -1), wing_z(y, 221, 1), wing_z(y, 248, -1), wing_z(y, 248, 1)))
    for x in (0, 45, 170, 285, 300, 330, 350, 372):
        print("fus x=%3d hw %.1f z %.1f..%.1f n %.1f" % (x, f_hw(x), f_zb(x), f_zt(x), f_n(x)))
    for x in (526, 545, 562, 580, 606):
        print("mount x=%3d" % x, [round(v, 1) for v in m_dims(x)])
