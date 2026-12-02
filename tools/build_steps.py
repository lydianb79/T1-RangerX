#!/usr/bin/env python3
"""Build preview/build.html: the illustrated step-by-step assembly guide.

Each step shows the real CAD parts: what is already built in grey, the parts added in this step in
colour, sliding into place, with labels.   Run after cad/rangerx.py:  .venv/bin/python tools/build_steps.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "cad"))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import geom as G  # noqa: E402
import meshes  # noqa: E402

CG = round(G.X_CG - G.X_FACE)        # given from the nose face


def wing(t):
    return ["08_wing_inner_" + t, "09_wing_outer_" + t, "10_wing_tip_" + t, "18_wing_rib_" + t, "keys_split_" + t, "pins_" + t,
            "15_motor_mount_" + t, "16_motor_plate_" + t, "motor_" + t, "esc_" + t, "servo_ail_" + t, "pushrod_ail_" + t,
            "23_horn_x3" if t == "R" else "horn_ail_L", "30_horn_backplate_x3" if t == "R" else "backplate_ail_L", "31_servo_cover_" + t]


POD = ["01_nose", "02_body_front", "03_body_centre", "04_body_rear", "19_bay_joiner", "27_boom_socket",
       "17_body_rib_R", "17_body_rib_L", "26_belly_skid"]
TAIL = ["05_tail_mount", "11_stab_R", "11_stab_L", "12_fin", "13_stab_tip_R", "13_stab_tip_L", "14_fin_tip", "stab_rod", "fin_rod",
        "keys_stab", "key_fin", "22_elevator_joiner", "horn_elev", "backplate_elev", "servo_elev", "pushrod_elev", "32_servo_cover_elev", "boom"]
BAY = ["28_o4lite_cam_mount", "camera", "vtx", "20_battery_plate", "battery", "21_fc_tray", "fc"]
LIDS = ["06_hatch_front", "29_hatch_handle", "07_hatch_rear", "magnets", "gps"]
W1 = ["08_wing_inner_R", "09_wing_outer_R", "10_wing_tip_R", "keys_split_R"]

# step: title, text, parts list for the "you need" line, base = already built, new = {part: vector it arrives from},
# cam = (azimuth, elevation, distance, target), labels = [(part, text)]
STEPS = [
    dict(title="Join the pod",
         text="The body sections are a single thin skin with solid frames at the joints – handle them gently until they are glued. "
              "Glue the U-shaped bay joiner into the frame of the front body so that half of it sticks out, then push the centre body over it with glue on the face. "
              "The rear body has a ring that slides inside the skin of the centre body: glue on the ring, push it in. No jig needed.",
         need=["Body FRONT, CENTRE, REAR (Body project)", "Bay joiner (Hard-parts project, plate 2)", "Medium CA"],
         base=["03_body_centre"], new={"02_body_front": (-70, 0, 0), "19_bay_joiner": (-35, 0, 0), "04_body_rear": (70, 0, 0)},
         cam=(232, 28, 760, (210, 0, 0)),
         labels=[("02_body_front", "Body front"), ("19_bay_joiner", "Bay joiner (PLA)"), ("03_body_centre", "Body centre"), ("04_body_rear", "Body rear – ring slides in")]),
    dict(title="Nose and boom socket",
         text="Push the nose on: its ring slides inside the skin of the front body and centres it. Glue the PLA boom socket into the hole at the rear with epoxy "
              "until the red collar touches the pod – clamp ears pointing straight up.",
         need=["Nose (Body project, plate 1)", "Boom socket (Hard-parts project, plate 2)", "CA, 5-min epoxy"],
         base=["02_body_front", "03_body_centre", "04_body_rear", "19_bay_joiner"], new={"01_nose": (-70, 0, 0), "27_boom_socket": (110, 0, 0)},
         cam=(225, 26, 900, (200, 0, 0)),
         labels=[("01_nose", "Nose"), ("27_boom_socket", "Boom socket – ears up")]),
    dict(title="Body ribs and skid",
         text="Glue a PLA body rib onto each flat wing stub; the two bosses drop into the round pockets. Stick the TPU skid under the belly with UHU Por so it can be replaced.",
         need=["Body rib RIGHT + LEFT (plate 2)", "Belly skid (TPU project)", "CA, UHU Por"],
         base=["01_nose", "02_body_front", "03_body_centre", "04_body_rear", "27_boom_socket"],
         new={"17_body_rib_R": (0, 70, 0), "17_body_rib_L": (0, -70, 0), "26_belly_skid": (0, 0, -60)},
         cam=(238, -12, 900, (215, 0, 0)),
         labels=[("17_body_rib_R", "Body rib"), ("17_body_rib_L", "Body rib"), ("26_belly_skid", "TPU skid")]),
    dict(title="Build each wing: two panels and the tip",
         text="Glue two joint keys upright into the top of the inner panel, put glue on the face (not behind the hinge line!) and push the outer panel on. "
              "The tip section has a plug that drops into the open end of the outer panel – glue it ahead of the hinge line only. The aileron is still attached by its top skin, so everything lines up by itself. Same for the left wing.",
         need=["Inner + outer wing (Wings project)", "Wing tip section (Body project, tips plate)", "2 joint keys per wing", "Medium CA"],
         base=["08_wing_inner_R"], new={"09_wing_outer_R": (0, 80, 0), "keys_split_R": (0, 40, 0), "10_wing_tip_R": (0, 140, 0)},
         cam=(250, 36, 900, (250, 200, 10)),
         labels=[("08_wing_inner_R", "Inner wing"), ("keys_split_R", "2 keys"), ("09_wing_outer_R", "Outer wing"), ("10_wing_tip_R", "Tip section (fixed)")]),
    dict(title="Wing rib with its locking tongue",
         text="Press two root pins into the PLA wing rib and glue the rib onto the wing root: the pins drop into the two round sockets. "
              "The tongue points away from the wing. The small pointer under the rib marks the centre of gravity.",
         need=["Wing rib (plate 2) – R and L are different", "2 root pins", "Medium CA"],
         base=W1, new={"18_wing_rib_R": (0, -60, 0), "pins_R": (0, -30, 0)},
         cam=(205, 22, 560, (250, 40, 10)),
         labels=[("18_wing_rib_R", "Wing rib + tongue"), ("pins_R", "2 root pins")]),
    dict(title="Free the aileron and hinge it",
         text="Cut through the top skin along the red line with a sharp knife – the V-groove underneath guides the blade. Sand both edges until the aileron moves freely, "
              "then hinge it with a strip of tape along the top. Horn: open the top skin over the stem pocket with a knife tip, push the horn in from below, snap the backplate on from the top, trim the stem, a drop of CA.",
         need=["Sharp knife, sanding block", "Hinge tape 19 mm", "Control horn + backplate (plate 3)", "CA"],
         base=W1 + ["18_wing_rib_R"], new={"cut_aileron_R": (0, 0, 0), "23_horn_x3": (0, 0, -40), "30_horn_backplate_x3": (0, 0, 30)},
         cam=(290, 40, 620, (285, 275, 10)),
         labels=[("cut_aileron_R", "Cut here, then tape"), ("23_horn_x3", "Horn from below"), ("30_horn_backplate_x3", "Backplate snaps on")]),
    dict(title="Motor mount, motor and ESC",
         text="Slide the short motor mount over the leading edge until the small diamond on its saddle clicks into the diamond in the wing underside; glue with UHU Por or foam-safe CA. "
              "Screw the motor to the motor plate from behind, then the plate to the mount with two M2 self-tapping screws through its ears. "
              "The ESC goes in through the belly hatch and lies under the wing; its leads run back into the wing trough.",
         need=["Motor mount + motor plate (plate 1)", "Motor, ESC 20 A", "2 × M2 × 10 self-tapping", "UHU Por"],
         base=W1 + ["18_wing_rib_R"], new={"15_motor_mount_R": (-55, 0, -10), "16_motor_plate_R": (-80, 0, -10), "motor_R": (-105, 0, -10), "esc_R": (0, 0, -50)},
         cam=(215, -18, 520, (185, 110, 0)),
         labels=[("15_motor_mount_R", "Motor mount"), ("16_motor_plate_R", "Motor plate"), ("motor_R", "Motor + prop"), ("esc_R", "ESC (through the hatch)")]),
    dict(title="Aileron servo and wiring",
         text="Centre the servo. Lay it on its side in the pocket, output shaft towards the tip, arm pointing down. Lay the servo lead and the ESC leads in the open trough to the root "
              "and close the trough with tape. Fit the pushrod, then put the PLA servo cover over the pocket – the arm swings in its slot – and fix it with a few dots of UHU Por or clear tape so it can come off again.",
         need=["9 g servo", "Pushrod Ø1.2 mm with Z-bend + clevis", "Servo cover (Hard-parts project, plate 3)", "Hot glue, tape, UHU Por"],
         base=W1 + ["18_wing_rib_R", "15_motor_mount_R", "16_motor_plate_R", "motor_R", "esc_R", "23_horn_x3", "30_horn_backplate_x3"], new={"servo_ail_R": (0, 0, -55), "pushrod_ail_R": (0, 0, -35), "31_servo_cover_R": (0, 0, -80)},
         cam=(240, -38, 700, (245, 190, 0)),
         labels=[("servo_ail_R", "Servo"), ("pushrod_ail_R", "Pushrod"), ("23_horn_x3", "Horn"), ("31_servo_cover_R", "Servo cover")]),
    dict(title="Tail: stabiliser and fin on the mount",
         text="Push the 160 mm rod through the tail mount and glue a flat key into each side. Slide both stabiliser halves on (the one with the servo pocket goes on the right) and glue. "
              "Glue the 50 mm rod and a key into the top and push the fin on. The fixed tip sections plug into the open ends.",
         need=["Tail mount (Body project)", "Stabiliser R + L, fin (Wings project)", "2 tip sections + fin cap", "CF rod Ø3: 160 + 50 mm", "3 joint keys", "CA"],
         base=["05_tail_mount"], new={"stab_rod": (0, 0, -45), "keys_stab": (0, 0, -25), "11_stab_R": (0, 70, 0), "11_stab_L": (0, -70, 0), "fin_rod": (0, 0, 50),
                                      "key_fin": (0, 0, 30), "12_fin": (0, 0, 85), "13_stab_tip_R": (0, 115, 0), "13_stab_tip_L": (0, -115, 0), "14_fin_tip": (0, 0, 125)},
         cam=(232, 26, 760, (580, 0, 50)),
         labels=[("05_tail_mount", "Tail mount"), ("11_stab_R", "Stabiliser right (servo)"), ("11_stab_L", "Stabiliser left"), ("12_fin", "Fin (fixed)"), ("stab_rod", "Rod 160 mm"), ("fin_rod", "Rod 50 mm")]),
    dict(title="Elevator, servo and boom",
         text="Cut both elevator halves free along the red lines and tape-hinge them on top. Glue the flat joiner bar into the slots of both halves so they move as one, and clip a horn with its backplate into the right half. "
              "Servo into the pocket under the right half, lead through the trough and up into the mount. Thread the lead through the carbon tube, then glue the tube into the mount with the fin exactly vertical.",
         need=["Elevator joiner, horn + backplate (plates 2 + 3)", "9 g servo + 45 cm extension", "CF tube Ø10 × 8, 273 mm", "Tape, CA, epoxy"],
         base=["05_tail_mount", "11_stab_R", "11_stab_L", "12_fin", "13_stab_tip_R", "13_stab_tip_L", "14_fin_tip"],
         new={"cut_elevator_R": (0, 0, 0), "cut_elevator_L": (0, 0, 0), "22_elevator_joiner": (50, 0, 0), "horn_elev": (0, 0, -35), "backplate_elev": (0, 0, 30), "servo_elev": (0, 0, -55),
              "pushrod_elev": (0, 0, -35), "32_servo_cover_elev": (0, 0, -70), "boom": (-90, 0, 0)},
         cam=(60, -28, 760, (560, 0, 10)),
         labels=[("cut_elevator_R", "Cut, then tape"), ("22_elevator_joiner", "Joiner bar"), ("servo_elev", "Elevator servo"), ("horn_elev", "Horn"), ("boom", "Carbon boom")]),
    dict(title="Fit the tail",
         text="Feed the servo lead through the socket into the bay and slide the boom in until it stops at the lip. Sight along the pod: fin vertical, stabiliser level. "
              "Tighten the M3 clamp screw. To remove the tail: unplug the lead, loosen the screw, pull.",
         need=["Finished tail on its boom", "M3 × 16 screw"],
         base=POD, new=dict([(n, (150, 0, 0)) for n in TAIL] + [("clamp_screw", (0, -40, 30))]),
         cam=(240, 24, 1300, (360, 0, 30)),
         labels=[("boom", "Slide in to the stop"), ("clamp_screw", "M3 clamp screw"), ("12_fin", "Fin vertical")]),
    dict(title="Electronics bay",
         text="Camera into the nose pocket with two M2 screws through the sides – an O4 Lite camera goes into the TPU cradle first, then cradle and camera into the pocket. "
              "Glue the battery plate and the FC tray onto the two floor rails (the plate only between its strap slots). VTX / air unit behind the nose under the intake louvres, flight controller on the tray under the rear hatch, battery on the plate.",
         need=["Battery plate, FC tray (plate 2)", "O4 Lite cradle (TPU project) if needed", "Camera, VTX, flight controller, receiver, GPS", "Battery strap, velcro"],
         base=POD, new={"28_o4lite_cam_mount": (-45, 0, 0), "camera": (-85, 0, 0), "vtx": (0, 0, 90), "20_battery_plate": (0, 0, 70), "battery": (0, 0, 130), "21_fc_tray": (0, 0, 70), "fc": (0, 0, 110)},
         cam=(218, 40, 820, (160, 0, 10)),
         labels=[("camera", "Camera"), ("28_o4lite_cam_mount", "O4 Lite cradle (TPU)"), ("vtx", "VTX / air unit"), ("20_battery_plate", "Battery plate"), ("battery", "Battery"), ("21_fc_tray", "FC tray"), ("fc", "Flight controller")]),
    dict(title="Hatches",
         text="The hatches are the domed top of the pod; the rear one covers the wing roots. Glue the carry handle into the two slots of the front hatch. Press four Ø5 × 2 magnets into the deck bridge and two into the end plate of each hatch – check polarity first. "
              "The front hatch slides with its thin tongue under the hood of the nose, the rear hatch under the skin of the rear body; both snap down onto the bridge in the middle.",
         need=["Hatch FRONT + REAR (Body project)", "Carry handle (Hard-parts project, plate 2)", "8 magnets Ø5 × 2", "CA"],
         base=POD + BAY, new={"06_hatch_front": (-25, 0, 70), "29_hatch_handle": (-25, 0, 105), "07_hatch_rear": (25, 0, 70), "magnets": (0, 0, 25), "gps": (0, 0, 40)},
         cam=(222, 34, 820, (180, 0, 20)),
         labels=[("06_hatch_front", "Front hatch – tongue under the nose hood"), ("07_hatch_rear", "Rear hatch"), ("magnets", "Magnets"), ("gps", "GPS")]),
    dict(title="Fit the wings",
         text="Slide the 540 mm spar through the pod. Push each wing onto it while feeding its plugs through the window into the bay; the tongue goes through the slot. "
              "Under the rear hatch the two tongues overlap: one M3 screw through both locks both wings. Plug in the XT30 and servo leads.",
         need=["Both finished wings", "CF tube Ø8 × 6, 540 mm", "M3 × 10 screw"],
         base=POD + BAY + TAIL + ["06_hatch_front"],
         new=dict([("spar", (0, 0, 0))] + [(n, (0, 130, 0)) for n in wing("R")] + [(n, (0, -130, 0)) for n in wing("L")] + [("lock_screw", (0, 0, 80))]),
         cam=(222, 30, 1700, (300, 0, 10)),
         labels=[("spar", "Spar"), ("08_wing_inner_R", "Slide on"), ("08_wing_inner_L", "Slide on"), ("lock_screw", "One M3 screw locks both")]),
    dict(title="Balance it",
         text="Battery in, hatches on. Balance the model on two fingertips at the pointers under the wing roots, %d mm behind the nose face. "
              "Slide the battery until it sits level or slightly nose-down; never fly it tail-heavy." % CG,
         need=["Finished model"],
         base=POD + BAY + TAIL + LIDS + ["spar", "lock_screw", "clamp_screw"] + wing("R") + wing("L"), new={"cg_marks": (0, 0, -40)},
         cam=(214, -30, 1500, (300, 0, 0)),
         labels=[("cg_marks", "CG pointers – %d mm from the nose face" % CG)]),
]


def main():
    with open(os.path.join(ROOT, "out", "parts.json")) as f:
        data = json.load(f)
    parts = {}
    for p in data["parts"]:
        parts[p["name"].lstrip("_")] = dict(color=[0.96, 0.62, 0.14], pos=p["pos"], idx=p["idx"], nrm=p.get("nrm"))
    for d in meshes.extras(data["geo"]["layout"]):
        parts[d["name"]] = dict(color=d["color"], pos=d["pos"], idx=d["idx"])
    used = set()
    for s in STEPS:
        for n in list(s["base"]) + list(s["new"]):
            assert n in parts, n
            used.add(n)
        assert not set(s["base"]) & set(s["new"]), (s["title"], set(s["base"]) & set(s["new"]))
    out = []
    for n in sorted(used):
        p = parts[n]
        xs, ys, zs = p["pos"][0::3], p["pos"][1::3], p["pos"][2::3]
        out.append(dict(name=n, color=p["color"], pos=p["pos"], idx=p["idx"], **({"nrm": p["nrm"]} if p.get("nrm") else {}),
                        c=[round((min(a) + max(a)) / 2, 1) for a in (xs, ys, zs)], top=round(max(zs), 1)))
    steps = [dict(title=s["title"], text=s["text"], need=s["need"], base=s["base"], new={k: list(v) for k, v in s["new"].items()},
                  cam=[s["cam"][0], s["cam"][1], s["cam"][2], list(s["cam"][3])], labels=[list(l) for l in s["labels"]]) for s in STEPS]
    with open(os.path.join(ROOT, "tools", "steps_template.html")) as f:
        html = f.read()
    html = html.replace("/*DATA*/null", json.dumps(dict(parts=out, steps=steps), separators=(",", ":"), ensure_ascii=False))
    with open(os.path.join(ROOT, "preview", "build.html"), "w") as f:
        f.write(html)
    print("preview/build.html  %.1f MB, %d steps, %d parts" % (len(html) / 1e6, len(steps), len(out)))


if __name__ == "__main__":
    main()
