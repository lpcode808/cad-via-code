"""Test matrix: six hardening patches plus boundary meshes. Put this file in tests/ and run
  python -m pytest -q tests/test_matrix.py -rx
The render rows need Blender: the bpy wheel (Python 3.13) or the blender app on the path. Without either they are skipped.
xfail rows are known gaps: a wrong part that check_stl.py passes. They are strict, so closing a gap turns the row red until you update it."""
import contextlib, io, json, os, pathlib, re, shutil, subprocess, sys
import cadquery as cq
import numpy as np
import pytest
import trimesh

ROOT = pathlib.Path(os.environ.get("MATRIX_ROOT", pathlib.Path(__file__).resolve().parent.parent)).resolve()
CODE, HOOD = ROOT / "code", ROOT / "code/under-the-hood"
sys.path[:0] = [str(CODE), str(HOOD)]
SMALL, BIG320, BIG400 = (40, 20, 8), (320, 160, 8), (400, 200, 8)


# ---------- parts ----------
def plate(size=SMALL, at=(0, 0), d=6, depth=None, hole=True):
    b = cq.Workplane("XY").box(*size, centered=(True, True, False))
    return b.faces(">Z").workplane().center(*at).hole(d, depth) if hole else b

def disc(d): return cq.Workplane("XY").circle(d / 2).extrude(8)

def vol(size): return round(size[0] * size[1] * size[2] - np.pi * 9 * size[2], 1)     # box minus one 6 mm through hole

def cube(x=0, y=0, z=0):
    m = trimesh.creation.box(extents=(10, 10, 10)); m.apply_translation((x, y, z + 5)); return m

def raw(m, faces): return trimesh.Trimesh(m.vertices, faces, process=False)

def join(*m): return trimesh.util.concatenate(m)

def wall(): return trimesh.Trimesh([[-5, -5, 0], [5, 5, 0], [5, 5, 10], [-5, -5, 10]], [[0, 1, 2], [0, 2, 3]])

def pinch():
    """One closed body whose two ends meet at a single corner point."""
    import voxel_solid as v
    o = np.zeros((7, 6, 2), bool)
    for x, y, z in [(2, 0, 0), (1, 0, 0), (0, 0, 0), (0, 1, 0), (0, 2, 0), (0, 3, 0), (1, 3, 0), (2, 3, 0), (3, 3, 0), (4, 3, 0),
                    (5, 3, 0), (5, 3, 1), (5, 2, 1), (5, 1, 1), (4, 1, 1), (3, 1, 1)]:
        o[x, y, z] = True
    return v.boundary_mesh(o)

def save(part, path, ang=0.05):
    if isinstance(part, bytes): path.write_bytes(part)
    elif isinstance(part, trimesh.Trimesh): part.export(path)
    else: cq.exporters.export(part, str(path), tolerance=0.01, angularTolerance=ang)
    return path


