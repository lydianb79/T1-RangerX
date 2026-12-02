#!/usr/bin/env python3
"""Write BUILD_GUIDE.md. All numbers (sizes, CG, slicer times and weights, mass budget) are read from the CAD
parameters, out/parts.json and out/sliced.json, so the guide always matches the files.

    .venv/bin/python tools/build_guide.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "cad"))
import geom as G  # noqa: E402
import params as P  # noqa: E402
import massprops as MP  # noqa: E402

PROJECT_FILES = {
    "1_Wings-Tail_LW-PLA_spiral-vase": "LW-PLA, spiral vase mode",
    "2_Body_LW-PLA_normal": "LW-PLA, normal mode (single-skin pod; 1 wall + 4 % infill elsewhere)",
    "3_Hard-parts_PLA": "PLA (PETG is better for the nacelles)",
    "4_Skid-CamMount_TPU": "TPU 95A",
}


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def main():
    with open(os.path.join(ROOT, "out", "parts.json")) as f:
        data = json.load(f)
    geo, rep = data["geo"], {r["name"]: r for r in data["report"]}
    sliced = []
    sp = os.path.join(ROOT, "out", "sliced.json")
    if os.path.exists(sp):
        with open(sp) as f:
            sliced = json.load(f)
    m = MP.compute(data)
    lay = geo["layout"]
    xf = geo.get("x_face", 0.0)                     # every position in the guide is given from the nose face
    cg, cg0, cg1 = round(geo["x_cg"] - xf), round(geo["cg_range"][0] - xf), round(geo["cg_range"][1] - xf)

    def hours(t):
        h = mi = 0
        for tok in t.split():
            if tok.endswith("h"):
                h = int(tok[:-1])
            elif tok.endswith("m"):
                mi = int(tok[:-1])
            elif tok.endswith("d"):
                h += 24 * int(tok[:-1])
        return h + mi / 60

    total_h = sum(hours(s["time"]) for s in sliced)
    proj_rows = []
    for key, desc in PROJECT_FILES.items():
        first = True
        for s in sorted((s for s in sliced if s["project"] == key), key=lambda s: s["index"]):
            proj_rows.append(["`RangerX_%s`" % key if first else "", s["index"], s["plate"], s["time"].replace("s", " s").split(" s")[0].rsplit(" ", 1)[0] if s["time"].count(" ") > 1 else s["time"],
                              "%.1f g" % s["grams"] if s["grams"] else "?"])
            first = False
    vase_rows = [[s["plate"], s["vase"].replace("vase: ", "")] for s in sliced if s.get("vase")]

    def size(n):
        r = rep[n]
        return "%.0f × %.0f" % (max(r["print_x"], r["print_y"]), min(r["print_x"], r["print_y"])), "%.0f" % r["print_h"]

    def prow(n, note, label=None):
        s, h = size(n)
        return ["`%s`" % (label or n), s, h, note]

    mass_rows = []
    groups = [("Pod: nose, three body sections, two hatches", ("01_", "02_", "03_", "04_", "06_", "07_")),
              ("Wing panels (4) and tip caps (2)", ("08_", "09_", "10_")),
              ("Tail: mount, stabiliser halves, fin, tip caps", ("05_", "11_", "12_", "13_", "14_")),
              ("Motor mounts and motor plates", ("15_", "16_")),
              ("Root ribs, boom socket", ("17_", "18_", "27_")),
              ("Other small PLA parts, TPU skid and camera cradle", ("19_", "20_", "21_", "22_", "23_", "24_", "25_", "26_", "28_"))]
    printed_rows = {n: g for n, g, _ in m["rows"]}
    for label, pre in groups:
        mass_rows.append([label, "%.0f" % sum(g for n, g in printed_rows.items() if n.startswith(pre))])
    mass_rows.append(["**Printed total**", "**≈ %.0f**" % m["printed"]])
    carbon = sum(g for n, g, _ in MP.HARDWARE if "CF" in n)
    mass_rows.append(["Carbon (spar, boom, rods)", "%.0f" % carbon])
    mass_rows.append(["Motors, props, ESCs, servos, FC, video, GPS, wiring", "%.0f" % (m["hardware"] - carbon - sum(g for n, g, _ in MP.HARDWARE if n.startswith(("Screws", "Glue", "Velcro", "Pushrods", "Elevator pushrod"))))])
    mass_rows.append(["Screws, magnets, pushrods, glue, tape, velcro", "%.0f" % sum(g for n, g, _ in MP.HARDWARE if n.startswith(("Screws", "Glue", "Velcro", "Pushrods", "Elevator pushrod")))])
    mass_rows.append(["Battery (%s)" % m["battery"], "%.0f" % m["battery_g"]])
    mass_rows.append(["**Flying weight**", "**≈ %d**" % m["total"]])
    bat0 = m["bat_centre_needed"] - P.BAT["l"] / 2 - xf

    src = "Bambu Studio's filament figures" if m["source"] == "sliced" else "a simple wall-and-infill model (the projects have not been sliced yet)"
    g = dict(span=int(geo["span"]), length=int(geo["length"]), area=geo["area_dm2"], total=m["total"], printed=round(m["printed"]), wl=m["wing_loading"],
             cg=cg, cg0=cg0, cg1=cg1, hours=round(total_h), proud="%.1f" % lay["elev_servo_proud"], bat_room="%.0f" % lay["bat_room_under_spar"],
             bat_g=round(m["battery_g"]), prop_gap="%.0f" % lay["prop_gap"], bat0=round(bat0), bat1=round(bat0 + P.BAT["l"]), src=src,
             spar_l=int(2 * P.SPAR["half"]), boom_l=int(P.BOOM["x1"] - P.BOOM["x0"]), stab_rod=int(2 * P.STAB_ROD["half"]),
             fin_rod=int(P.FIN_ROD["z1"] - P.FIN_ROD["z0"]), stab_area=geo["stab_dm2"], fin_area=geo["fin_dm2"])

    md = TEMPLATE
    md = md.replace("{{PROJECTS}}", table(["Project", "Plate", "Content", "Time", "Filament"], proj_rows) if proj_rows else "_Run `tools/make_bambu_projects.py` first._")
    md = md.replace("{{VASE_CHECK}}", table(["Plate", "Bambu Studio g-code check"], vase_rows) if vase_rows else "")
    md = md.replace("{{VASE_PARTS}}", table(["File", "Size on bed (mm)", "Height", "Notes"], [
        prow("08_wing_inner_R", "Stands on the root. Carries the motor mount; open wire trough in the underside", "08_wing_inner_R / _L"),
        prow("09_wing_outer_R", "Stands on the joint face. The whole trailing edge of this panel is the aileron (printed in place); servo pocket in the underside", "09_wing_outer_R / _L"),
        prow("11_stab_R", "Stands on the root. The whole trailing edge is the elevator (printed in place). **R has the servo pocket, L has not**", "11_stab_R / _L"),
        prow("12_fin", "Stands on the root. Fixed fin, no rudder")]))
    md = md.replace("{{LW_PARTS}}", table(["File", "Size on bed (mm)", "Height", "Notes"], [
        prow("01_nose", "Stands on the nose face. 2 walls: it is the bumper"),
        prow("02_body_front", "Single skin. Stands on its rear face (frame and deck bridge on the bed)"),
        prow("03_body_centre", "Single skin. Stands on its **front** face (frame on the bed)"),
        prow("04_body_rear", "Single skin. Stands on its front face (bulkhead and ring on the bed)"),
        prow("05_tail_mount", "Stands on its front face. 2 walls, 6 % infill"),
        prow("06_hatch_front", "Domed top of the front pod, single skin. Stands on its rear end plate"), prow("07_hatch_rear", "Domed shell, single skin. Stands on its end plate"),
        prow("10_wing_tip_R", "Fixed outer wing section with the curved tip. Plug down", "10_wing_tip_R / _L"), prow("13_stab_tip_R", "Fixed outer stabiliser section. Plug down", "13_stab_tip_R / _L"),
        prow("14_fin_tip", "Plug down, 2 walls")]))
    for k, v in g.items():
        md = md.replace("{{%s}}" % k, str(v))
    md = md.replace("{{MASS}}", table(["Group", "g"], mass_rows))
    assert "{{" not in md, md[md.index("{{"):md.index("{{") + 40]
    with open(os.path.join(ROOT, "BUILD_GUIDE.md"), "w") as f:
        f.write(md)
    print("BUILD_GUIDE.md written (%d lines); flying weight %d g, printing %.0f h" % (md.count("\n"), m["total"], total_h))


TEMPLATE = """# RangerX 730 – print & build guide

