"""Mass + centre-of-gravity estimate from out/parts.json, the slicer results and the hardware list.

Printed parts: if out/sliced.json exists (written by tools/make_bambu_projects.py) the weights are Bambu Studio's
own filament figures per plate, shared between the parts on a plate in proportion to the simple model below.
  LW-PLA      : 1 wall at ~50 % flow (foamed) + 4 % gyroid infill
  LW-PLA-VASE : spiral vase, 1 wall, rib slits count as two walls
  PLA / TPU   : mostly solid small parts
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import geom as G  # noqa: E402
import params as P  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# name, grams, x position (mm from the nose face)
HARDWARE = [
    ("O4 Lite camera + cradle", 4.0, G.X_FACE + 12),
    ("O4 Lite air unit + antenna", 10.0, G.X_FACE + 45),
    ("Flight controller + PDB", 22.0, 256),
    ("GPS + receiver", 13.0, 225),
    ("Wiring, XT60 / XT30 / servo leads", 28.0, 225),
    ("2 motors (14xx - 20xx)", 34.0, G.WING.le(P.NAC["y"]) - P.NAC["ahead"] - 11),
    ("2 props 5 in + nuts", 9.0, G.WING.le(P.NAC["y"]) - P.NAC["ahead"] - 21),
    ("2 ESC 20 A (in the nacelles)", 16.0, 170),
    ("2 aileron servos 9 g", 20.0, P.W_SERVO["x0"] + 16),
    ("Elevator servo 9 g + 45 cm lead", 13.0, P.S_SERVO["x0"] + 16),
    ("Wing spar, CF tube 8x6x540", 19.0, P.SPAR["x"]),
    ("Tail boom, CF tube 10x8x280", 12.5, (P.BOOM["x0"] + P.BOOM["x1"]) / 2),
    ("Tail rods, CF 3 mm", 2.8, 565),
    ("Pushrods + clevises (wing)", 5.0, 265),
    ("Elevator pushrod + clevis", 2.5, 595),
    ("Screws, magnets", 8.0, 200),
    ("Glue, hinge tape, leading-edge tape", 16.0, 300),
    ("Velcro + battery strap", 8.0, 120),
]
BATTERY = dict(name="4S 1500 mAh LiPo (80 x 35 x 30 mm)", g=170.0)

PLA, TPU = 1.24, 1.21


def model_mass(r):
    n, m = r["name"], r["material"]
    if m == "LW-PLA-VASE":
        return r["area_cm2"] * 0.0256
    if m == "LW-PLA":
        return r["area_cm2"] * 0.030 + r["volume_cm3"] * 0.040
    if m == "TPU":
        return r["volume_cm3"] * TPU
    if "motor_mount" in n:
        return r["volume_cm3"] * 0.80 * PLA
    return r["volume_cm3"] * 0.95 * PLA


def printed_masses(report):
    est = {r["name"]: model_mass(r) * (r.get("qty") or 1) for r in report}
    src = "model"
    path = os.path.join(ROOT, "out", "sliced.json")
    if os.path.exists(path):
        with open(path) as f:
            plates = json.load(f)
        for pl in plates:
            names = [n for n in pl["parts"] if n in est]
            tot = sum(est[n] for n in names)
            if names and tot > 0 and pl.get("grams"):
                for n in names:
                    est[n] = est[n] / tot * pl["grams"]
                src = "sliced"
    return est, src


def compute(data, battery_x=None):
    est, src = printed_masses(data["report"])
    rows = [(r["name"], est[r["name"]], r["cx"], r["material"]) for r in data["report"]]
    printed = sum(m for _, m, _, _ in rows)
    by_mat = {}
    for _, m, _, mat in rows:
        by_mat[mat] = by_mat.get(mat, 0.0) + m
    items = [(n, m, x) for n, m, x, _ in rows] + HARDWARE
    m0 = sum(m for _, m, _ in items)
    mom0 = sum(m * x for _, m, x in items)
    bg = BATTERY["g"]
    total = m0 + bg
    x_cg = data["geo"]["x_cg"]
    bat_x = (x_cg * total - mom0) / bg                        # battery centre needed for the target CG
    bat_now = battery_x if battery_x is not None else P.BAT["x0"] + P.BAT["l"] / 2
    cg_now = (mom0 + bg * bat_now) / total
    return dict(rows=[[n, round(m, 1), round(x)] for n, m, x in items], printed=round(printed, 1), source=src,
                by_material={k: round(v, 1) for k, v in by_mat.items()}, hardware=round(sum(m for _, m, _ in HARDWARE), 1),
                dry=round(m0, 1), total=round(total), battery_g=bg, battery=BATTERY["name"], x_cg=x_cg,
                bat_centre_needed=round(bat_x, 1), bat_centre_design=bat_now, cg_design=round(cg_now, 1),
                cg_dry=round(mom0 / m0, 1), wing_loading=round(total / data["geo"]["area_dm2"], 1))


if __name__ == "__main__":
    with open(os.path.join(ROOT, "out", "parts.json")) as f:
        d = json.load(f)
    r = compute(d)
    for n, m, x in r["rows"]:
        print("%-40s %6.1f g  @ %4d mm" % (n, m, x))
    print({k: v for k, v in r.items() if k != "rows"})