# ---------- the checker ----------
def gate(path, *args):
    """Run the checker in this process. Returns (exit code, text), or ("CRASH", error).
    On a copy without check_stl.py it runs the older check in export_and_check.py, so both can be compared."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        try:
            if (CODE / "check_stl.py").exists():
                import check_stl
                code = check_stl.main([str(path), *map(str, args)])
            else:
                src = (CODE / "export_and_check.py").read_text()
                size = tuple(map(float, args[args.index("--size") + 1:][:3])) if "--size" in args else tuple(trimesh.load(path).extents)
                src = src[src.index('mesh = trimesh.load("part.stl")'):].replace('"part.stl"', repr(str(path)))
                exec(src, {"trimesh": trimesh, "np": np, "TARGET": size, "TOL": 0.05}); code = 0
        except SystemExit as e: code = e.code if isinstance(e.code, int) else 1
        except Exception as e: code = "CRASH"; out.write(f"{type(e).__name__}: {e}")
    return code, out.getvalue()

def gate_without_networkx(path, *args):
    """The original checker crashed on open meshes only when networkx was missing. It has to be blocked before trimesh loads."""
    src = f"import sys; sys.modules['networkx'] = None; sys.path.insert(0, {str(pathlib.Path(__file__).parent)!r}); import test_matrix as t; print(t.gate({str(path)!r}, *{args!r}))"
    r = subprocess.run([sys.executable, "-c", src], capture_output=True, text=True, env={**os.environ, "MATRIX_ROOT": str(ROOT)})
    assert r.returncode == 0, r.stderr[-300:]
    return __import__("ast").literal_eval(r.stdout)

def sized(s, *more): return ["--size", *s, "--volume", vol(s), *more]

M = cube()
MESHES = {  # name: (part, checker arguments, exit code, text that must appear)
    "good 40 mm part": (lambda: plate(), sized(SMALL), 0, "PASS volume"),
    "good 320 mm part": (lambda: plate(BIG320), sized(BIG320, "--volume-pct", 0.02), 0, "PASS volume"),
    "good 400 mm part": (lambda: plate(BIG400), sized(BIG400, "--volume-pct", 0.02), 0, "PASS volume"),
    "good 320 mm disc, exported at 0.05": (lambda: disc(320), ["--size", 320, 320, 8], 0, "PASS size"),
    "good 400 mm disc, exported at 0.05": (lambda: disc(400), ["--size", 400, 400, 8], 0, "PASS size"),
    "hole missing, 40 mm part": (lambda: plate(hole=False), sized(SMALL), 1, "FAIL volume"),
    "hole missing, 320 mm part, --volume-pct 0.02": (lambda: plate(BIG320, hole=False), sized(BIG320, "--volume-pct", 0.02), 1, "FAIL volume"),
    "hole missing, 400 mm part, --volume-pct 0.02": (lambda: plate(BIG400, hole=False), sized(BIG400, "--volume-pct", 0.02), 1, "FAIL volume"),
    "hole moved right off the part": (lambda: plate(at=(100, 0)), sized(SMALL), 1, "FAIL volume"),
    "hole 1 mm deep, should go through": (lambda: plate(depth=1), sized(SMALL), 1, "FAIL volume"),
    "hole 3 mm wide, radius typed as diameter": (lambda: plate(d=3), sized(SMALL), 1, "FAIL volume"),
    "hole 16 mm wide, should be 6": (lambda: plate(d=16), sized(SMALL), 1, "FAIL volume"),
    "open: one triangle missing": (lambda: raw(M, M.faces[1:]), ["--size", 10, 10, 10], 1, "FAIL watertight"),
    "non-manifold: blocks share one edge": (lambda: join(cube(), cube(10, 0, 10)), ["--size", 20, 10, 20], 1, "FAIL watertight"),
    "non-manifold: blocks share one corner": (lambda: join(cube(), cube(10, 10, 10)), ["--size", 20, 20, 20], 1, "FAIL body count"),
    "non-manifold: faces touch, never joined": (lambda: join(cube(), cube(10)), ["--size", 20, 10, 10], 1, "FAIL watertight"),
    "non-manifold: wall left inside": (lambda: join(cube(), wall()), ["--size", 10, 10, 10], 1, "FAIL watertight"),
    "non-manifold: duplicate triangle": (lambda: raw(M, np.vstack([M.faces, M.faces[:1]])), ["--size", 10, 10, 10], 1, "FAIL watertight"),
    "overlapping blocks, never joined": (lambda: join(cube(), cube(5)), ["--size", 15, 10, 10], 1, "FAIL body count"),
    "one triangle flipped": (lambda: raw(M, np.vstack([M.faces[:1, ::-1], M.faces[1:]])), ["--size", 10, 10, 10], 1, "FAIL winding"),
    "whole mesh inside out": (lambda: raw(M, M.faces[:, ::-1]), ["--size", 10, 10, 10], 1, "FAIL is a solid volume"),
    "part built in inches": (lambda: plate().val().scale(1 / 25.4), ["--size", *SMALL], 1, "modelled in inches"),
    "empty file": (lambda: b"", ["--size", *SMALL], 1, "FAIL file"),
    "web page saved as .stl": (lambda: b"<!DOCTYPE html><html></html>", ["--size", *SMALL], 1, "FAIL file"),
}

@pytest.mark.parametrize("name", MESHES)
def test_p01_checker(tmp_path, name):
    part, args, want, say = MESHES[name]
    path = save(part(), tmp_path / "part.stl")
    code, out = gate_without_networkx(path, *args) if name.startswith("open") else gate(path, *args)
    assert code == want and say in out, f"exit {code}\n{out}"

def test_p01_checker_half_a_download(tmp_path):
    whole = save(plate(), tmp_path / "a.stl").read_bytes()
    code, out = gate(save(whole[:len(whole) // 2], tmp_path / "part.stl"), "--size", *SMALL)
    assert code == 1 and "FAIL file" in out, f"exit {code}\n{out}"

def test_p01_checker_step_file(tmp_path):
    cq.exporters.export(plate(), str(tmp_path / "part.step"))
    code, out = gate(tmp_path / "part.step", "--size", *SMALL)
    assert code == 1 and "FAIL file" in out, f"exit {code}\n{out}"

@pytest.mark.parametrize("d", [320, 400])
def test_p01_trap_correct_disc_fails_when_exported_coarsely(tmp_path, d):
    code, out = gate(save(disc(d), tmp_path / "part.stl", ang=0.1), "--size", d, d, 8)
    assert code == 1 and "size" in out, f"exit {code}\n{out}"

GAPS = {
    "hole moved 12 mm, still inside": (lambda: plate(at=(12, 0)), sized(SMALL)),
    "hole 7 mm deep in 8 mm": (lambda: plate(depth=7), sized(SMALL)),
    "hole breaks through the side": (lambda: plate(at=(18, 0)), sized(SMALL)),
    "hole missing, 320 mm part, default tolerance": (lambda: plate(BIG320, hole=False), sized(BIG320)),
    "hole missing, 400 mm part, default tolerance": (lambda: plate(BIG400, hole=False), sized(BIG400)),
    "non-manifold: one body pinched to a point": (pinch, []),
}

@pytest.mark.xfail(strict=True, raises=AssertionError, reason="known gap: the checker passes this wrong part")
@pytest.mark.parametrize("name", GAPS)
def test_gap_checker(tmp_path, name):
    part, args = GAPS[name]
    code, out = gate(save(part(), tmp_path / "part.stl"), *args)
    if code == "CRASH": pytest.fail(out)
    bad = [l for l in out.splitlines() if l.startswith("FAIL") and "min z" not in l and "z = 0" not in l]     # the pinch mesh floats on purpose
    assert bad, out

def run(script, *args, cwd, **kw):
    return subprocess.run([sys.executable, str(script), *map(str, args)], cwd=cwd, capture_output=True, text=True, **kw)

@pytest.fixture(scope="session")
def code(tmp_path_factory):
    return pathlib.Path(shutil.copytree(CODE, tmp_path_factory.mktemp("repo") / "code"))

def test_p01_mesh_check_exit_code_on_open_shell(code):
    r = run(code / "under-the-hood/mesh_check.py", HOOD / "iterations/01_open_shell.stl", cwd=code)
    assert r.returncode == 1 and "Traceback" not in r.stderr, r.stderr[-300:]

def test_p01_demo_runs_without_networkx(code):
    r = subprocess.run([sys.executable, "-c", "import sys,runpy;sys.modules['networkx']=None;runpy.run_path('mesh_check_demo.py',run_name='__main__')"],
                       cwd=code, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-300:]

@pytest.mark.parametrize("bad", [".end(2)", ".center(100, 0).hole(6.0)", ".hole(16.0)", ".hole(6.0, 1.0)"], ids=["missing", "off the part", "16 mm", "1 mm deep"])
def test_p01_quick_start_sample_wrong_hole(tmp_path, bad):
    src = (CODE / "export_and_check.py").read_text(); assert ".hole(6.0)" in src
    (tmp_path / "m.py").write_text(src.replace(".hole(6.0)", bad))
    r = run(tmp_path / "m.py", cwd=tmp_path)
    assert r.returncode == 1 and "FAIL volume" in r.stdout, r.stdout + r.stderr[-300:]


# ---------- hole finder (patch 07) ----------
HOLES = {  # name: (part, text that must appear, how many of the three cuts show a hole)
    "good 40 mm part": (lambda: plate(), "6.00 x 6.00 wide, centre at (0.00, 0.00)", 3),
    "moved 12 mm": (lambda: plate(at=(12, 0)), "centre at (12.00, 0.00)", 3),
    "7 mm deep in 8 mm": (lambda: plate(depth=7), "no hole here", 2),
    "1 mm deep": (lambda: plate(depth=1), "no hole here", 1),
    "breaks through the side": (lambda: plate(at=(18, 0)), "no hole here", 0),
    "3 mm wide": (lambda: plate(d=3), "3.00 x 3.00 wide", 3),
    "missing, 320 mm part": (lambda: plate(BIG320, hole=False), "no hole here", 0),
    "missing, 400 mm part": (lambda: plate(BIG400, hole=False), "no hole here", 0),
    "good 400 mm part": (lambda: plate(BIG400), "6.00 x 6.00 wide, centre at (0.00, 0.00)", 3),
}

@pytest.mark.skipif(not (CODE / "find_holes.py").exists(), reason="needs patch 07")
@pytest.mark.parametrize("name", HOLES)
def test_p07_find_holes(tmp_path, name):
    part, say, cuts = HOLES[name]
    r = run(CODE / "find_holes.py", save(part(), tmp_path / "part.stl"), cwd=tmp_path)
    assert r.returncode == 0 and say in r.stdout and r.stdout.count("wide, centre") == cuts, r.stdout + r.stderr[-300:]


# ---------- renders (patch 02) ----------
def render(size, tmp, how):
    stl, png = tmp / f"{size}.stl", tmp / f"{size}.png"
    trimesh.creation.box(extents=(size, size * .5, size * .2)).export(stl)
    script = HOOD / "render_stl.py"
    cmd = ["blender", "-b", "--factory-startup", "--python-exit-code", "1", "-P", str(script), "--", str(stl), str(png)] if how == "blender app" else \
          [sys.executable, "-c", f"import sys,runpy;sys.argv=['x','--',{str(stl)!r},{str(png)!r}];runpy.run_path({str(script)!r},run_name='__main__')"]
    r = subprocess.run(cmd, capture_output=True, text=True); assert r.returncode == 0, r.stderr[-400:]
    import matplotlib.image as im
    return im.imread(png)[..., :3]

@pytest.fixture(scope="session")
def small_render(tmp_path_factory):
    seen = {}
    def get(how):
        if how not in seen: seen[how] = render(40, tmp_path_factory.mktemp("ref"), how)
        return seen[how]
    return get

@pytest.mark.parametrize("how", ["blender app", "bpy wheel"])
@pytest.mark.parametrize("size", [320, 400])
def test_p02_large_part_looks_like_the_40_mm_part(tmp_path, small_render, how, size):
    if how == "bpy wheel": pytest.importorskip("bpy")
    elif not shutil.which("blender"): pytest.skip("no blender app")
    small, big = small_render(how), render(size, tmp_path, how)             # same shape, so the pictures should match
    off = float((np.abs(small - big).max(axis=2) > 0.04).mean())            # 0.04 sees a dark part against the grey background
    assert off < 0.005, f"{off:.1%} of the picture differs from the 40 mm render: clipped"
    lit = float(np.abs(big - big[0, 0]).max()); assert lit > 0.2, f"part is too dark to read (contrast {lit:.2f})"


# ---------- under the hood (patch 03) ----------
def test_p03_sample_sits_on_the_bed():
    assert abs(trimesh.load(HOOD / "outputs/box_with_hole.stl").bounds[0][2]) < 1e-6

def test_p03_summary_says_bodies_min_z_and_verdict():
    rows = json.loads((HOOD / "iterations/summary.json").read_text())
    assert all({"bodies", "min_z_mm", "passes"} <= set(r) for r in rows) and [r["passes"] for r in rows] == [False, False, True]

def test_p03_wall_estimate_repeats_and_sees_a_thin_fin(tmp_path):
    from iteration_demo import wall_thickness_mm
    fin = plate((40, 20, 2.4), hole=False).union(cq.Workplane("XY").workplane(offset=2.4).box(6, 0.3, 3, centered=(True, True, False)))
    m = trimesh.load(save(fin, tmp_path / "fin.stl")); a, b = wall_thickness_mm(m), wall_thickness_mm(m)
    assert a == b and a == pytest.approx(0.3, abs=0.01)


# ---------- clearance plate and voxels (patch 04) ----------
def test_p04_each_gap_is_marked_by_dots(tmp_path, monkeypatch):
    import spinner_family as s
    monkeypatch.setattr(s, "OUT", tmp_path); n = len(s.PLATE_GAPS)
    assert s.export_and_check("ok", s.plate(), 1 + n)
    big = max(trimesh.load(tmp_path / "ok.stl").split(only_watertight=False, repair=False), key=lambda b: b.volume)
    assert big.euler_number == 2 - 2 * (n + n * (n + 1) // 2)       # n pin holes and 1 + 2 + ... + n dots

def test_p04_zero_gap_is_reported_as_fused(tmp_path, monkeypatch):
    import spinner_family as s
    monkeypatch.setattr(s, "OUT", tmp_path); monkeypatch.setattr(s, "PLATE_GAPS", [0.0, 0.3])
    assert not s.export_and_check("fused", s.plate(), 3)

def test_p04_voxel_script_stops_on_a_long_bridge(tmp_path):
    src = (CODE / "voxel_solid.py").read_text(); assert "MAX_BRIDGE_MM = 1.6" in src, "no bridge limit"
    (tmp_path / "v.py").write_text(src.replace("MAX_BRIDGE_MM = 1.6", "MAX_BRIDGE_MM = 0.5"))
    r = run(tmp_path / "v.py", cwd=tmp_path); assert r.returncode != 0 and "bridge" in r.stderr

def test_p04_voxel_validator_rejects_a_point_pinch():
    import voxel_solid as v
    with pytest.raises(ValueError, match="vertex fan"): v.validate(pinch(), None)


# ---------- CI (patch 05) ----------
def sync_copy(tmp_path):
    d = tmp_path / "r"; shutil.copytree(ROOT, d, ignore=shutil.ignore_patterns(".git", "__pycache__", "dist", "_site")); return d

def sync(d): return run(d / "site/check_sync.py", "--code-only", cwd=d)

@pytest.mark.parametrize("what", ["clean copy", "embedded script edited", "tested_on edited"])
def test_p05_sync_check(tmp_path, what):
    d = sync_copy(tmp_path)
    if what.startswith("embedded"):
        p = d / "README.md"; t = p.read_text(); assert "TOL = 0.05 " in t; p.write_text(t.replace("TOL = 0.05 ", "TOL = 0.50 ", 1))
    if what.startswith("tested_on"):
        p = d / "lessons.json"; t = p.read_text(); a = '"tested_on": "one part measured.'; assert t.count(a) == 1; p.write_text(t.replace(a, '"tested_on": "ten parts measured.'))
    r = sync(d); assert (r.returncode == 0) == (what == "clean copy") and "--code-only" in (d / "site/check_sync.py").read_text(), r.stdout + r.stderr

def test_p05_workflow_runs_on_pull_requests_and_its_files_exist():
    t = (ROOT / ".github/workflows/checks.yml").read_text(); assert "pull_request:" in t
    files = set(re.findall(r"(?:python|-r) ((?:site|code)/\S+)", t)); assert files and all((ROOT / f).exists() for f in files), files

def test_p05_every_requirement_is_pinned():
    lines = [l for l in (CODE / "requirements.txt").read_text().splitlines() if l and not l.startswith("#")]
    loose = [l for l in lines if "==" not in l]; assert not loose, f"not pinned: {loose}"


# ---------- quick-start step 4 (patch 06) ----------
def step4(): return next(l for l in (ROOT / "README.md").read_text().splitlines() if l.startswith("4. "))

def test_p06_step4_same_on_both_pages(): assert step4() in (ROOT / "for-humans.md").read_text()

def test_p06_step4_command_runs_as_written(tmp_path):
    m = re.search(r"`python (check_stl\.py) (part_v1\.stl [^`]+)`", step4()); assert m, "step 4 gives no command to run"
    save(plate(), tmp_path / "part_v1.stl"); shutil.copy(CODE / m[1], tmp_path)
    r = run(tmp_path / m[1], *m[2].split(), cwd=tmp_path); assert r.returncode == 0, r.stdout + r.stderr[-300:]
    assert "SKIP" not in r.stdout or "SKIP" in step4(), "step 4 says every line passes, but a line says SKIP"

def test_p06_step4_link_gives_the_script_not_a_web_page():
    assert "check_stl.py](" in step4(), "step 4 names no script"
    assert "/blob/" not in step4() or "raw" in step4().lower(), "saving a GitHub page view saves HTML, which Python cannot run"

def test_p06_install_line_covers_the_checker():
    line = next((l for l in (ROOT / "README.md").read_text().splitlines() if l.startswith("python -m pip install")), "")
    assert {"cadquery", "trimesh", "numpy", "scipy", "networkx", "lxml"} <= set(line.split()), line or "no setup block"
