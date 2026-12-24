"""A simplified 608 bearing spinner and a clearance test plate, built with CadQuery.
Run: pip install cadquery trimesh numpy && python spinner_family.py
Writes spinner_body.stl, spinner_cap.stl and clearance_plate.stl (millimetres) beside this script,
then re-opens each file and checks it. These are illustrations for this guide, not a printed part.
Nothing here has been printed."""
import sys
from pathlib import Path
import cadquery as cq
import numpy as np
import trimesh

OUT = Path(__file__).resolve().parent
# One constants block, millimetres.
BEARING_OD, BEARING_ID, BEARING_W = 22.0, 8.0, 7.0     # standard 608 bearing
SEAT_D = BEARING_OD                                    # tune on a test plate, not here
BODY_T = BEARING_W + 0.5
HUB_R = BEARING_OD / 2 + 4
LOBE_R, LOBE_PITCH_R, LOBE_HOLE, WEB_W = 11.0, 26.0, 9.0, 9.0
CAP_D, CAP_T = 30.0, 2.0
PEG_D = BEARING_ID - 0.4                               # 0.2 mm gap per side to the bore
PEG_L = BEARING_W + 0.5
PLATE_GAPS = [0.30, 0.40, 0.50, 0.60]                  # gap per side, one pin and hole per value
PIN_D, PLATE_T = 6.0, 2.4
DOT_D, DOT_PITCH = 1.5, 2.4                            # marker holes: 1 dot beside the first gap, 2 beside the second


def disc(x, y, r, h, z=0.0):
    return cq.Workplane("XY").workplane(offset=z).center(x, y).circle(r).extrude(h)


def body():
    solid = disc(0, 0, HUB_R, BODY_T)
    for k in range(3):
        a = np.radians(90 + 120 * k)
        x, y = LOBE_PITCH_R * np.cos(a), LOBE_PITCH_R * np.sin(a)
        solid = solid.union(disc(x, y, LOBE_R, BODY_T))
        web = (cq.Workplane("XY").center(x / 2, y / 2).rect(LOBE_PITCH_R, WEB_W).extrude(BODY_T)
               .rotate((x / 2, y / 2, 0), (x / 2, y / 2, 1), float(np.degrees(a))))
        solid = solid.union(web)
    for k in range(3):
        a = np.radians(90 + 120 * k)
        solid = solid.cut(disc(LOBE_PITCH_R * np.cos(a), LOBE_PITCH_R * np.sin(a), LOBE_HOLE / 2, BODY_T))
    return solid.cut(disc(0, 0, SEAT_D / 2, BODY_T))


def cap():
    return disc(0, 0, CAP_D / 2, CAP_T).union(disc(0, 0, PEG_D / 2, PEG_L, z=CAP_T))


def plate():
    n = len(PLATE_GAPS)
    pitch = PIN_D + 2 * max(PLATE_GAPS) + 7
    width, depth = pitch * n + 4, PIN_D + 2 * max(PLATE_GAPS) + 10
    p = cq.Workplane("XY").box(width, depth, PLATE_T, centered=(True, True, False))
    for i, g in enumerate(PLATE_GAPS):
        x = (i - (n - 1) / 2) * pitch
        p = p.cut(disc(x, 0, PIN_D / 2 + g, PLATE_T))
        for k in range(i + 1):                         # dots on one edge only, so the plate cannot be read backwards
            p = p.cut(disc(x + (k - i / 2) * DOT_PITCH, -depth / 2 + 2.2, DOT_D / 2, PLATE_T))
        p = p.union(disc(x, 0, PIN_D / 2, PLATE_T))    # the loose pin
    return p


def export_and_check(name, shape, want_bodies):
    path = OUT / f"{name}.stl"
    cq.exporters.export(shape, str(path), tolerance=0.01, angularTolerance=0.1)
    m = trimesh.load(path)                              # re-open the saved file
    bodies = len(m.split(only_watertight=False, repair=False))
    ok = (m.is_watertight and m.is_winding_consistent and m.is_volume
          and bodies == want_bodies and abs(m.bounds[0][2]) < 1e-6)
    print(f"REPORT {name}: watertight={m.is_watertight} winding={m.is_winding_consistent} "
          f"is_volume={m.is_volume} bodies={bodies} (want {want_bodies}) volume={m.volume:.1f} mm3 "
          f"size={np.round(m.extents, 2).tolist()} min_z={m.bounds[0][2]:.3f} ok={ok}")
    return ok


if __name__ == "__main__":
    results = [export_and_check("spinner_body", body(), 1),
               export_and_check("spinner_cap", cap(), 1),
               export_and_check("clearance_plate", plate(), 1 + len(PLATE_GAPS))]
    sys.exit(0 if all(results) else 1)
