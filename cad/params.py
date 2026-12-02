"""Hardware envelopes and layout constants shared by the CAD build, the mass model and the viewers (mm).
Change a number here, then run  .venv/bin/python cad/rangerx.py
"""
import geom as G

# ---- printing
SLIT = 0.12                 # width of the vase-mode slits (ribs, keyholes)
TOP_SKIN = 0.8              # skin left above a slit: must stay well above one line width (0.42)
FIT = 0.3                   # diametral clearance for carbon in LW-PLA
KEY = dict(w=8.0, l=16.0, t=2.0, fit=0.3)      # printed alignment key, half its length in each part

# ---- carbon
SPAR = dict(x=221.0, z=12.6, d=8.0, half=270.0)          # wing spar: 8 x 6 mm tube, 540 mm, slides out
BOOM = dict(z=G.BOOM_Z, d=10.0, x0=301.0, x1=574.0)      # tail boom: 10 x 8 mm tube, 273 mm, clamped in the pod (removable)
SOCKET = dict(od=13.0, x0=299.0, clamp_l=12.0, clamp_od=21.0)   # PLA sleeve glued into the pod, with a clamp collar at the rear
STAB_ROD = dict(x=560.0, d=3.0, half=80.0)               # 3 mm rod, 160 mm, through the tail mount into both stab halves
FIN_ROD = dict(x=572.0, d=3.0, z0=G.BOOM_Z + 6.0, z1=G.BOOM_Z + 56.0)   # 3 mm rod, 50 mm, from the tail mount up into the swept fin

# ---- fuselage bay (y, z profile is extruded from the nose joint to BAY_X1)
BAY_X1 = 300.0                                           # the bay ends at the bulkhead of the rear body
BAY_W, BAY_FLOOR, DECK_Z = 31.0, -30.5, 24.0             # half width, floor, lid plane
BAY_CH = 10.0                                            # chamfer in the lower bay corners (follows the rounded hull)
LIP = dict(w=28.5, z=20.0, rim=4.0)                      # gunwale: a 4 mm rim follows the hull under the hatches (opening at most 57 mm wide)
HOOP = dict(x0=154.0, x1=170.0, z=18.0)                  # deck bridge at the rear end of the front body
LID_SPLIT = 162.0                                        # front hatch / rear hatch
LID_GAP = 0.25
HATCH = dict(t=0.6, rim=1.6, rim_h=2.6, plate=1.2, tongue=7.0, hood=8.0)   # domed shell hatches (single skin + rim)
# both hatches part from the body at the deck plane DECK_Z, along the shoulder of the pod (as on the original)
HANDLE = dict(x0=104.0, x1=136.0, h=9.0, t=3.0, w=6.0)   # carry handle on the front hatch (PLA, glued into two slots)
LID_MAG = dict(d=5.0, t=2.0, y=12.0, x1=158.0, x2=166.0)  # 5 x 2 mm magnets: front hatch rear end / rear hatch front end
VENTS = dict(x0=G.X_FACE + 14.0, x1=G.X_FACE + 40.0, ys=(-10.0, -5.0, 0.0, 5.0, 10.0), w=3.0, depth=1.5)   # flush grille panel on top of the nose

# ---- light pod: the three body sections are a single skin, stiffened by rails, with solid frames only at the bed ends
SKIN_T = 0.5                                             # one extrusion line
FRAME = dict(front=(154.0, 170.0), centre=(170.0, 182.0), rear=(300.0, 306.0))   # solid (sandwich) zones, all on the bed side
RAIL_Y = 14.0                                            # two floor rails carry the battery plate and the FC tray
STRINGER_Z = (-12.0, 16.0)                               # side stringers
LIPRING = dict(l=8.0, gap=0.15, t=1.3)                   # spigot rings on the nose and the rear body slide inside the skin