A 3D-printable twin-motor FPV plane in the layout and size of the HEE WING T-1 Ranger: 730 mm span, rounded teardrop pod
shaped as a rounded box: blunt rounded-rectangle nose face with the camera in a recessed window, a flush vent grille
on top of the nose, two domed hatches on top (the front one with a carry handle), a deep curved belly, the boom leaving at mid-height, wing on top, inset ailerons and
elevators, shaped wing tips, short motor mounts right at the leading edge, bare
tail boom, fixed fin, elevator servo at the tail, yaw by differential thrust. Own CAD, drawn for
printing in LW-PLA – not a copy of the foam mouldings, and not affiliated with HEE WING. Sized for the Bambu Lab A1
(256 × 256 × 256 mm).

> **Status: untested design.** The CAD is complete, every mating pair of parts has been checked for interference, and
> every plate has been sliced with Bambu Studio for the A1 (the vase-mode parts print as one unbroken line on every
> layer, see the table in section 3). Nothing has been printed or flown yet. Weights come from the slicer, the CG is calculated. Print the test
> piece in section 3 first and treat the first flights as test flights.

| | |
|---|---|
| Wingspan / length | {{span}} / {{length}} mm |
| Wing area | {{area}} dm² (stabiliser {{stab_area}} dm², fin {{fin_area}} dm²) |
| Estimated flying weight | ≈ {{total}} g with a {{bat_g}} g battery (printed parts ≈ {{printed}} g) |
| Estimated wing loading | ≈ {{wl}} g/dm² |
| **Centre of gravity** | **{{cg}} mm behind the nose face** (pointers under both wing roots) |
| Servos | 3 × 9 g: two ailerons, one elevator. No rudder |
| Transport | Wings slide off the spar (one screw), tail slides out of the pod (one screw) |

