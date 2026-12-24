"""Three-iteration see-your-own-work demo.

Iteration 1: deliberate non-watertight / too-thin flawed mesh (open shell).
Iteration 2: close the shell but leave a wall thinner than a 0.8 mm target.
Iteration 3: solid bracket with a printable wall thickness.

Each iteration writes an STL, runs trimesh checks, and (optionally) a still.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import cadquery as cq
import numpy as np
import trimesh

ROOT = Path(__file__).resolve().parent
ITERS = ROOT / "iterations"
ITERS.mkdir(parents=True, exist_ok=True)

# Minimum wall counted as "printable enough" for this toy demo (mm)
MIN_WALL_MM = 0.8


def wall_thickness_mm(mesh: trimesh.Trimesh, samples: int = 5000) -> float | None:
    """Rough wall thickness: from random surface points, shoot a ray inward and
    measure the distance to a far side that faces the opposite way (L72), so the
    tip of a cone does not count as a thin wall. Returns the 0.5th percentile, or
    None when the mesh is open or no two faces are parallel enough to be a wall.
    This is an estimate. It is not a slicer's wall analysis."""
    if not mesh.is_volume:
        return None
    points, face_idx = mesh.sample(samples, return_index=True, seed=0)   # np.random.seed does not reach trimesh
    normals = mesh.face_normals[face_idx]
    origins = points - normals * 1e-4
    hits, ray_idx, tri = mesh.ray.intersects_location(origins, -normals, multiple_hits=False)
    wall = np.einsum("ij,ij->i", mesh.face_normals[tri], normals[ray_idx]) < -0.9
    if not wall.any():
        return None
    return float(np.percentile(np.linalg.norm(hits - origins[ray_idx], axis=1)[wall], 0.5))


def export_stl(solid, path: Path) -> None:
    cq.exporters.export(solid, str(path))


def check_mesh(path: Path) -> dict:
    mesh = trimesh.load(path, force="mesh")
    if not isinstance(mesh, trimesh.Trimesh):
        mesh = mesh.dump(concatenate=True)
    extents = [float(x) for x in mesh.extents]
    wall = wall_thickness_mm(mesh)
    return {
        "path": str(path.relative_to(ROOT)),
        "faces": int(len(mesh.faces)),
        "is_watertight": bool(mesh.is_watertight),
        "is_winding_consistent": bool(mesh.is_winding_consistent),
        "is_volume": bool(mesh.is_volume),
        "volume_mm3": float(mesh.volume) if mesh.is_volume else None,
        "extents_mm": extents,
        "bodies": len(mesh.split(only_watertight=False, repair=False)),
        "min_z_mm": round(float(mesh.bounds[0][2]), 4),
        "wall_mm_estimate": None if wall is None else round(wall, 2),
        "wall_ok": bool(mesh.is_volume and (wall is None or wall >= MIN_WALL_MM)),
        "passes": bool(mesh.is_volume and len(mesh.split(only_watertight=False, repair=False)) == 1 and abs(mesh.bounds[0][2]) < 1e-3
                       and (wall is None or wall >= MIN_WALL_MM)),
    }


