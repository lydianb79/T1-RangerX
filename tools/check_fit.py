#!/usr/bin/env python3
"""Interference check: intersect every pair of mating parts (assembly position, from out/step) and report the
overlap volume. Everything should be ~0 mm3. (Tip caps are not checked: their plugs sit inside the vase parts,
which are solid in CAD and hollow when printed.)      .venv/bin/python tools/check_fit.py
"""
import glob
import os
import sys

import cadquery as cq

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAIRS = [("01_nose", "02_body_front"), ("02_body_front", "03_body_centre"), ("03_body_centre", "04_body_rear"), ("04_body_rear", "07_hatch_rear"),
         ("20_battery_plate", "03_body_centre"), ("18_wing_rib_R", "04_body_rear"), ("27_boom_socket", "21_fc_tray"),
         ("06_hatch_front", "02_body_front"), ("06_hatch_front", "01_nose"), ("29_hatch_handle", "06_hatch_front"), ("06_hatch_front", "07_hatch_rear"), ("06_hatch_front", "20_battery_plate"), ("07_hatch_rear", "04_body_rear"), ("07_hatch_rear", "03_body_centre"), ("07_hatch_rear", "02_body_front"), ("06_hatch_front", "07_hatch_rear"),
         ("19_bay_joiner", "02_body_front"), ("19_bay_joiner", "03_body_centre"), ("27_boom_socket", "03_body_centre"), ("27_boom_socket", "04_body_rear"),
         ("17_body_rib_R", "03_body_centre"), ("17_body_rib_R", "04_body_rear"), ("18_wing_rib_R", "17_body_rib_R"), ("18_wing_rib_R", "03_body_centre"),
         ("18_wing_rib_L", "03_body_centre"), ("18_wing_rib_R", "18_wing_rib_L"), ("18_wing_rib_R", "08_wing_inner_R"), ("18_wing_rib_R", "07_hatch_rear"),
         ("08_wing_inner_R", "09_wing_outer_R"), ("15_motor_mount_R", "08_wing_inner_R"),
         ("16_motor_plate_R", "15_motor_mount_R"), ("11_stab_R", "05_tail_mount"), ("11_stab_L", "05_tail_mount"), 
         ("12_fin", "05_tail_mount"), ("22_elevator_joiner", "05_tail_mount"), ("22_elevator_joiner", "11_stab_R"),
         ("22_elevator_joiner", "11_stab_L"), ("30_horn_backplate_x3", "09_wing_outer_R"), ("31_servo_cover_R", "09_wing_outer_R"), ("31_servo_cover_R", "08_wing_inner_R"), ("32_servo_cover_elev", "11_stab_R"), ("32_servo_cover_elev", "05_tail_mount"), ("23_horn_x3", "08_wing_inner_R"), ("20_battery_plate", "02_body_front"), ("20_battery_plate", "03_body_centre"),
         ("20_battery_plate", "19_bay_joiner"), ("21_fc_tray", "03_body_centre"), 
         ("12_fin", "11_stab_R"), ("08_wing_inner_R", "03_body_centre"), ("18_wing_rib_R", "27_boom_socket"), ("21_fc_tray", "18_wing_rib_L"), ("28_o4lite_cam_mount", "01_nose")]


def load(name):
    f = glob.glob(os.path.join(ROOT, "out", "step", name + "_*.step"))
    assert f, name
    return cq.importers.importStep(f[0]).val()


def main():
    cache, bad = {}, 0
    for a, b in PAIRS:
        for n in (a, b):
            if n not in cache:
                cache[n] = load(n)
        try:
            v = cache[a].intersect(cache[b]).Volume()
        except Exception as e:                       # noqa: BLE001
            v = float("nan")
        flag = "" if v < 25.0 else "   <-- overlap"
        bad += v >= 25.0 or v != v
        print("%-20s x %-20s %9.2f mm3%s" % (a, b, v, flag))
    print("%d pair(s) with overlap" % bad)
    return bad


if __name__ == "__main__":
    sys.exit(1 if main() else 0)