**Visual build steps:** open `preview/build.html` for the 15 assembly steps as 3D views – each step shows the parts
being added, sliding into place, with labels. This document is the reference text.

## 1. Files

| Folder | Content |
|---|---|
| `projects/` | **Four Bambu Studio projects for the A1 with plates and settings ready** – start here |
| `out/stl/<material>/` | The same parts as single STLs, sorted by material and print mode, **already in print orientation** |
| `out/step/` | All parts in flying position + `RangerX_assembly.step` |
| `preview/build.html` | **Step-by-step visual assembly guide** |
| `preview/index.html` | 3D assembly viewer (explode, X-ray, hide parts) |
| `cad/` | Parametric source. Change a number in `cad/params.py` or `cad/geom.py`, then run `.venv/bin/python cad/rangerx.py` |
| `tools/` | `make_bambu_projects.py` rebuilds and re-slices the projects, `check_fit.py` checks all mating parts for overlap, `build_guide.py` rewrites this file |

File names carry the material: `08_wing_inner_R_LW-PLA-VASE.stl`, `15_motor_mount_R_PLA.stl`, …

## 2. Parts to print

### Bambu Studio projects (`projects/`)

Open a project, pick a plate, print. Settings are baked in for the A1 with a 0.4 mm nozzle; every plate has already
been sliced once by Bambu Studio. Times and weights are the slicer's.

{{PROJECTS}}