def iter1_open_shell(path: Path) -> dict:
    """Open U-channel: missing top face -> not a closed volume."""
    # A CadQuery solid is always watertight, so this broken mesh is written by
    # hand with trimesh instead.
    # Profile: three thin walls of a 40x20x10 channel, omit the top face.
    verts = [
        # bottom rectangle (z=0)
        [0, 0, 0],
        [40, 0, 0],
        [40, 20, 0],
        [0, 20, 0],
        # top of side walls (z=10) — no connecting top face
        [0, 0, 10],
        [40, 0, 10],
        [40, 20, 10],
        [0, 20, 10],
        # inner bottom for thin walls (0.4 mm) — still open
        [0.4, 0.4, 0],
        [39.6, 0.4, 0],
        [39.6, 19.6, 0],
        [0.4, 19.6, 0],
        [0.4, 0.4, 10],
        [39.6, 0.4, 10],
        [39.6, 19.6, 10],
        [0.4, 19.6, 10],
    ]
    # Faces for outer/inner sides and bottom only (no lid) -> open mesh
    faces = [
        # outer bottom
        [0, 1, 2],
        [0, 2, 3],
        # outer front / back / left / right walls
        [0, 1, 5],
        [0, 5, 4],
        [3, 2, 6],
        [3, 6, 7],
        [0, 3, 7],
        [0, 7, 4],
        [1, 2, 6],
        [1, 6, 5],
        # inner bottom (opposite winding relative to outer for thickness)
        [8, 10, 9],
        [8, 11, 10],
        # inner walls
        [8, 9, 13],
        [8, 13, 12],
        [11, 10, 14],
        [11, 14, 15],
        [8, 11, 15],
        [8, 15, 12],
        [9, 10, 14],
        [9, 14, 13],
        # rim bridges between outer and inner at z=0 only (still open at top)
        [0, 8, 9],
        [0, 9, 1],
        [1, 9, 10],
        [1, 10, 2],
        [2, 10, 11],
        [2, 11, 3],
        [3, 11, 8],
        [3, 8, 0],
    ]
    mesh = trimesh.Trimesh(vertices=verts, faces=faces, process=False)
    mesh.export(path)
    return check_mesh(path)


def iter2_thin_solid(path: Path) -> dict:
    """Closed solid bracket, but wall is only 0.4 mm (below MIN_WALL_MM)."""
    # Flat plate 40 x 20 x 0.4 mm with a mounting hole
    part = (
        cq.Workplane("XY")
        .box(40, 20, 0.4, centered=(True, True, False))
        .faces(">Z")
        .workplane()
        .hole(4)
    )
    export_stl(part, path)
    return check_mesh(path)


def iter3_printable(path: Path) -> dict:
    """Closed solid L-bracket with 2.4 mm walls — passes checks."""
    # L-bracket: 40 x 20 footprint, 21.2 mm tall, 2.4 mm thick, bottom face on z = 0
    base = cq.Workplane("XY").box(40, 20, 2.4, centered=(True, True, False))
    upright = (
        cq.Workplane("XY")
        .transformed(offset=(0, -10 + 1.2, 0))
        .box(40, 2.4, 21.2, centered=(True, True, False))
    )
    part = base.union(upright)
    # Mounting hole in the base
    part = part.faces("<Z").workplane(centerOption="CenterOfMass").hole(4)
    export_stl(part, path)
    return check_mesh(path)


def maybe_render(stl: Path, png: Path) -> bool:
    """Call headless Blender if available. Return True on success."""
    try:
        cmd = [
            "blender",
            "-b",
            "--factory-startup",
            "--python-exit-code",
            "1",
            "-P",
            str(ROOT / "render_stl.py"),
            "--",
            str(stl),
            str(png),
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
        if result.returncode != 0:
            print(result.stderr[-2000:] if result.stderr else result.stdout[-2000:])
            return False
        print(f"wrote {png}")
        return True
    except FileNotFoundError:
        print("blender not found; skipping render")
        return False
    except subprocess.TimeoutExpired:
        print("blender timed out; skipping render")
        return False


def main() -> None:
    do_render = "--no-render" not in sys.argv
    steps = [
        ("01_open_shell", iter1_open_shell),
        ("02_thin_solid", iter2_thin_solid),
        ("03_printable", iter3_printable),
    ]
    summary = []
    for name, fn in steps:
        stl = ITERS / f"{name}.stl"
        png = ITERS / f"{name}.png"
        print(f"\n=== {name} ===")
        result = fn(stl)
        print(json.dumps(result, indent=2))
        rendered = False
        if do_render:
            rendered = maybe_render(stl, png)
        else:
            rendered = png.exists()   # keep the stills from an earlier run
        result["rendered"] = rendered
        summary.append({"iteration": name, **result})

    report = ITERS / "summary.json"
    report.write_text(json.dumps(summary, indent=2) + "\n")
    print(f"\nwrote {report}")


if __name__ == "__main__":
    main()
