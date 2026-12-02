# RangerX 730 – print & build guide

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
| Wingspan / length | 730 / 632 mm |
| Wing area | 11.47 dm² (stabiliser 2.52 dm², fin 0.91 dm²) |
| Estimated flying weight | ≈ 701 g with a 170 g battery (printed parts ≈ 288 g) |
| Estimated wing loading | ≈ 61.1 g/dm² |
| **Centre of gravity** | **197 mm behind the nose face** (pointers under both wing roots) |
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

| Project | Plate | Content | Time | Filament |
|---|---|---|---|---|
| `RangerX_1_Wings-Tail_LW-PLA_spiral-vase` | 1 | Inner wing RIGHT | 1h 43m | 15.6 g |
|  | 2 | Inner wing LEFT | 1h 42m | 15.6 g |
|  | 3 | Outer wing RIGHT | 2h 32m | 23.0 g |
|  | 4 | Outer wing LEFT | 2h 32m | 23.0 g |
|  | 5 | Stabiliser RIGHT (servo side) | 57m 30s | 6.9 g |
|  | 6 | Stabiliser LEFT | 57m 42s | 7.3 g |
|  | 7 | Fin | 1h 4m | 6.7 g |
| `RangerX_2_Body_LW-PLA_normal` | 1 | Nose (2 walls) | 1h 50m | 19.5 g |
|  | 2 | Body FRONT | 1h 40m | 11.5 g |
|  | 3 | Body CENTRE | 2h 44m | 16.0 g |
|  | 4 | Body REAR + tail mount | 2h 42m | 22.0 g |
|  | 5 | Hatches (domed shells, standing) | 1h 47m | 10.1 g |
|  | 6 | Tip sections | 2h 22m | 23.3 g |
| `RangerX_3_Hard-parts_PLA` | 1 | Motor mounts + motor plates | 1h 20m | 22.1 g |
|  | 2 | Root ribs + bay parts | 1h 55m | 43.1 g |
|  | 3 | Horns, backplates, servo covers, keys, pins | 43m 12s | 16.1 g |
| `RangerX_4_Skid-CamMount_TPU` | 1 | Belly skid + O4 Lite camera cradle | 27m 23s | 6.3 g |

About 29 hours of printing in total. The filament presets are Bambu PLA Aero, eSUN PLA+ and Bambu TPU 95A,
unchanged, and every project is set to the **Textured PEI plate**. With another LW-PLA, change only the filament preset
(temperature and flow, see section 3) and keep everything else.

Tall parts are turned with their long, stiff side along Y, because the A1 moves its bed along Y. Do not re-arrange or
auto-orient them.

### LW-PLA, spiral vase mode – `out/stl/LW-PLA-VASE/` (7 prints)

Wings, stabiliser and fin. Do not scale, cut or modify them: the internal ribs, the spar tube and the key slots only
work because every layer is one closed line. Print **one part per plate**.

| File | Size on bed (mm) | Height | Notes |
|---|---|---|---|
| `08_wing_inner_R / _L` | 170 × 21 | 96 | Stands on the root. Carries the motor mount; open wire trough in the underside |
| `09_wing_outer_R / _L` | 164 × 20 | 170 | Stands on the joint face. The whole trailing edge of this panel is the aileron (printed in place); servo pocket in the underside |
| `11_stab_R / _L` | 90 × 13 | 96 | Stands on the root. The whole trailing edge is the elevator (printed in place). **R has the servo pocket, L has not** |
| `12_fin` | 126 × 9 | 110 | Stands on the root. Fixed fin, no rudder |

### LW-PLA, normal mode – `out/stl/LW-PLA/`

| File | Size on bed (mm) | Height | Notes |
|---|---|---|---|
| `01_nose` | 80 × 60 | 53 | Stands on the nose face. 2 walls: it is the bumper |
| `02_body_front` | 80 × 58 | 95 | Single skin. Stands on its rear face (frame and deck bridge on the bed) |
| `03_body_centre` | 82 × 58 | 130 | Single skin. Stands on its **front** face (frame on the bed) |
| `04_body_rear` | 82 × 53 | 80 | Single skin. Stands on its front face (bulkhead and ring on the bed) |
| `05_tail_mount` | 35 × 32 | 80 | Stands on its front face. 2 walls, 6 % infill |
| `06_hatch_front` | 68 × 12 | 86 | Domed top of the front pod, single skin. Stands on its rear end plate |
| `07_hatch_rear` | 68 × 12 | 145 | Domed shell, single skin. Stands on its end plate |
| `10_wing_tip_R / _L` | 151 × 18 | 59 | Fixed outer wing section with the curved tip. Plug down |
| `13_stab_tip_R / _L` | 90 × 12 | 32 | Fixed outer stabiliser section. Plug down |
| `14_fin_tip` | 74 × 7 | 6 | Plug down, 2 walls |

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