About {{hours}} hours of printing in total. The filament presets are Bambu PLA Aero, eSUN PLA+ and Bambu TPU 95A,
unchanged, and every project is set to the **Textured PEI plate**. With another LW-PLA, change only the filament preset
(temperature and flow, see section 3) and keep everything else.

Tall parts are turned with their long, stiff side along Y, because the A1 moves its bed along Y. Do not re-arrange or
auto-orient them.

### LW-PLA, spiral vase mode – `out/stl/LW-PLA-VASE/` (7 prints)

Wings, stabiliser and fin. Do not scale, cut or modify them: the internal ribs, the spar tube and the key slots only
work because every layer is one closed line. Print **one part per plate**.

{{VASE_PARTS}}

### LW-PLA, normal mode – `out/stl/LW-PLA/`

{{LW_PARTS}}

### PLA – `out/stl/PLA/`

| File | Print | Notes |
|---|---|---|
| `15_motor_mount_R`, `_L` | 1 + 1 | Short bracket under the leading edge. Stands on the motor face. 2 walls, 25 % infill. Printed in eSUN PLA+ with the rest of the hard parts; **PETG or ASA if you fly in hot weather** – PLA+ also softens next to a warm motor |
| `16_motor_plate_R`, `_L` | 1 + 1 | Flat, 4 walls. Holes for 9 × 9 and 12 × 12 mm M2; two ears for the screws into the mount |
| `17_body_rib_R`, `_L` | 1 + 1 | Flat, bosses up |
| `18_wing_rib_R`, `_L` | 1 + 1 | Rib flat, tongue up. **R and L are different** (upper / lower tongue) |
| `19_bay_joiner` | 1 | U-frame that joins front and centre body |
| `20_battery_plate`, `21_fc_tray` | 1 + 1 | Flat. Tray: posts for 30.5 × 30.5 M3 and 20 × 20 M2, slots for zip ties |
| `22_elevator_joiner` | 1 | Flat bar that joins the two elevator halves |
| `23_horn_x3` | **4** | Clip-on pin horn, lying on its side. 3 needed |
| `31_servo_cover_R`, `_L` | 1 + 1 | Aileron servo covers. Flat side down. The slot leaves the servo arm room to swing |
| `32_servo_cover_elev` | 1 | Elevator servo cover: a shallow tub, because this servo stands 2–3 mm proud of the stabiliser |
| `30_horn_backplate_x3` | **4** | Backplate for the horn (snaps onto the toothed stem). Flat. 3 needed |
| `24_joint_key_x7` | **10** | 8 × 16 × 2 mm, flat. 7 needed |
| `25_root_pin_x4` | **6** | Ø3 × 7 mm, standing. 4 needed |
| `27_boom_socket` | 1 | Stands on the collar. 3 walls |
| `29_hatch_handle` | 1 | Carry handle, glued into the two slots on top of the front hatch |

### TPU – `out/stl/TPU/`

| File | Print | Notes |
|---|---|---|
| `26_belly_skid` | 1 | 120 × 16 × 1.2 mm flat strip; it bends to the curved belly when glued on. Thick tape works too |
| `28_o4lite_cam_mount` | 1 | Cradle for the DJI O4 Lite camera (12.4 × 16.5 mm). Only needed with that camera |

## 3. Print settings

### LW-PLA spiral vase (wings, stabiliser, fin)

| Setting (Bambu Studio) | Value |
|---|---|
| Spiral vase | **On** |
| Slice gap closing radius (Quality → Precision) | **0.001 mm** – the rib slits are only 0.12 mm wide and the default of 0.049 closes them |
| Bottom shell layers | 3 |
| Layer height / line width | 0.24 mm / 0.42 mm |
| Filament preset | **Bambu PLA Aero @BBL A1**, unchanged: 220 °C, flow ratio 0.60, max. 6 mm³/s, fan 60–80 % |
| Bed | Textured PEI plate, 65 °C (preset), thin layer of glue stick |
| Speed | 40 mm/s outer wall, acceleration 2000–3000 mm/s² |
| Brim | 6 mm outer brim |

