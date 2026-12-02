#!/usr/bin/env python3
"""Pack the RangerX STLs into Bambu Studio projects (.3mf) for the A1, one project per material / print mode,
with the print settings baked in and one or more plates each. Every project is then sliced once with
Bambu Studio's own command line, so what lands in projects/ is a file Bambu Studio wrote itself.

    python3 tools/make_bambu_projects.py            # all projects
    python3 tools/make_bambu_projects.py vase       # only projects whose key contains "vase"
"""
import json
import math
import os
import re
import struct
import subprocess
import sys
import uuid
import zipfile

APP = "/Applications/BambuStudio.app/Contents/MacOS/BambuStudio"
PROF = "/Applications/BambuStudio.app/Contents/Resources/profiles/BBL"
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STL = os.path.join(ROOT, "out", "stl")
WORK = os.path.join(ROOT, "out", "projects_work")
DEST = os.path.join(ROOT, "projects")
BED, GAP = 256.0, 1.2          # plate size and Bambu Studio's plate spacing factor
MACHINE = "Bambu Lab A1 0.4 nozzle"
BED_TYPE = "Textured PEI Plate"

SLOW = {"outer_wall_speed": "40", "inner_wall_speed": "60", "sparse_infill_speed": "80", "default_acceleration": "3000",
        "outer_wall_acceleration": "2000", "travel_speed": "250"}
HARD = {"wall_loops": "4", "sparse_infill_density": "40%", "sparse_infill_pattern": "gyroid"}
VASE = {"spiral_mode": "1", "slice_closing_radius": "0.001", "bottom_shell_layers": "3", "top_shell_layers": "0",
        "sparse_infill_density": "0%", "wall_loops": "1", "brim_type": "outer_only", "brim_width": "6",
        "enable_support": "0", "resolution": "0.008", "wall_generator": "classic", "outer_wall_speed": "40",
        "default_acceleration": "3000", "outer_wall_acceleration": "2000"}
