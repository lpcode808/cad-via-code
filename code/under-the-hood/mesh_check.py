"""Run common mesh health checks with trimesh and print the results."""

import sys
from pathlib import Path

import trimesh


def check(path: Path) -> dict:
    mesh = trimesh.load(path, force="mesh")
    # Some exporters produce Scene; force="mesh" usually returns a Trimesh
    if not isinstance(mesh, trimesh.Trimesh):
        mesh = mesh.dump(concatenate=True)
    return {
        "path": str(path),
        "faces": int(len(mesh.faces)),
        "vertices": int(len(mesh.vertices)),
        "is_watertight": bool(mesh.is_watertight),
        "is_winding_consistent": bool(mesh.is_winding_consistent),
        "is_volume": bool(mesh.is_volume),
        "volume_mm3": float(mesh.volume) if mesh.is_volume else None,
        "extents_mm": [float(x) for x in mesh.extents],
    }


def main() -> None:
    if len(sys.argv) < 2:
        path = Path(__file__).resolve().parent / "outputs" / "box_with_hole.stl"
    else:
        path = Path(sys.argv[1])
    result = check(path)
    for key, value in result.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