How it works: each rib is a 0.12 mm slit running from the underside up to 0.8 mm below the top skin. The nozzle follows
the skin, turns in along one side of the slit and back out along the other, which leaves a double-wall rib. The spar
tube, the rod tubes and the key slots are connected to the outside in the same way. You will see the rib lines on the
underside; the top skin is unbroken.

What Bambu Studio's g-code says about each vase plate (layers whose line is interrupted, layers that do not print the
full outline):

{{VASE_CHECK}}

**Test piece first.** Slice `11_stab_L` (the smallest vase part) and print only the first 25 mm. Check that the ribs are
there, that the 3 mm rod fits its tube, and that the two beads of each rib have fused. If ribs are missing, the gap
closing radius is still at its default.

The projects use Bambu's own PLA Aero preset, which is tuned for this filament: leave temperature and flow as they
are. Weigh your first wing panel against the table in section 2: if it is clearly heavier, the filament is foaming
less than the preset expects – dry the spool and check that the preset really is "Bambu PLA Aero". With another brand
of LW-PLA (colorFabb LW-PLA and similar) use that brand's settings instead: typically 240–250 °C, flow about 0.5,
little part cooling – calibrate with a single-wall cube until the wall measures 0.45–0.50 mm.

### LW-PLA normal mode (pod, hatches, tail mount, tip sections)

**The three body sections are a single skin**: one 0.5 mm line, like the wings, stiffened by two floor rails, two
stringers per side and the solid gunwales the hatches sit on, with a solid frame only at the bed end of each section.
This needs the **Arachne** wall generator (set in the project); with the classic generator the skin is skipped. Bambu
Studio's g-code prints the full outline on every layer of the three sections (checked against the model, see the
project log). Everything else in this project: 1 wall, 3 top / 3 bottom layers with **no minimum shell thickness**
(the default 1 mm minimum makes the nose and the tip sections nearly solid), 4 % gyroid infill, 8 mm brim, outer wall 40 mm/s,
acceleration limited to 3000 mm/s², "avoid crossing walls" on, seam at the back. Nose and tail mount: 2 walls. Fin cap: 2 walls. The two hatches are single-skin domed shells that print standing on their end plate; they are tall and thin, so keep the brim and do not speed them up. The pod is
printed as four short pieces (at most 130 mm tall on an 80 × 78 mm footprint) so that no tall, thin foam part has to
survive the moving bed. These parts string more than the wings; clean up with a knife.

### PLA and TPU

| Part | Walls | Top/bottom | Infill |
|---|---|---|---|
| Motor mounts | 2 | 4 | 25 % gyroid |
| Motor plates, boom socket | 4 | 4 | 40 % / 100 % |
| Ribs, bay joiner, plates, joiner bar, horns + backplates, keys, pins | 3 | 4 | 100 % (all thin) |
| TPU skid, camera cradle | 2 | – | 100 %, slow |

## 4. Parts list

### Electronics

| Item | Spec | Notes |
|---|---|---|
| Motors | 2 × 1404–2004 class, 2300–3200 KV on 4S (the T-1 PNP uses FX-1404 3700 KV on 3S) | Bolt pattern 9 × 9 or 12 × 12 mm M2, can up to Ø 25 mm. One CW, one CCW prop |
| Props | 3.8–5 inch, e.g. 3830 or 5 × 3 | {{prop_gap}} mm between a 5 inch prop and the pod |
| ESCs | 2 × 20 A BLHeli_S / AM32, up to 12 mm wide | One in each motor mount, under the wing |
| Servos | 3 × 9 g class, 23 × 12.2 × 27 mm (ES08MA II, MG90S, SG90) | Elevator servo sits ≈ {{proud}} mm proud of the stabiliser underside |
| Flight controller | Any wing FC with two motor outputs (INAV / ArduPilot) | Needed for differential thrust: there is no rudder |
| Video | 19–20 mm camera + VTX, DJI O3 / O4 Pro, or **DJI O4 Lite** | Camera pocket 20.4 mm wide with M2 side screws. The O4 Lite camera sits in the printed TPU cradle `28_o4lite_cam_mount`, which goes into the same pocket |
| Battery | 4S 1500 mAh LiPo (reference, 80 × 35 × 30 mm) or 4S1P 18650 Li-ion; packs up to about 85 mm long | Bay 62 mm wide (57 mm opening), 57 mm high, {{bat_room}} mm high under the spar |
| Connectors | 2 × XT30 pair, servo extensions: 2 × 30 cm (aileron), 1 × 45 cm (elevator) | At each wing root: XT30 (ESC power), ESC signal, aileron servo |

