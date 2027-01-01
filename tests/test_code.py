"""Run every script in code/ that needs no Blender, and prove the checker fails bad meshes.
Run from the repository root: python -m pytest -q tests"""
import contextlib, io, json, pathlib, shutil, subprocess, sys
import numpy as np
import pytest
import trimesh

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "code"), str(ROOT / "code/under-the-hood")]


def run(script, *args, cwd):
    return subprocess.run([sys.executable, str(script), *map(str, args)], cwd=cwd, capture_output=True, text=True)


def run_check_stl(*args):
    import check_stl
    out, err = io.StringIO(), io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = check_stl.main([*map(str, args)])
    except SystemExit as e:
        if e.code is None:
            code = 0
        elif isinstance(e.code, int):
            code = e.code
        else:
            err.write(f"{e.code}\n")
            code = 1
    return subprocess.CompletedProcess(["check_stl.py", *map(str, args)], code, out.getvalue(), err.getvalue())


@pytest.fixture(scope="session")
def code(tmp_path_factory):
    """A copy of code/, so the tests never write into the repository."""
    return pathlib.Path(shutil.copytree(ROOT / "code", tmp_path_factory.mktemp("repo") / "code"))


def block(path, *, drop=0, scale=1.0, lift=0.0):
    m = trimesh.creation.box(extents=(40, 20, 8)); m.apply_translation((0, 0, 4 + lift)); m.apply_scale(scale)
    m.update_faces(np.arange(len(m.faces)) >= drop); m.export(path)
    return path


@pytest.mark.parametrize("name,kw,args,exit_code,must_say", [
    ("good", {}, ["--volume", 6400], 0, "PASS watertight"),
    ("open mesh", {"drop": 1}, [], 1, "FAIL watertight"),
    ("floating", {"lift": 3}, [], 1, "FAIL sits on the bed"),
    ("inches", {"scale": 1 / 25.4}, [], 1, "modelled in inches"),
    ("missing hole", {}, ["--volume", 6173.8], 1, "FAIL volume"),
    ("two expected, one found", {}, ["--bodies", 2], 1, "FAIL body count"),
])
def test_check_stl(tmp_path, name, kw, args, exit_code, must_say):
    r = run_check_stl(block(tmp_path / "p.stl", **kw), "--size", 40, 20, 8, *args)
    assert r.returncode == exit_code and must_say in r.stdout and "Traceback" not in r.stderr, r.stdout + r.stderr


@pytest.mark.parametrize("script", ["spinner_family.py", "voxel_solid.py", "mesh_check_demo.py", "export_and_check.py"])
def test_script_runs(code, script):
    r = run(code / script, cwd=code)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("bad", ['.center(100, 0).hole(6.0)', '.hole(16.0)', '.hole(6.0, 1.0)'])
def test_quick_start_gate_catches_a_wrong_hole(tmp_path, bad):
    src = (ROOT / "code/export_and_check.py").read_text()
    assert ".hole(6.0)" in src
    (tmp_path / "m.py").write_text(src.replace(".hole(6.0)", bad))
    r = run(tmp_path / "m.py", cwd=tmp_path)
    assert r.returncode == 1 and "FAIL volume" in r.stdout, r.stdout + r.stderr


def test_under_the_hood_matches_the_committed_files(code):
    hood = code / "under-the-hood"
    assert run(hood / "box_with_hole.py", cwd=hood).returncode == 0
    assert run(hood / "iteration_demo.py", "--no-render", cwd=hood).returncode == 0
    assert [r["passes"] for r in json.loads((hood / "iterations/summary.json").read_text())] == [False, False, True]
    for f in ["outputs/box_with_hole.stl", "iterations/02_thin_solid.stl", "iterations/03_printable.stl", "iterations/summary.json"]:
        new, old = hood / f, ROOT / "code/under-the-hood" / f
        if f.endswith(".json"):
            same = [r["passes"] for r in json.loads(new.read_text())] == [r["passes"] for r in json.loads(old.read_text())]
        else:
            a, b = trimesh.load(new), trimesh.load(old)
            same = len(a.faces) == len(b.faces) and np.allclose(a.bounds, b.bounds, atol=1e-4) and np.isclose(a.volume, b.volume, rtol=1e-4)
        assert same, f"{f} is stale: re-run the script and commit it"
    assert run(hood / "mesh_check.py", hood / "iterations/01_open_shell.stl", cwd=hood).returncode == 1


def test_wall_estimate_is_repeatable_and_sees_a_thin_fin(tmp_path):
    import cadquery as cq
    from iteration_demo import wall_thickness_mm
    slab = cq.Workplane("XY").box(40, 20, 2.4, centered=(True, True, False))
    fin = slab.union(cq.Workplane("XY").workplane(offset=2.4).box(6, 0.3, 3, centered=(True, True, False)))
    cq.exporters.export(fin, str(tmp_path / "fin.stl")); m = trimesh.load(tmp_path / "fin.stl")
    a, b = wall_thickness_mm(m), wall_thickness_mm(m)
    assert a == b and a == pytest.approx(0.3, abs=0.01)


def test_clearance_plate_marks_and_fused_gap(tmp_path, monkeypatch):
    import spinner_family as s
    monkeypatch.setattr(s, "OUT", tmp_path)
    assert s.export_and_check("ok", s.plate(), 1 + len(s.PLATE_GAPS))
    m = trimesh.load(tmp_path / "ok.stl"); plate = max(m.split(only_watertight=False, repair=False), key=lambda b: b.volume)
    n = len(s.PLATE_GAPS)
    assert plate.euler_number == 2 - 2 * (n + n * (n + 1) // 2)      # n pin holes plus 1 + 2 + ... + n dots
    monkeypatch.setattr(s, "PLATE_GAPS", [0.0, 0.3])
    assert not s.export_and_check("fused", s.plate(), 3)             # a zero gap must be reported as fused


def test_voxel_gate_rejects_a_long_bridge(monkeypatch, tmp_path):
    import runpy
    src = (ROOT / "code/voxel_solid.py").read_text().replace("MAX_BRIDGE_MM = 1.6", "MAX_BRIDGE_MM = 0.5")
    (tmp_path / "v.py").write_text(src)
    with pytest.raises(ValueError, match="bridge"):
        runpy.run_path(str(tmp_path / "v.py"), run_name="__main__")


def test_render_is_not_clipped_or_dark(tmp_path):
    pytest.importorskip("bpy")
    for size in (20, 400):
        m = trimesh.creation.box(extents=(size, size * .75, size * .3)); m.export(tmp_path / "b.stl")
        r = subprocess.run([sys.executable, "-c", "import sys,runpy;sys.argv=['x','--','b.stl','b.png'];"
                            f"runpy.run_path({str(ROOT / 'code/under-the-hood/render_stl.py')!r},run_name='__main__');"
                            "import bpy,numpy as np;im=bpy.data.images.load(str(__import__('pathlib').Path('b.png').resolve()));"
                            "a=np.array(im.pixels[:]).reshape(600,800,4)[270:330,360:440,:3].mean();print('MEAN',a)"], cwd=tmp_path, capture_output=True, text=True)
        assert r.returncode == 0, r.stderr[-500:]
        assert float(r.stdout.split("MEAN")[1].split()[0]) > 0.3, f"{size} mm part is dark or clipped"