NAME = "RangerX 730"
# key = file name;  plates = [(plate name, [(stl, copies, per-object settings, object name)])]
PROJECTS = {
    "1_Wings-Tail_LW-PLA_spiral-vase": dict(
        title=NAME + " - 1 Wings and tail (LW-PLA, spiral vase mode)",
        process="0.24mm Draft @BBL A1", filament="Bambu PLA Aero @BBL A1", settings=VASE,
        plates=[("Inner wing RIGHT", [("LW-PLA-VASE/08_wing_inner_R", 1, {}, "Inner wing right")]),
                ("Inner wing LEFT", [("LW-PLA-VASE/08_wing_inner_L", 1, {}, "Inner wing left")]),
                ("Outer wing RIGHT", [("LW-PLA-VASE/09_wing_outer_R", 1, {}, "Outer wing right")]),
                ("Outer wing LEFT", [("LW-PLA-VASE/09_wing_outer_L", 1, {}, "Outer wing left")]),
                ("Stabiliser RIGHT (servo side)", [("LW-PLA-VASE/11_stab_R", 1, {}, "Stabiliser right")]),
                ("Stabiliser LEFT", [("LW-PLA-VASE/11_stab_L", 1, {}, "Stabiliser left")]),
                ("Fin", [("LW-PLA-VASE/12_fin", 1, {}, "Fin")])]),
    "2_Body_LW-PLA_normal": dict(
        title=NAME + " - 2 Body (LW-PLA, normal mode: single-skin pod, 1 wall + 4 % infill elsewhere)",
        process="0.24mm Draft @BBL A1", filament="Bambu PLA Aero @BBL A1",
        settings=dict({"wall_loops": "1", "top_shell_layers": "3", "bottom_shell_layers": "3", "sparse_infill_density": "4%",
                       "sparse_infill_pattern": "gyroid", "brim_type": "outer_only", "brim_width": "8", "enable_support": "0",
                       "reduce_crossing_wall": "1", "seam_position": "back", "wall_generator": "arachne",
                       "min_bead_width": "70%", "min_feature_size": "20%", "resolution": "0.01",
                       "top_shell_thickness": "0", "bottom_shell_thickness": "0"}, **SLOW),
        plates=[("Nose (2 walls)", [("LW-PLA/01_nose", 1, {"wall_loops": "2", "sparse_infill_density": "5%"}, "Nose")]),
                ("Body FRONT", [("LW-PLA/02_body_front", 1, {}, "Body front")]),
                ("Body CENTRE", [("LW-PLA/03_body_centre", 1, {}, "Body centre")]),
                ("Body REAR + tail mount", [("LW-PLA/04_body_rear", 1, {}, "Body rear"),
                                            ("LW-PLA/05_tail_mount", 1, {"wall_loops": "2", "sparse_infill_density": "6%"}, "Tail mount")]),
                ("Hatches (domed shells, standing)", [("LW-PLA/06_hatch_front", 1, {"brim_width": "6"}, "Hatch front"),
                                                      ("LW-PLA/07_hatch_rear", 1, {"brim_width": "6"}, "Hatch rear")]),
                ("Tip sections", [("LW-PLA/10_wing_tip_R", 1, {"brim_width": "5"}, "Wing tip right"),
                              ("LW-PLA/10_wing_tip_L", 1, {"brim_width": "5"}, "Wing tip left"),
                              ("LW-PLA/13_stab_tip_R", 1, {"brim_width": "5"}, "Stabiliser tip right"),
                              ("LW-PLA/13_stab_tip_L", 1, {"brim_width": "5"}, "Stabiliser tip left"),
                              ("LW-PLA/14_fin_tip", 1, {"wall_loops": "2", "brim_width": "4"}, "Fin tip")])]),
    "3_Hard-parts_PLA": dict(
        title=NAME + " - 3 Hard parts (eSUN PLA+)",
        process="0.20mm Standard @BBL A1", filament="eSUN PLA+ @BBL A1",
        settings={"wall_loops": "3", "top_shell_layers": "4", "bottom_shell_layers": "4", "sparse_infill_density": "100%",
                  "sparse_infill_pattern": "zig-zag", "enable_support": "0", "brim_type": "auto_brim"},
        plates=[("Motor mounts + motor plates",
                 [("PLA/15_motor_mount_R", 1, {"wall_loops": "2", "sparse_infill_density": "25%", "sparse_infill_pattern": "gyroid"}, "Motor mount right"),
                  ("PLA/15_motor_mount_L", 1, {"wall_loops": "2", "sparse_infill_density": "25%", "sparse_infill_pattern": "gyroid"}, "Motor mount left"),
                  ("PLA/16_motor_plate_R", 1, HARD, "Motor plate"), ("PLA/16_motor_plate_L", 1, HARD, "Motor plate")]),
                ("Root ribs + bay parts",
                 [("PLA/18_wing_rib_R", 1, {}, "Wing rib right"), ("PLA/18_wing_rib_L", 1, {}, "Wing rib left"),
                  ("PLA/17_body_rib_R", 1, {}, "Body rib right"), ("PLA/17_body_rib_L", 1, {}, "Body rib left"),
                  ("PLA/20_battery_plate", 1, {}, "Battery plate"), ("PLA/21_fc_tray", 1, {}, "FC tray"),
                  ("PLA/19_bay_joiner", 1, {}, "Bay joiner"), ("PLA/22_elevator_joiner", 1, {}, "Elevator joiner"),
                  ("PLA/27_boom_socket", 1, {"wall_loops": "3"}, "Boom socket"),
                  ("PLA/29_hatch_handle", 1, {}, "Hatch handle")]),
                ("Horns, backplates, servo covers, keys, pins",
                 [("PLA/31_servo_cover_R", 1, {}, "Servo cover right"), ("PLA/31_servo_cover_L", 1, {}, "Servo cover left"),
                  ("PLA/32_servo_cover_elev", 1, {"wall_loops": "2", "top_shell_layers": "3"}, "Servo cover elevator"),
                  ("PLA/23_horn_x3", 4, {}, "Control horn"), ("PLA/30_horn_backplate_x3", 4, {}, "Horn backplate"), ("PLA/24_joint_key_x7", 10, {}, "Joint key"), ("PLA/25_root_pin_x4", 6, {}, "Root pin")])]),
    "4_Skid-CamMount_TPU": dict(
        title=NAME + " - 4 Belly skid and O4 Lite camera cradle (TPU)",
        process="0.20mm Standard @BBL A1", filament="Bambu TPU 95A @BBL A1",
        settings={"wall_loops": "2", "sparse_infill_density": "100%", "sparse_infill_pattern": "zig-zag", "enable_support": "0", "brim_type": "no_brim"},
        plates=[("Belly skid + O4 Lite camera cradle", [("TPU/26_belly_skid", 1, {}, "Belly skid"), ("TPU/28_o4lite_cam_mount", 1, {}, "O4 Lite camera cradle")])]),
}