### Carbon

| Item | Length | Use |
|---|---|---|
| Tube Ø8 × 6 mm | **{{spar_l}} mm** | Wing spar. Not glued anywhere: it slides through the pod into both wings |
| Tube Ø10 × 8 mm | **{{boom_l}} mm** | Tail boom. Glued into the tail mount, clamped in the pod |
| Rod Ø3 mm | {{stab_rod}} mm + {{fin_rod}} mm | Stabiliser and fin |

### Hardware

| Item | Qty |
|---|---|
| Magnets Ø5 × 2 mm (hatches) | 8 |
| M3 × 16 screw (boom clamp), M3 × 10 screw (wing lock) | 1 + 1 |
| M2 × 10 mm self-tapping screws (motor plates to motor mounts) | 4 |
| M2 motor screws to suit your motors (plate is 3 mm thick) | 8 |
| M2 × 16 screws (camera) | 2 |
| Steel pushrod Ø1.2 mm with Z-bend + clevis, ≈ 60 mm | 3 |
| Hinge tape 19 mm (Blenderm or similar) | ≈ 0.7 m |
| Clear tape 19–25 mm (leading edges, wire troughs) | ≈ 2.5 m |
| Joint keys used in total: wing joints 4, tail 3 | 7 needed |
| Battery strap 200 mm, adhesive velcro | 1 set |
| Glue: medium CA (foam safe), UHU Por, 5-min epoxy | |

## 5. Assembly

Dry-fit every step before gluing. The numbers match `preview/build.html`.

### Pod

1. **Join the pod.** The sections are a thin single skin: handle them gently until glued. Glue the U-shaped bay
   joiner half-way into the frame of the front body, then push the centre body over it with glue on the face. The
   rear body has a ring that slides inside the centre body's skin: glue on the ring and push it in.
2. **Nose and boom socket.** The nose has a ring that slides inside the skin of the front body. Epoxy the PLA boom socket into the rear
   hole until the collar touches the pod, clamp ears straight up.
3. **Body ribs and skid.** One PLA rib on each wing stub (two bosses locate it). TPU skid under the deepest part of the belly with UHU Por (it is printed flat and bends to the curve).

### Wings (do both sides)

4. **Panels and tip.** Two upright keys join inner and outer panel. Put glue on the joint face **only ahead of the
   hinge line** – the aileron must stay free of the inner panel. The tip section plugs into the open end of the outer
   panel; glue it ahead of the hinge line only as well. The aileron then sits inset between the inner panel and the
   fixed tip section, as on the original.
5. **Wing rib.** Two root pins in the rib, then glue the rib to the wing root. R and L ribs differ: the right one has
   the upper tongue with the plain hole, the left one the lower tongue that the screw threads into.
6. **Aileron.** Cut through the top skin along the hinge line; the V-groove underneath guides the knife. Sand until it
   moves freely, tape-hinge it on top. There is a 2 mm gap at both ends of the aileron (to the inner panel and to the
   tip section): keep it free of glue and brim residue, and lightly sand the end faces if the aileron rubs anywhere.
   **Horn:** on the underside of the aileron there is a small guide pocket for the
   horn stem. Open the top skin above it with a knife tip, push the horn stem in from below until the base plate sits
   on the surface, snap the backplate onto the stem from the top, trim the stem 1 mm above the backplate and add a
   drop of CA. The pushrod holes sit right below the hinge line.