| Plate | Bambu Studio g-code check |
|---|---|
| Inner wing RIGHT | 397 layers, 0 interrupted, 0 incomplete (worst coverage 100 %) |
| Inner wing LEFT | 397 layers, 0 interrupted, 0 incomplete (worst coverage 100 %) |
| Outer wing RIGHT | 704 layers, 0 interrupted, 0 incomplete (worst coverage 100 %) |
| Outer wing LEFT | 704 layers, 0 interrupted, 0 incomplete (worst coverage 100 %) |
| Stabiliser RIGHT (servo side) | 396 layers, 0 interrupted, 0 incomplete (worst coverage 100 %) |
| Stabiliser LEFT | 396 layers, 0 interrupted, 0 incomplete (worst coverage 100 %) |
| Fin | 455 layers, 0 interrupted, 0 incomplete (worst coverage 100 %) |
| Nose (2 walls) | outline: 209 layers, 0 incomplete (worst coverage 100 %) |
| Body FRONT | outline: 384 layers, 0 incomplete (worst coverage 100 %) |
| Body CENTRE | outline: 530 layers, 0 incomplete (worst coverage 100 %) |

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
| Props | 3.8–5 inch, e.g. 3830 or 5 × 3 | 14 mm between a 5 inch prop and the pod |
| ESCs | 2 × 20 A BLHeli_S / AM32, up to 12 mm wide | One in each motor mount, under the wing |
| Servos | 3 × 9 g class, 23 × 12.2 × 27 mm (ES08MA II, MG90S, SG90) | Elevator servo sits ≈ 2.3 mm proud of the stabiliser underside |
| Flight controller | Any wing FC with two motor outputs (INAV / ArduPilot) | Needed for differential thrust: there is no rudder |
| Video | 19–20 mm camera + VTX, DJI O3 / O4 Pro, or **DJI O4 Lite** | Camera pocket 20.4 mm wide with M2 side screws. The O4 Lite camera sits in the printed TPU cradle `28_o4lite_cam_mount`, which goes into the same pocket |
| Battery | 4S 1500 mAh LiPo (reference, 80 × 35 × 30 mm) or 4S1P 18650 Li-ion; packs up to about 85 mm long | Bay 62 mm wide (57 mm opening), 57 mm high, 38 mm high under the spar |
| Connectors | 2 × XT30 pair, servo extensions: 2 × 30 cm (aileron), 1 × 45 cm (elevator) | At each wing root: XT30 (ESC power), ESC signal, aileron servo |

### Carbon

| Item | Length | Use |
|---|---|---|
| Tube Ø8 × 6 mm | **540 mm** | Wing spar. Not glued anywhere: it slides through the pod into both wings |
| Tube Ø10 × 8 mm | **273 mm** | Tail boom. Glued into the tail mount, clamped in the pod |
| Rod Ø3 mm | 160 mm + 50 mm | Stabiliser and fin |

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
   wing underside (centre of the mount 118 mm from the aircraft centreline). Glue. Motor to the motor plate from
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
Tail: unplug the elevator lead, loosen the clamp screw, pull the boom out. The longest piece is then the pod (384 mm).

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

- **CG: 197 mm behind the nose face** – at the pointers under both wing ribs. Balance on two fingertips there,
  battery in, hatches on.
- Usable range for first flights: 192–202 mm. Never further back.
- Without battery the model balances well behind the CG, so the battery is the trim weight: with a 170 g pack its
  calculated position is 60–140 mm from the nose face (centre of the bay, partly under the spar; a pack up to
  38 mm high slides under it). A lighter pack sits further forward, a heavier one further back.
- Wing incidence is built in (2° at the root, 1.5° washout). Elevator neutral, ailerons neutral.
- Throws to start with: ailerons ±12 mm, elevator ±10 mm at the trailing edge, 30 % expo.
- Check control directions in MANUAL and the stabilisation directions in ANGLE before the first launch.
- Launch: firm, level throw at about 70 % throttle, or auto-launch. With ≈ 61.1 g/dm² it needs flying speed – do not
  throw it upwards.

## 8. Estimated weights

| Group | g |
|---|---|
| Pod: nose, three body sections, two hatches | 73 |
| Wing panels (4) and tip caps (2) | 94 |
| Tail: mount, stabiliser halves, fin, tip caps | 34 |
| Motor mounts and motor plates | 22 |
| Root ribs, boom socket | 31 |
| Other small PLA parts, TPU skid and camera cradle | 24 |
| **Printed total** | **≈ 288** |
| Carbon (spar, boom, rods) | 34 |
| Motors, props, ESCs, servos, FC, video, GPS, wiring | 169 |
| Screws, magnets, pushrods, glue, tape, velcro | 40 |
| Battery (4S 1500 mAh LiPo (80 x 35 x 30 mm)) | 170 |
| **Flying weight** | **≈ 701** |

Printed weights are Bambu Studio's filament figures and include the spare keys, pins, horn and backplate. Run `.venv/bin/python cad/massprops.py` for the full table, part by part, and the battery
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
- The airfoil is a NACA 3412-type section and the neutral point is a planform estimate. Keep the CG at 197 mm or
  slightly forward until it has flown.