# ---- electronics
CAM = dict(w=20.4, h=19.6, d=26.0, z=-1.0, lens=16.0)    # x positions are measured from the nose face               # 19 / 20 mm FPV camera or DJI O3 / O4 Pro camera, M2 side screws
BAT = dict(l=80.0, w=35.0, h=30.0, x0=118.0)              # reference pack: 4S 1500 LiPo; it must stay clear of the belly, which rises aft
FC_TRAY = dict(x0=240.0, x1=286.0, w=36.0, t=1.2)
BAT_PLATE = dict(x0=108.0, x1=160.0, w=40.0, t=1.2)
O4CAM = dict(w=12.4, h=16.5, d=13.5)                     # DJI O4 Lite camera module: held by a TPU cradle in the nose pocket
SERVO = dict(l=23.2, ears=32.8, t=12.3, h=27.5, arm=5.0)  # 9 g class (SG90 / ES08MA / MG90S) lying on its side

# ---- wing
WIRE = dict(x=248.0, w=11.0, d=6.5)                      # open wire trough in the wing underside (XT30 passes)
W_SERVO = dict(x0=229.0, y0=196.0)                       # aileron servo pocket (underside of the outer panel)
W_HORN_Y = 227.0                                         # aileron horn, in line with the servo arm
SPLIT_KEYS_X = (205.0, 266.0)                            # upright keys in the inner / outer wing joint
ROOT_BOSS_X = (190.0, 232.0)                             # bosses on the body root rib -> pockets in the fuselage stub
LOCK = dict(x=272.0, w=16.0, t=3.2, z=12.0, reach=6.0)   # locking tongues: both wings overlap in the bay, one M3 screw
W_RIBS = (dict(slope=0.75, c0=60, c1=360, step=46), dict(slope=-0.75, c0=200, c1=520, step=46))     # wing ribs: x = c + slope * (s - s_root)
S_RIBS = (dict(slope=0.75, c0=440, c1=610, step=34), dict(slope=-0.75, c0=560, c1=720, step=34))    # stabiliser
F_RIBS = (dict(slope=0.75, c0=430, c1=600, step=34), dict(slope=-0.75, c0=540, c1=700, step=34))    # fin
CS_GAP = 2.0                                             # clearance at both ends of every control surface (prints, glue and
                                                         # elephant foot eat into it; the swept hinge only needs 0.2 mm)
TIP_PLUG = 4.0                                           # tip caps plug this far into the open end of a vase part

# ---- motor mounts (PLA / PETG): short bracket under the leading edge, motor right in front of the wing, ESC under it
NAC = dict(y=118.0, r=14.0, wall=1.6, saddle=1.2, ahead=16.0, len_aft=72.0, drop=8.0)
MOTOR_PLATE = dict(t=3.0, ear=17.5)                      # motor on 9x9 or 12x12 M2; two M2 self-tapping screws through the ears
PROP_D = 127.0                                           # up to 5 inch

# ---- tail (on the boom): fixed fin, one elevator servo in the underside of the right stabiliser half
S_SERVO = dict(x0=564.0, y0=26.0)
S_WIRE = dict(x=590.0, w=8.0, d=5.5)                     # open trough from the servo to the root, then up into the boom
S_KEY_X = 600.0                                          # flat key between each stab half and the tail mount
F_KEY_X = 548.0                                          # same for the fin
JOINER = dict(x0=610.5, x1=621.5, t=2.0, reach=22.0)     # flat PLA bar joining the two elevator halves

SKID = dict(x0=100.0, x1=220.0, w=8.0, t=1.2)
ASSERT_MIN_WALL = 1.2


def bay_floor_at(x0, x1, y=0.0, skin=3.5):
    """top of the bay floor between x0 and x1 and out to +-y: the hull is curved along and across, so flat parts lying
    on the floor sit at its highest point."""
    return max(BAY_FLOOR, max(G.f_zb_at(x0 + (x1 - x0) * k / 20, y * j / 6) + skin for k in range(21) for j in range(7)))