7. **Motor mount.** Slide the short mount over the leading edge until its diamond clicks into the diamond in the
   wing underside (centre of the mount {{nac_y}} mm from the aircraft centreline). Glue. Motor to the motor plate from
   behind, plate to the mount with two M2 self-tapping screws through its ears – the motor then sits directly in front
   of the leading edge, as on the original. ESC in through the belly hatch, leads into the trough.
8. **Servo and wiring.** Servo on its side in the pocket, shaft towards the tip, arm down. All leads run in the open
   trough to the root; close the trough with clear tape. Put the PLA servo cover over the pocket (the servo arm
   swings in its slot) and fix it with a few dots of UHU Por or clear tape, so it can come off to reach the servo. Run a strip of clear tape along the leading edge too – the
   skin is a single foamed wall and this is what stops dents.

### Tail

9. **Stabiliser and fin.** 160 mm rod through the tail mount, a flat key each side, glue both halves on (servo pocket
   on the right, facing down). 50 mm rod and a key on top, glue the fin on. The fixed tip sections plug into the
   open ends (glue ahead of the hinge line only), the small cap into the fin.
10. **Elevator and boom.** Cut both elevator halves free and tape-hinge them. The flat joiner bar goes into the slots
    in both halves behind the mount and makes them one elevator. Clip a horn into the right half the same way as on the ailerons (open the top skin over the stem pocket, horn from
    below, backplate on top). Servo into its pocket (cover it with the tub-shaped elevator servo cover at the end), lead
    through the trough, up into the mount and through the carbon tube (pull it through with a piece of wire).
    **A standard servo plug does not fit through the 8 mm tube** (its diagonal is about 8.6 mm): lift the locking
    tabs of the plug housing with a needle, pull the three crimped pins out, thread the bare wires through the tube and
    push the pins back into the housing in the same order. Or solder the 45 cm extension on after threading and cover
    the joint with heat-shrink. Then
    epoxy the tube into the mount with the fin exactly vertical.
11. **Fit the tail.** Lead through the socket into the bay, boom in to the stop, sight along the pod, tighten the M3
    clamp screw. Do not overtighten: the collar is printed.

### Bay, hatches, wings

12. **Electronics.** Camera in the recessed nose pocket (two M2 screws from the sides). With an O4 Lite, push the
    camera into the TPU cradle first and then cradle and camera into the pocket; the same two screws hold the cradle.
    Battery plate and FC tray are glued onto the two floor rails (the hull itself is a thin curved skin; do not load
    it between the rails). VTX / air unit behind the nose under the louvres, flight controller
    on the tray.
13. **Hatches.** As on the original, the two hatches are the domed top of the pod; they part from the body along the
    shoulder on both sides. The rear hatch covers the area between the wing roots. Glue the PLA carry handle into the two slots on top of the front hatch. Four magnets go into the deck
    bridge and two into the end plate of each hatch. The front hatch slides with its thin tongue under the hood on the
    nose, the rear hatch under the skin of the rear body; both snap down onto the bridge in the middle.
14. **Wings.** Spar through the pod, wings on, plugs through the windows. One M3 × 10 through both tongues under the
    rear hatch locks both wings.
15. **Balance.** See section 7.

### Taking it apart for transport

Wings: open the rear hatch, remove the M3 screw, unplug three connectors per side, pull the wings off and the spar out.
Tail: unplug the elevator lead, loosen the clamp screw, pull the boom out. The longest piece is then the pod ({{pod_l}} mm).

## 6. Electronics installation

- **Layout from the nose:** camera → VTX / air unit (under the louvres) → battery → flight controller (under the
  wing, near the CG) → receiver. GPS under the rear hatch.
- **Cooling.** Air enters through the five slots of the grille on top of the nose, right above the VTX, flows back through the bay
  and leaves through the three slots in the rear hatch. Keep the slots free. On the ground there is no airflow: do not
  leave a digital VTX powered for more than a minute or two without a fan.