# ---------------------------------------------------------------- presets
def resolve(kind, name):
    with open(os.path.join(PROF, kind, name + ".json")) as f:
        d = json.load(f)
    if d.get("inherits"):
        base = resolve(kind, d["inherits"])
        base.update(d)
        d = base
    d.pop("inherits", None)
    return d


def write_presets(work, proj):
    machine, process, filament = resolve("machine", MACHINE), resolve("process", proj["process"]), resolve("filament", proj["filament"])
    process.update(proj["settings"])
    process["compatible_printers"] = [MACHINE]
    paths = []
    for d, nm in ((machine, "machine"), (process, "process"), (filament, "filament")):
        d["from"] = "system"
        paths.append(os.path.join(work, nm + ".json"))
        with open(paths[-1], "w") as f:
            json.dump(d, f)
    return paths


def run_cli(args, cwd):
    r = subprocess.run([APP] + args, capture_output=True, text=True, cwd=cwd, timeout=3000)
    log = (r.stdout + r.stderr).strip().splitlines()
    return r.returncode, [l for l in log if "[error]" in l or not l.startswith("[")]


# ---------------------------------------------------------------- geometry
def read_stl(path):
    with open(path, "rb") as f:
        d = f.read()
    n = struct.unpack("<I", d[80:84])[0]
    verts, index, tris = [], {}, []
    for i in range(n):
        o = 84 + i * 50 + 12
        t = []
        for k in range(3):
            v = struct.unpack("<3f", d[o + k * 12:o + k * 12 + 12])
            key = (round(v[0], 4), round(v[1], 4), round(v[2], 4))
            if key not in index:
                index[key] = len(verts)
                verts.append(key)
            t.append(index[key])
        if len(set(t)) == 3:
            tris.append(t)
    return verts, tris


def bbox(verts):
    return [min(v[i] for v in verts) for i in range(3)], [max(v[i] for v in verts) for i in range(3)]


def pack(items, margin=6.0, gap=4.0):
    """simple shelf packing on one plate; items = [(w, d)]; returns centre positions or None."""
    x, y, row_h, pos = margin, margin, 0.0, []
    for w, d in items:
        if x + w > BED - margin:
            x, y, row_h = margin, y + row_h + gap, 0.0
        if y + d > BED - margin or w > BED - 2 * margin:
            return None
        pos.append((x + w / 2, y + d / 2))
        x += w + gap
        row_h = max(row_h, d)
    return pos


# ---------------------------------------------------------------- 3mf writer
NS = ('xmlns="http://schemas.microsoft.com/3dmanufacturing/core/2015/02" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" '
      'xmlns:p="http://schemas.microsoft.com/3dmanufacturing/production/2015/06" requiredextensions="p"')


def write_project(path, plates, project_settings, title=NAME):
    """plates: list of lists of dict(name, verts, tris, pos=(x, y), settings)."""
    n_plates = len(plates)
    cols = math.ceil(math.sqrt(n_plates))
    objs, build, cfg_obj, cfg_plate, rels = [], [], [], [], []
    oid = 0
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for pi, plate in enumerate(plates):
            ox, oy = (pi % cols) * BED * GAP, -(pi // cols) * BED * GAP
            inst = []
            for it in plate:
                oid += 1
                child, parent = 2 * oid - 1, 2 * oid
                mesh = "".join('<vertex x="%.4f" y="%.4f" z="%.4f"/>' % v for v in it["verts"])
                tri = "".join('<triangle v1="%d" v2="%d" v3="%d"/>' % tuple(t) for t in it["tris"])
                z.writestr("3D/Objects/object_%d.model" % oid,
                           '<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" %s>\n'
                           ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n <resources>\n  <object id="%d" p:UUID="%s" type="model">\n'
                           '   <mesh><vertices>%s</vertices><triangles>%s</triangles></mesh>\n  </object>\n </resources>\n</model>\n'
                           % (NS, child, uuid.uuid4(), mesh, tri))
                rels.append('<Relationship Target="/3D/Objects/object_%d.model" Id="rel-%d" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>' % (oid, oid))
                objs.append('  <object id="%d" p:UUID="%s" type="model">\n   <components>\n    <component p:path="/3D/Objects/object_%d.model" objectid="%d" p:UUID="%s" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n   </components>\n  </object>'
                            % (parent, uuid.uuid4(), oid, child, uuid.uuid4()))
                build.append('  <item objectid="%d" p:UUID="%s" transform="1 0 0 0 1 0 0 0 1 %.4f %.4f 0" printable="1"/>'
                             % (parent, uuid.uuid4(), ox + it["pos"][0], oy + it["pos"][1]))
                extra = "".join('    <metadata key="%s" value="%s"/>\n' % kv for kv in it["settings"].items())
                cfg_obj.append('  <object id="%d">\n    <metadata key="name" value="%s"/>\n    <metadata key="extruder" value="1"/>\n%s'
                               '    <part id="%d" subtype="normal_part">\n      <metadata key="name" value="%s"/>\n'
                               '      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n    </part>\n  </object>'
                               % (parent, it["name"], extra, child, it["name"]))
                inst.append('    <model_instance>\n      <metadata key="object_id" value="%d"/>\n      <metadata key="instance_id" value="0"/>\n'
                            '      <metadata key="identify_id" value="%d"/>\n    </model_instance>' % (parent, 100 + oid))
            cfg_plate.append('  <plate>\n    <metadata key="plater_id" value="%d"/>\n    <metadata key="plater_name" value="%s"/>\n'
                             '    <metadata key="locked" value="false"/>\n%s\n  </plate>' % (pi + 1, plate[0]["plate_name"], "\n".join(inst)))
        z.writestr("3D/3dmodel.model",
                   '<?xml version="1.0" encoding="UTF-8"?>\n<model unit="millimeter" xml:lang="en-US" %s>\n'
                   ' <metadata name="Application">BambuStudio-02.09.02.62</metadata>\n <metadata name="BambuStudio:3mfVersion">1</metadata>\n'
                   ' <metadata name="Title">%s</metadata>\n <metadata name="Description">%s</metadata>\n <resources>\n%s\n </resources>\n <build p:UUID="%s">\n%s\n </build>\n</model>\n'
                   % (NS, title, title + ". Settings are baked in for the Bambu Lab A1, 0.4 mm nozzle. See BUILD_GUIDE.md.", "\n".join(objs), uuid.uuid4(), "\n".join(build)))
        z.writestr("3D/_rels/3dmodel.model.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n %s\n</Relationships>\n' % "\n ".join(rels))
        z.writestr("_rels/.rels", '<?xml version="1.0" encoding="UTF-8"?>\n<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n'
                                  ' <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n</Relationships>\n')
        z.writestr("[Content_Types].xml", '<?xml version="1.0" encoding="UTF-8"?>\n<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
                                          ' <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>\n'
                                          ' <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>\n'
                                          ' <Default Extension="png" ContentType="image/png"/>\n <Default Extension="gcode" ContentType="text/x.gcode"/>\n</Types>\n')
        z.writestr("Metadata/model_settings.config", '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n%s\n%s\n  <assemble>\n  </assemble>\n</config>\n'
                   % ("\n".join(cfg_obj), "\n".join(cfg_plate)))
        z.writestr("Metadata/project_settings.config", project_settings)


# ---------------------------------------------------------------- g-code report
def moves(g):
    """yield (kind, line, x0, y0, x1, y1, e, pts) for every G0/G1/G2/G3 move.  Bambu Studio writes curves as arcs
    (G2 clockwise / G3 counter-clockwise, centre given by I/J relative to the start); pts are points along the move."""
    import math
    x = y = 0.0
    for line in g.splitlines():
        if not line.startswith(("G0", "G1", "G2", "G3")) or (len(line) > 2 and line[2] not in " \t"):
            yield "other", line, x, y, x, y, 0.0, []
            continue
        mx, my, me = re.search(r"X(-?[\d.]+)", line), re.search(r"Y(-?[\d.]+)", line), re.search(r"E(-?[\d.]+)", line)
        nx, ny = (float(mx.group(1)) if mx else x), (float(my.group(1)) if my else y)
        e = float(me.group(1)) if me else 0.0
        pts = [(nx, ny)]
        if line.startswith(("G2", "G3")):
            mi, mj = re.search(r"I(-?[\d.]+)", line), re.search(r"J(-?[\d.]+)", line)
            cx, cy = x + (float(mi.group(1)) if mi else 0.0), y + (float(mj.group(1)) if mj else 0.0)
            r = math.hypot(x - cx, y - cy)
            a0, a1 = math.atan2(y - cy, x - cx), math.atan2(ny - cy, nx - cx)
            if line.startswith("G2"):
                while a1 >= a0:
                    a1 -= 2 * math.pi
            else:
                while a1 <= a0:
                    a1 += 2 * math.pi
            n = max(2, int(abs(a1 - a0) * r / 0.5))
            pts = [(cx + r * math.cos(a0 + (a1 - a0) * k / n), cy + r * math.sin(a0 + (a1 - a0) * k / n)) for k in range(1, n + 1)]
        yield ("move" if (mx or my) else "e_only"), line, x, y, nx, ny, e, pts
        x, y = nx, ny


def gcode_report(g):
    t = re.search(r"total estimated time: ([^;\n]+)", g) or re.search(r"model printing time: ([^;\n]+)", g)
    w = re.search(r"total filament weight \[g\] : ([\d.,]+)", g) or re.search(r"filament used \[g\] = ([\d.,]+)", g)
    return (t.group(1).strip() if t else "?"), (w.group(1) if w else "?")


def spiral_report(g):
    """vase projects: count layers above the base whose extrusion is interrupted by a travel move."""
    layers, cur, on = [], None, False
    for kind, line, x0, y0, x1, y1, e, pts in moves(g):
        if line.startswith("; CHANGE_LAYER"):
            cur = [0, 0]
            layers.append(cur)
            on = False
        elif cur is not None and kind == "move":
            if e > 0:
                cur[0] += 1
                on = True
            elif on:
                cur[1] += 1
                on = False
    body = layers[4:-1]
    return len(body), sum(1 for l in body if l[1] > 0 and l[0] > 0)


def coverage_report(g, verts, tris):
    """compare the printed extent of every layer with a true cross-section of the mesh at that height:
    a layer that prints only part of the outline (a pinched-off region) shows up as a shortfall."""
    import numpy as np
    V, T = np.array(verts), np.array(tris)
    P = V[T]                                             # (n, 3, 3)
    zmin, zmax = P[:, :, 2].min(axis=1), P[:, :, 2].max(axis=1)

    def extent(z):
        sel = P[(zmin < z) & (zmax > z)]
        if len(sel) == 0:
            return None
        pts = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            p, q = sel[:, a], sel[:, b]
            m = (p[:, 2] - z) * (q[:, 2] - z) < 0
            u = ((z - p[m, 2]) / (q[m, 2] - p[m, 2]))[:, None]
            pts.append(p[m, :2] + u * (q[m, :2] - p[m, :2]))
        pts = np.vstack(pts)
        return pts[:, 0].max() - pts[:, 0].min(), pts[:, 1].max() - pts[:, 1].min()

    layers, cur = [], None
    for kind, line, x0, y0, x1, y1, e, pts in moves(g):
        if line.startswith("; CHANGE_LAYER"):
            cur = [1e9, -1e9, 1e9, -1e9, 0.0]
            layers.append(cur)
        elif line.startswith("; Z_HEIGHT:") and cur is not None:
            cur[4] = float(line.split(":")[1])
        elif cur is not None and kind == "move" and e > 0:
            for px, py in pts + [(x0, y0)]:          # arcs included: their extreme points lie between the end points
                cur[0], cur[1] = min(cur[0], px), max(cur[1], px)
                cur[2], cur[3] = min(cur[2], py), max(cur[3], py)
    worst, short, n, where = 1.0, 0, 0, []
    for l in layers[6:-6]:
        e = extent(l[4] - 0.12)
        if e is None or l[1] < l[0]:
            continue
        n += 1
        # the path runs half a line width inside the outline; allow 1 mm per axis on top of that
        r = min((l[1] - l[0] + 1.4) / max(e[0], 1.4), (l[3] - l[2] + 1.4) / max(e[1], 1.4))
        worst = min(worst, r)
        if r < 0.95:
            short += 1
            where.append(round(l[4], 1))
    return n, short, min(worst, 1.0), where[:6]


def recheck():
    """re-run the g-code checks on the existing projects without slicing again:  make_bambu_projects.py --check"""
    for key in PROJECTS:
        path = os.path.join(DEST, "RangerX_%s.3mf" % key)
        if not os.path.exists(path):
            continue
        print("== %s" % key)
        with zipfile.ZipFile(path) as z:
            for pi, (plate_name, plate) in enumerate(PROJECTS[key]["plates"]):
                name = "Metadata/plate_%d.gcode" % (pi + 1)
                if name not in z.namelist():
                    print("  plate %d NOT SLICED" % (pi + 1))
                    continue
                g = z.read(name).decode(errors="ignore")
                rel = plate[0][0]
                verts, tris = read_stl(os.path.join(STL, rel + "_" + rel.split("/")[0] + ".stl"))
                extra = ""
                if PROJECTS[key]["settings"].get("spiral_mode") == "1":
                    n, broken = spiral_report(g)
                    extra += " vase: %d layers, %d interrupted |" % (n, broken)
                if len(plate) == 1 and plate[0][1] == 1:
                    cn, short, worst, where = coverage_report(g, verts, tris)
                    extra += " outline: %d layers, %d incomplete (worst coverage %.0f %%) %s" % (cn, short, worst * 100, where if short else "")
                print("  plate %d %-30s%s" % (pi + 1, plate_name, extra))


def main():
    if "--check" in sys.argv:
        return recheck()
    os.makedirs(DEST, exist_ok=True)
    want = sys.argv[1:]
    sliced_path = os.path.join(ROOT, "out", "sliced.json")
    sliced = {}
    if os.path.exists(sliced_path):
        with open(sliced_path) as f:
            sliced = {(d["project"], d["plate"]): d for d in json.load(f)}
    for key, proj in PROJECTS.items():
        if want and not any(w in key for w in want):
            continue
        work = os.path.join(WORK, key)
        os.makedirs(work, exist_ok=True)
        machine, process, filament = write_presets(work, proj)
        # 1. let Bambu Studio write a project_settings.config for exactly these presets (tiny dummy cube)
        cube = os.path.join(work, "cube.stl")
        v = [(0, 0, 0), (5, 0, 0), (5, 5, 0), (0, 5, 0), (0, 0, 5), (5, 0, 5), (5, 5, 5), (0, 5, 5)]
        f = [(0, 2, 1), (0, 3, 2), (4, 5, 6), (4, 6, 7), (0, 1, 5), (0, 5, 4), (1, 2, 6), (1, 6, 5), (2, 3, 7), (2, 7, 6), (3, 0, 4), (3, 4, 7)]
        with open(cube, "wb") as fh:
            fh.write(b"\0" * 80 + struct.pack("<I", len(f)))
            for t in f:
                fh.write(struct.pack("<12fH", 0, 0, 0, *v[t[0]], *v[t[1]], *v[t[2]], 0))
        code, log = run_cli(["--arrange", "1", "--load-settings", machine + ";" + process, "--load-filaments", filament,
                             "--outputdir", work, "--export-3mf", "seed.3mf", cube], work)
        assert code == 0 and os.path.exists(os.path.join(work, "seed.3mf")), log
        with zipfile.ZipFile(os.path.join(work, "seed.3mf")) as z:
            settings = z.read("Metadata/project_settings.config").decode()
        ps = json.loads(settings)
        ps["curr_bed_type"] = BED_TYPE                    # the A1 ships with the textured PEI plate (presets default to Cool Plate)
        settings = json.dumps(ps, indent=4)
        # 2. assemble all plates
        plates, summary = [], []
        for pi, (plate_name, plate) in enumerate(proj["plates"]):
            items = []
            for rel, qty, over, label in plate:
                path = os.path.join(STL, rel + "_" + rel.split("/")[0] + ".stl")
                verts, tris = read_stl(path)
                lo, hi = bbox(verts)
                cx, cy = (lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2
                verts = [(x - cx, y - cy, zz - lo[2]) for x, y, zz in verts]
                for q in range(qty):
                    items.append(dict(name=label, verts=verts, tris=tris, size=(hi[0] - lo[0], hi[1] - lo[1]),
                                      settings=over, plate_name=plate_name, part=rel.split("/")[1]))
            if len(items) == 1:
                pos = [(BED / 2, BED / 2)]
            else:
                order = sorted(range(len(items)), key=lambda i: -items[i]["size"][1])
                packed = pack([items[i]["size"] for i in order])
                assert packed, "plate %d of %s does not fit" % (pi + 1, key)
                pos = [None] * len(items)
                for i, p in zip(order, packed):
                    pos[i] = p
            for it, p in zip(items, pos):
                assert it["size"][0] <= BED - 2 and it["size"][1] <= BED - 2, (it["name"], it["size"])
                it["pos"] = p
            plates.append(items)
        raw = os.path.join(work, "raw.3mf")
        write_project(raw, plates, settings, proj["title"])
        # 3. slice every plate with Bambu Studio itself and keep the file it writes
        final = "RangerX_%s.3mf" % key
        code, log = run_cli(["--slice", "0", "--outputdir", DEST, "--export-3mf", final, raw], work)
        ok = code == 0 and os.path.exists(os.path.join(DEST, final))
        for junk in os.listdir(DEST):                    # the CLI also drops loose g-code next to the project
            if junk.endswith(".gcode") or junk == "result.json":
                os.remove(os.path.join(DEST, junk))
        print("\n== %s  ->  %s  (exit %d)" % (key, "projects/" + final if ok else "FAILED", code))
        if not ok:
            print("\n".join(log[-8:]))
            continue
        with zipfile.ZipFile(os.path.join(DEST, final)) as z:
            names = z.namelist()
            for pi, plate in enumerate(plates):
                gname = "Metadata/plate_%d.gcode" % (pi + 1)
                label = plate[0]["plate_name"]
                if gname not in names:
                    print("  plate %d %-22s NOT SLICED" % (pi + 1, label))
                    continue
                g = z.read(gname).decode(errors="ignore")
                t, w = gcode_report(g)
                extra = ""
                if "Body" in key and len(plate) == 1:
                    cn, short, worst, where = coverage_report(g, plate[0]["verts"], plate[0]["tris"])
                    extra = " | outline: %d layers, %d incomplete (worst coverage %.0f %%) %s" % (cn, short, worst * 100, where if short else "")
                if proj["settings"].get("spiral_mode") == "1":
                    n, broken = spiral_report(g)
                    cn, short, worst, where = coverage_report(g, plate[0]["verts"], plate[0]["tris"])
                    extra = " | vase: %d layers, %d interrupted, %d incomplete (worst coverage %.0f %%) %s" % (n, broken, short, worst * 100, where if short else "")
                print("  plate %d %-22s %2d object(s)  time %-12s filament %s g%s" % (pi + 1, label, len(plate), t, w, extra))
                pnames = sorted({it["part"] for it in plate})
                try:
                    grams = float(w.replace(",", "."))
                except ValueError:
                    grams = None
                sliced[(key, label)] = dict(project=key, plate=label, index=pi + 1, parts=pnames, grams=grams, time=t, vase=extra.strip(" |"))
    with open(sliced_path, "w") as f:
        json.dump(list(sliced.values()), f, indent=1)


if __name__ == "__main__":
    main()