- **ESCs** sit in the motor mounts under the wing, in the air that enters behind the motor and leaves through the
  open belly hatch. Only power, signal and the aileron lead cross each wing root.
- **Differential thrust.** There is no rudder. In INAV set the platform to *Airplane with differential thrust* (motor
  mixer: yaw ±0.3 on the two motors to start with); in ArduPilot set `RUDD_DT_GAIN`. Props counter-rotating, tops
  turning outwards.
- **Antennas.** Video antenna out through a slot of the rear hatch or up the side; receiver antenna taped under a wing, away from
  the carbon.

## 7. Centre of gravity and setup

- **CG: {{cg}} mm behind the nose face** – at the pointers under both wing ribs. Balance on two fingertips there,
  battery in, hatches on.
- Usable range for first flights: {{cg0}}–{{cg1}} mm. Never further back.
- Without battery the model balances well behind the CG, so the battery is the trim weight: with a {{bat_g}} g pack its
  calculated position is {{bat0}}–{{bat1}} mm from the nose face (centre of the bay, partly under the spar; a pack up to
  {{bat_room}} mm high slides under it). A lighter pack sits further forward, a heavier one further back.
- Wing incidence is built in (2° at the root, 1.5° washout). Elevator neutral, ailerons neutral.
- Throws to start with: ailerons ±12 mm, elevator ±10 mm at the trailing edge, 30 % expo.
- Check control directions in MANUAL and the stabilisation directions in ANGLE before the first launch.
- Launch: firm, level throw at about 70 % throttle, or auto-launch. With ≈ {{wl}} g/dm² it needs flying speed – do not
  throw it upwards.

## 8. Estimated weights

{{MASS}}

Printed weights are {{src}} and include the spare keys, pins, horn and backplate. Run `.venv/bin/python cad/massprops.py` for the full table, part by part, and the battery
position it implies. A printed airframe is heavier than the moulded foam original; a longer pack does not fit: the belly rises
behind the wing and a pack longer than about 85 mm would touch it.

## 9. What to check on your own parts

- Vase-mode test piece (section 3) before printing all seven vase parts.
- Bambu Studio shows a "floating cantilever" note for the tail mount and the tip sections. That is the 1 mm step around
  each plug and the short stabiliser stubs on the tail mount; they print without support. Leave support off.
- Carbon fits: Ø8 tube in the wing and body ribs, Ø10 tube in the socket and tail mount, Ø3 rods in the tail. LW-PLA
  holes come out tight or loose depending on your flow; ream or shim with tape.
- The boom clamp holds the tail by friction only. After tightening, try to twist the tail by hand; mark the boom and
  the collar with a paint line so you see if it ever moves.
- The pod is a single 0.5 mm foamed skin, like the wings. It is much lighter than a double-walled pod and much
  easier to dent: always land on the TPU skid, add a strip of fibre tape along the keel and the chin if you fly from
  rough ground, and pick the model up by the wing roots, not by squeezing the pod.
- The wing lock (two overlapping PLA tongues, one screw) is unproven: for the first flights add a strip of tape under
  each root joint as well.
- Your motor's bolt pattern and can diameter against the motor plate.
- **Where it differs from the original on purpose:** the wing spar is an Ø8 tube instead of a 4 mm rod (a printed
  foam wing needs it), the wings are held by one screw instead of the snap connectors, the boom is carbon and clamped
  by a printed collar instead of the aluminium nut, and the elevator servo sits in the right stabiliser half next to
  the tail mount instead of inside it.
- Your servo's size against the pockets (made for 23 × 12.2 mm bodies).
- Camera width against the nose pocket (20.4 mm).
- The airfoil is a NACA 3412-type section and the neutral point is a planform estimate. Keep the CG at {{cg}} mm or
  slightly forward until it has flown.
"""

if __name__ == "__main__":
    TEMPLATE = TEMPLATE.replace("{{nac_y}}", str(int(P.NAC["y"]))).replace("{{pod_l}}", str(int(G.X_END + P.SOCKET["clamp_l"])))
    main()
