"""Test matrix: the hardening patches plus boundary and adversarial meshes. Put this file in tests/ and run
  python -m pytest -q tests/test_matrix.py -rx
The render rows need Blender: the bpy wheel (Python 3.13) or the blender app on the path. Without either they are skipped.
xfail rows are known gaps: a wrong part that check_stl.py passes. They are strict, so closing a gap turns the row red until you update it."""
import atexit, contextlib, functools, inspect, io, json, os, pathlib, re, runpy, shutil, stat, subprocess, sys, tempfile, tracemalloc, zipfile
import cadquery as cq
import matplotlib
import numpy as np
import pytest
import trimesh

ROOT = pathlib.Path(os.environ.get("MATRIX_ROOT", pathlib.Path(__file__).resolve().parent.parent)).resolve()
CODE, HOOD = ROOT / "code", ROOT / "code/under-the-hood"
sys.path[:0] = [str(CODE), str(HOOD)]
SMALL, BIG320, BIG400 = (40, 20, 8), (320, 160, 8), (400, 200, 8)
FONT = str(pathlib.Path(matplotlib.get_data_path()) / "fonts/ttf/DejaVuSans.ttf")      # letters from a system font differ in width from one machine to the next


# ---------- session-scoped geometry and STL cache ----------
class _MeshCache:
    """Session-scoped cache of CadQuery solids and read-only exported STL files."""
    def __init__(self):
        self.solids = {}       # canonical shape key -> CadQuery Workplane
        self.solid_keys = {}   # id(Workplane) -> canonical shape key
        self.stls = {}         # (shape_key, float(ang)) -> read-only Path
        self.root = None

    def clear(self, root=None):
        self.solids.clear()
        self.solid_keys.clear()
        self.stls.clear()
        self.root = root

    def solid(self, key, build):
        if key not in self.solids:
            obj = build()
            self.solids[key] = obj
            self.solid_keys.setdefault(id(obj), key)
        return self.solids[key]

    def stl(self, part, ang):
        key = self.solid_keys.get(id(part))
        if key is None:
            return None
        stl_key = (key, float(ang))
        if stl_key not in self.stls:
            if self.root is None:
                self.root = pathlib.Path(tempfile.mkdtemp(prefix="cad_test_stl_"))
                atexit.register(shutil.rmtree, self.root, True)
            from OCP.BRepTools import BRepTools
            for obj in (part.vals() if hasattr(part, "vals") else [part]):
                if hasattr(obj, "wrapped"):
                    BRepTools.Clean_s(obj.wrapped)
            cached = self.root / f"mesh_{len(self.stls)}.stl"
            cq.exporters.export(part, str(cached), tolerance=0.01, angularTolerance=ang)
            os.chmod(cached, stat.S_IRUSR | stat.S_IRGRP | stat.S_IROTH)
            self.stls[stl_key] = cached
        return self.stls[stl_key]


CACHE = _MeshCache()


@pytest.fixture(scope="session", autouse=True)
def _session_mesh_cache(tmp_path_factory):
    CACHE.clear(tmp_path_factory.mktemp("stl_cache"))
    yield CACHE
    CACHE.clear()


def cached_part(fn):
    sig = inspect.signature(fn)
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        bound = sig.bind(*args, **kwargs)
        bound.apply_defaults()
        key = (fn.__name__, tuple(bound.arguments.items()))
        return CACHE.solid(key, lambda: fn(*args, **kwargs))
    return wrapper


def cached_builder(key, fn):
    return lambda: CACHE.solid(key, fn)


# ---------- parts ----------
@cached_part
def plate(size=SMALL, at=(0, 0), d=6, depth=None, hole=True):
    b = cq.Workplane("XY").box(*size, centered=(True, True, False))
    return b.faces(">Z").workplane().center(*at).hole(d, depth) if hole else b

@cached_part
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
    else:
        cached = CACHE.stl(part, ang)
        if cached is not None: return cached
        cq.exporters.export(part, str(path), tolerance=0.01, angularTolerance=ang)
    return path


# ---------- the checker ----------
@functools.lru_cache(maxsize=None)
def _check_stl_source(code_dir):
    path = code_dir / "check_stl.py"
    return path.read_text() if path.exists() else ""

def known(args):
    """Leave out options an older checker does not have, so the same bad part can be tried on every version."""
    src = _check_stl_source(CODE)
    keep, use = [], True
    for a in args:
        if str(a).startswith("--"): use = f'"{a}"' in src or not src
        if use: keep.append(a)
    return keep

def gate(path, *args):
    """Run the checker in this process. Returns (exit code, text), or ("CRASH", error).
    On a copy without check_stl.py it runs the older check in export_and_check.py, so both can be compared."""
    out, args = io.StringIO(), known(args)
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

def test_p13_3mf_in_inches_is_measured_in_mm(tmp_path):
    whole, inch = tmp_path / "whole.3mf", tmp_path / "part.3mf"
    trimesh.load(save(plate(), tmp_path / "a.stl")).export(whole)
    with zipfile.ZipFile(whole) as a, zipfile.ZipFile(inch, "w") as b:
        for n in a.namelist(): b.writestr(n, a.read(n).replace(b'unit="millimeter"', b'unit="inch"'))
    assert b'unit="inch"' in b"".join(zipfile.ZipFile(inch).read(n) for n in zipfile.ZipFile(inch).namelist())
    assert gate(whole, *sized(SMALL, *hole(6, 0, 0)))[0] == 0
    code, out = gate(inch, "--size", *SMALL); assert code == 1 and "1016.0" in out and "its unit is the inch" in out, out      # a slicer opens it a metre wide
    assert "152.40 x 152.40 wide" in run_find_holes(inch).stdout

def test_p13_only_zero_size_triangles(tmp_path):
    code, out = gate(save(trimesh.Trimesh([[0, 0, 0], [1, 0, 0]], [[0, 0, 0], [0, 1, 1]], process=False), tmp_path / "part.stl"))
    assert code == 1 and "FAIL file has triangles" in out and "ignoring 2 zero-size" in out, out

@pytest.mark.parametrize("args", [["--min-wall", "nan"], ["--size", 40, 20, "inf"], ["--hole", "nan", 0, 0]], ids=lambda a: a[0])
def test_p13_not_a_number_is_refused(tmp_path, args):
    assert gate(save(b"", tmp_path / "part.stl"), *args)[0] == 2               # --min-wall nan used to turn the check off and say PASS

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

def run(script, *args, cwd, **kw):
    return subprocess.run([sys.executable, str(script), *map(str, args)], cwd=cwd, capture_output=True, text=True, **kw)

def run_find_holes(*args):
    """Run code/find_holes.py in-process with patched sys.argv and captured stdout/stderr."""
    script = CODE / "find_holes.py"
    out, err, old_argv = io.StringIO(), io.StringIO(), sys.argv
    sys.argv = [str(script), *map(str, args)]
    code = 0
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            runpy.run_path(str(script), run_name="__main__")
    except SystemExit as e:
        if e.code is None:
            code = 0
        elif isinstance(e.code, int):
            code = e.code
        else:
            err.write(f"{e.code}\n")
            code = 1
    finally:
        sys.argv = old_argv
    return subprocess.CompletedProcess([str(script), *map(str, args)], code, out.getvalue(), err.getvalue())


# ---------- closing the gaps (patch 08) ----------
def hole(*spec): return ["--hole", *spec]

@cached_part
def solid(size, *cuts):
    """A block with round holes, each (width, x, y) or (width, x, y, depth from the top)."""
    b = plate(size, hole=False)
    for d, x, y, *depth in cuts: b = b.cut(cq.Workplane("XY").workplane(offset=size[2] - (depth[0] if depth else size[2])).center(x, y).circle(d / 2).extrude(size[2]))
    return b

def grid(skip=0): return [(6, -165 + 30 * i, -75 + 30 * j) for i in range(12) for j in range(6)][skip:]

@cached_part
def dome(r=20): return cq.Workplane("XY").sphere(r).intersect(cq.Workplane("XY").box(3 * r, 3 * r, 3 * r, centered=(True, True, False)))

@cached_part
def dome_with_hole(): return dome().cut(cq.Workplane("XY").center(10, 0).circle(3).extrude(60))

@cached_part
def cone(r1, r2, h, z=0): return cq.Workplane(obj=cq.Solid.makeCone(r1, r2, h)).translate((0, 0, z))

def grown(m, k): m = m.copy(); m.apply_scale(k); m.apply_translation((0, 0, -m.bounds[0][2])); return m

def on_bed(m): return grown(m, 1)

@cached_part
def bracket(*drilled):
    """Two 4 mm arms, 20 mm apart, on one upright. The hole goes only through the arms named: "low", "high"."""
    b = plate((60, 30, 28), hole=False).cut(plate((50, 30, 20), hole=False).translate((5, 0, 4)))
    for arm in drilled: b = b.cut(cq.Workplane("XY").circle(3).extrude(4).translate((0, 0, {"low": 0, "high": 24}[arm])))
    return b

def bored_dome(plug=None):
    """A dome with a 6 mm hole beside its middle. The dome has hundreds of levels, so a thin plug is easy to step over."""
    d = dome().cut(cq.Workplane("XY").center(8, 0).circle(3).extrude(60))
    return d if plug is None else d.union(plug.translate((8, 0, 9.03)))

def horn(): return on_bed(trimesh.creation.torus(5, 5, major_sections=48, minor_sections=48))      # a ring whose hole has shrunk to a point

@cached_part
def ring(big, small): return cq.Workplane("XZ").center(big, 0).circle(small).revolve(360, (-big, 0, 0), (-big, 1, 0)).translate((0, 0, small))

@cached_part
def cup(): return cq.Workplane("XY").circle(40).extrude(90).faces(">Z").shell(-2)

SHAPES = {  # volume taken from the CAD model itself, so any FAIL is a false alarm
    "cup": cup, "ring": lambda: ring(20, 5), "300 mm dome": lambda: dome(150),
    "200 mm pipe": cached_builder(("SHAPES", "200 mm pipe"), lambda: cq.Workplane("XY").circle(100).circle(96).extrude(200)),
    "circle blended to a square": cached_builder(("SHAPES", "circle blended to a square"), lambda: cq.Workplane("XY").circle(20).workplane(offset=40).rect(20, 20).loft()),
    "ellipse": cached_builder(("SHAPES", "ellipse"), lambda: cq.Workplane("XY").ellipse(60, 25).extrude(10)),
    "house with a 10 degree roof": cached_builder(("SHAPES", "house with a 10 degree roof"), lambda: cq.Workplane("XZ").polyline([(0, 0), (100, 0), (100, 10), (50, 18.8), (0, 10)]).close().extrude(100)),
}

WAS_GAP = {  # the six gap rows of the 69-row matrix. Same parts and same commands, except that the moved hole now has a --hole to be compared with
    "hole moved 12 mm, still inside": (lambda: plate(at=(12, 0)), sized(SMALL, *hole(6, 0, 0)), "FAIL hole 6 at (0, 0)"),
    "hole 7 mm deep in 8 mm": (lambda: plate(depth=7), sized(SMALL), "FAIL volume"),
    "hole breaks through the side": (lambda: plate(at=(18, 0)), sized(SMALL), "FAIL volume"),
    "hole missing, 320 mm part, default tolerance": (lambda: plate(BIG320, hole=False), sized(BIG320), "FAIL volume"),
    "hole missing, 400 mm part, default tolerance": (lambda: plate(BIG400, hole=False), sized(BIG400), "FAIL volume"),
    "non-manifold: one body pinched to a point": (lambda: on_bed(pinch()), [], "FAIL pinched points"),
}
ATTACKS = {  # harder versions of the same faults
    "missing: 3 mm hole, 400 mm part": (lambda: plate(BIG400, hole=False), ["--volume", 639943.5], "FAIL volume"),
    "missing: 6 mm hole, 400 mm disc": (lambda: disc(400), ["--volume", 1005083.8], "FAIL volume"),
    "missing: 1 hole of 72, 400 mm part": (lambda: solid(BIG400, *grid(1)), ["--volume", 623714.0], "FAIL volume"),
    "missing: 1 hole of 72, 400 mm part, by position": (lambda: solid(BIG400, *grid(1)), sum([hole(*g) for g in grid()], []), "FAIL hole 6 at (-165, -75)"),
    "missing: same volume cut out elsewhere": (lambda: plate(hole=False).cut(cq.Workplane("XY").box(5.655, 5, 8).translate((20 - 5.655 / 2, 7.5, 4))), sized(SMALL, *hole(6, 0, 0)), "FAIL hole"),
    "moved: 0.1 mm": (lambda: plate(at=(0.1, 0)), sized(SMALL, *hole(6, 0, 0)), "FAIL hole"),
    "moved: 5 mm, 400 mm part": (lambda: plate(BIG400, at=(155, 0)), sized(BIG400, *hole(6, 150, 0)), "FAIL hole"),
    "moved: mirrored to the other side": (lambda: plate(at=(-12, 0)), sized(SMALL, *hole(6, 12, 0)), "FAIL hole"),
    "moved: 3 mm and 6 mm holes swapped": (lambda: solid(SMALL, (3, 10, 0), (6, -10, 0)), [*hole(6, 10, 0), *hole(3, -10, 0)], "FAIL hole 6 at (10, 0)"),
    "moved: square plate turned a quarter": (lambda: solid((40, 40, 8), (6, 0, 10)), ["--size", 40, 40, 8, *hole(6, 10, 0)], "FAIL hole"),
    "depth: 0.1 mm floor left": (lambda: plate(depth=7.9), hole(6, 0, 0), "FAIL hole"),
    "depth: 0.2 mm skin across the middle": (lambda: plate().union(cq.Workplane("XY").workplane(offset=4).circle(3).extrude(0.2)), hole(6, 0, 0), "blocked from 4.00 to 4.20"),
    "depth: 5 mm deep from the wrong side": (lambda: plate(depth=5).rotate((0, 0, 4), (1, 0, 4), 180), hole(6, 0, 0, 5), "FAIL hole"),
    "depth: 0.3 mm too deep": (lambda: plate(depth=5.3), hole(6, 0, 0, 5), "FAIL hole"),
    "arm: the lower one was never drilled": (lambda: bracket("high"), hole(6, 0, 0), "4.00 deep from the top, then a gap, then solid from 0.00 to 4.00"),
    "arm: the upper one was never drilled": (lambda: bracket("low"), hole(6, 0, 0), "4.00 deep from the bottom, then a gap, then solid from 24.00 to 28.00"),
    "arm: drilled through the wrong one": (lambda: bracket("low"), hole(6, 0, 0, 4), "FAIL hole"),
    "plug: 0.1 mm skin inside a dome": (lambda: bored_dome(cq.Workplane("XY").circle(3.05).extrude(0.1)), hole(6, 8, 0), "blocked from 9.03 to 9.13"),
    "plug: 0.2 mm ring inside a dome": (lambda: bored_dome(cq.Workplane("XY").circle(3.05).circle(2).extrude(0.2)), hole(6, 8, 0), "blocked from 9.03 to 9.23"),
    "plug: half the hole, inside a dome": (lambda: bored_dome(cq.Workplane("XY").circle(3.05).extrude(0.2).intersect(cq.Workplane("XY").box(10, 10, 9).translate((5.5, 0, 0)))), hole(6, 8, 0), "blocked from 9.03 to 9.23"),
    "shape: square hole of the same width": (lambda: plate(hole=False).faces(">Z").workplane().rect(6, 6).cutThruAll(), hole(6, 0, 0), "FAIL hole"),
    "side: breaks through by 0.1 mm": (lambda: plate(at=(17.1, 0)), hole(6, 17.1, 0), "FAIL hole"),
    "pinch: 400 mm part": (lambda: grown(pinch(), 170), [], "FAIL pinched points"),
    "pinch: ring whose hole shrank to a point": (horn, [], "FAIL pinched points"),
}
GOOD = {  # correct parts that a stricter checker could wrongly reject
    "through hole": (lambda: plate(), sized(SMALL, *hole(6, 0, 0))),
    "blind hole, 5 mm deep": (lambda: plate(depth=5), hole(6, 0, 0, 5)),
    "hole from below, 5 mm deep": (lambda: plate(depth=5).rotate((0, 0, 4), (1, 0, 4), 180), hole(6, 0, 0, -5)),
    "sideways hole": (lambda: plate(hole=False).faces(">X").workplane(centerOption="CenterOfBoundBox").hole(4), ["--axis", "x", *hole(4, 0, 4)]),
    "hole with a chamfered mouth": (lambda: plate().faces(">Z").edges("%CIRCLE").chamfer(0.5), hole(6, 0, 0)),
    "counterbored hole": (lambda: plate(hole=False).faces(">Z").workplane().cboreHole(6, 10, 5), hole(6, 0, 0)),
    "hole beside a 40 mm tower": (lambda: plate().union(cq.Workplane("XY").box(6, 6, 40, centered=(True, True, False)).translate((15, 0, 0))), hole(6, 0, 0)),
    "off-centre hole through a dome": (dome_with_hole, hole(6, 10, 0)),
    "bracket, both arms drilled": (lambda: bracket("low", "high"), hole(6, 0, 0)),
    "bracket, upper arm drilled, with its depth": (lambda: bracket("high"), hole(6, 0, 0, 4)),
    "bracket, lower arm drilled, with its depth": (lambda: bracket("low"), hole(6, 0, 0, -4)),
    "72 holes, 400 mm part": (lambda: solid(BIG400, *grid()), ["--volume", 623714.0, *sum([hole(*g) for g in grid()], [])]),
    "400 mm part, default tolerance": (lambda: plate(BIG400), sized(BIG400)),
    "400 mm disc, default tolerance": (lambda: disc(400), ["--volume", 1005309.6]),
    "dome": (dome, ["--volume", 16755.2]),
    "cone": (lambda: cone(20, 0, 40), ["--volume", 16755.2]),
    "block with every edge rounded": (lambda: plate(hole=False).edges().fillet(2), []),
    "hand sum used 3.14 for a small hole": (lambda: plate(), ["--volume", 6173.9]),
}

@pytest.mark.parametrize("name", WAS_GAP)
def test_p08_was_a_gap(tmp_path, name):
    part, args, say = WAS_GAP[name]
    code, out = gate(save(part(), tmp_path / "part.stl"), *args)
    assert code == 1 and say in out, f"exit {code}\n{out}"

@pytest.mark.parametrize("name", ATTACKS)
def test_p08_attack(tmp_path, name):
    part, args, say = ATTACKS[name]
    code, out = gate(save(part(), tmp_path / "part.stl"), *args)
    assert code == 1 and say in out, f"exit {code}\n{out}"

@pytest.mark.parametrize("name", GOOD)
def test_p08_no_false_alarm(tmp_path, name):
    part, args = GOOD[name]
    code, out = gate(save(part(), tmp_path / "part.stl"), *args)
    assert code == 0, f"exit {code}\n{out}"

@pytest.mark.parametrize("ang", [0.1, 0.2])
@pytest.mark.parametrize("name", SHAPES)
def test_p08_exact_volume_is_accepted(tmp_path, name, ang):
    part = SHAPES[name]()
    code, out = gate(save(part, tmp_path / "part.stl", ang), "--volume", part.val().Volume()); assert "PASS volume" in out, out

def test_p08_moved_hole_without_a_target_is_a_skip_not_a_silent_pass(tmp_path):
    code, out = gate(save(plate(at=(12, 0)), tmp_path / "part.stl"), *sized(SMALL))
    assert code == 0 and "SKIP holes not in your list" in out and "at (12.00, 0.00)" in out, out

SUMS = {  # correct parts with a rough hand sum. The tight default rejects them; --volume-pct 0.5 is the way out
    "3.14 for pi on a 100 mm disc": (lambda: disc(100), 62800, "3.1416"),
    "1 mm rounded corners left out": (lambda: plate(hole=False).edges("|Z").fillet(1), 6400, "too little"),
}

@pytest.mark.parametrize("name", SUMS)
def test_p08_trap_rough_hand_sum(tmp_path, name):
    if not known(["--hole"]): pytest.skip("the 0.5 percent default lets a rough sum through")
    part, volume, say = SUMS[name]
    path = save(part(), tmp_path / "part.stl")
    code, out = gate(path, "--volume", volume); assert code == 1 and say in out, out
    assert gate(path, "--volume", volume, "--volume-pct", 0.5)[0] == 0

@pytest.mark.parametrize("bad", [".hole(6.0, 7.0)", ".center(18, 0).hole(6.0)"], ids=["7 mm deep", "breaks the side"])
def test_p08_quick_start_sample_near_miss(tmp_path, bad):
    (tmp_path / "m.py").write_text((CODE / "export_and_check.py").read_text().replace(".hole(6.0)", bad))
    r = run(tmp_path / "m.py", cwd=tmp_path)
    assert r.returncode == 1 and "FAIL volume" in r.stdout, r.stdout + r.stderr[-300:]

def test_p08_quick_start_sample_accepts_a_dome(tmp_path):
    src = (CODE / "export_and_check.py").read_text(); i, j = src.index("part = "), src.index("cq.exporters")
    src = src[:i] + "part = cq.Workplane('XY').sphere(20).intersect(cq.Workplane('XY').box(60, 60, 60, centered=(True, True, False)))\n" + src[j:]
    (tmp_path / "m.py").write_text(src.replace("(40.0, 20.0, 8.0) ", "(40.0, 40.0, 20.0) ").replace("= 6173.8", "= 16755.2"))
    r = run(tmp_path / "m.py", cwd=tmp_path); assert r.returncode == 0, r.stdout + r.stderr[-300:]

FINDER = {  # name: (part, how many holes are listed over the three cuts)
    "0.1 mm floor left": (lambda: plate(depth=7.9), 2),
    "0.1 mm lid left": (lambda: plate(depth=7.9).rotate((0, 0, 4), (1, 0, 4), 180), 2),
    "loose block inside a C shape is not a hole": (lambda: plate((40, 40, 8), hole=False).cut(cq.Workplane("XY").box(30, 30, 20)).cut(cq.Workplane("XY").box(20, 10, 20).translate((15, 0, 0))).union(cq.Workplane("XY").box(8, 8, 8, centered=(True, True, False))), 0),
}

@pytest.mark.parametrize("name", FINDER)
def test_p08_find_holes(tmp_path, name):
    part, count = FINDER[name]
    r = run_find_holes(save(part(), tmp_path / "part.stl"))
    assert r.returncode == 0 and r.stdout.count("wide, centre") == count, r.stdout + r.stderr[-300:]


# ---------- known gaps ----------
@cached_part
def two(overlap, y=0): return plate((10, 10, 10), hole=False).union(plate((10, 10, 10), hole=False).translate((10 - overlap, y, 10 - overlap)))

@cached_part
def groove(gap): return plate((40, 30, 8), hole=False).cut(plate((10, 10, 8), hole=False)).cut(cq.Workplane("XY").center(0, 9 + gap).circle(4).extrude(8)).cut(plate((8, 10, 8), hole=False).translate((0, 14 + gap, 0)))

NECKS = {
    "round groove 0.2 mm from the flat side of a square hole": (lambda: groove(0.2), []),
    "neck: blocks overlap 0.05 mm along an edge": (lambda: two(0.05), []),
    "neck: blocks overlap 0.05 mm at a corner": (lambda: two(0.05, 9.95), []),
    "neck: cones joined by a 0.1 mm tip": (lambda: cone(5, 0.05, 5).union(cone(0.05, 5, 5, z=5)), []),
    "web: 0.05 mm between a hole and the side": (lambda: plate(at=(16.95, 0)), hole(6, 16.95, 0)),
    "web: 0.2 mm between two holes": (lambda: solid(SMALL, (6, -3.1, 0), (6, 3.1, 0)), []),
}
@cached_part
def far(gap, size=10): b = plate((size, size, 10), hole=False); return b.union(b.translate((size + gap, 0, 0)))

WAISTS = {
    "neck: smooth hourglass, 0.1 mm waist": (cached_builder(("WAISTS", "neck: smooth hourglass, 0.1 mm waist"), lambda: cq.Workplane("XZ").lineTo(5, 0).threePointArc((0.05, 5), (5, 10)).lineTo(0, 10).close().revolve(360, (0, 0, 0), (0, 1, 0))), []),
    "neck: blocks joined by a 0.2 mm wire": (cached_builder(("WAISTS", "neck: blocks joined by a 0.2 mm wire"), lambda: far(3).union(cq.Workplane("YZ").center(0, 5).circle(0.1).extrude(13))), []),
    "neck: 2 mm long wire, 400 mm part": (cached_builder(("WAISTS", "neck: 2 mm long wire, 400 mm part"), lambda: far(2, 200).union(cq.Workplane("YZ").center(33, 5).circle(0.15).extrude(200))), []),
    "neck: upright wire": (cached_builder(("WAISTS", "neck: upright wire"), lambda: plate((10, 10, 10), hole=False).union(plate((10, 10, 10), hole=False).translate((0, 0, 13))).union(cq.Workplane("XY").circle(0.1).extrude(15))), []),
    "neck: short wire between two rounded blocks": (cached_builder(("WAISTS", "neck: short wire between two rounded blocks"), lambda: (b := plate((60, 40, 20), hole=False).edges().fillet(6)).union(b.translate((61, 0, 0))).union(cq.Workplane("YZ").center(0, 10).circle(0.1).extrude(65))), []),
    "neck: diagonal wire": (cached_builder(("WAISTS", "neck: diagonal wire"), lambda: plate((10, 10, 10), hole=False).union(plate((10, 10, 10), hole=False).translate((14, 14, 14))).union(cq.Workplane(cq.Plane((0, 0, 5), normal=(1, 1, 1))).circle(0.1).extrude(24))), []),
    "neck: block hanging from an arm by a wire": (cached_builder(("WAISTS", "neck: block hanging from an arm by a wire"), lambda: plate((10, 10, 30), hole=False).union(plate((30, 10, 5), hole=False).translate((10, 0, 20))).union(plate((8, 8, 5), hole=False).translate((18, 0, 5))).union(cq.Workplane("XY").center(18, 0).circle(0.1).extrude(15).translate((0, 0, 7)))), []),
}
@cached_part
def block(x, y, z, at=(0, 0, 0)): return plate((x, y, z), hole=False).translate(at)
@cached_part
def rod(d, h, z=0): return cq.Workplane("XY").circle(d / 2).extrude(h).translate((0, 0, z))
@cached_part
def sheet(thick=0.2, wide=10): return far(3).union(block(11, wide, thick, (6.5, 0, 5)))
def turned(part, tmp, way=3):
    m = trimesh.load(save(part, tmp / "flat.stl")); m.apply_transform(trimesh.transformations.random_rotation_matrix(np.random.default_rng(way).random(3)))
    return on_bed(m)

# ---------- thin sheets (patch 12) ----------
SHEETS = {  # a sheet is all that joins two blocks: FAIL until --hinge names it or --min-wall allows it
    "lying flat, 0.2 mm": sheet,
    "lying flat, 0.39 mm": lambda: sheet(0.39),
    "standing up, 0.3 mm": lambda: far(3).union(block(11, 0.3, 10, (6.5, 0, 0))),
    "turned 45 degrees": lambda: sheet().rotate((0, 0, 0), (0, 0, 1), 45),
    "two strips side by side": lambda: sheet().cut(block(3, 3, 20, (6.5, 0, 0))),
    "with holes in it": lambda: sheet().cut(cq.Workplane("XY").pushPoints([(6.5, -3), (6.5, 0), (6.5, 3)]).circle(0.8).extrude(20)),
    "block carried by a 0.3 mm fin": lambda: block(30, 30, 3).union(block(0.3, 20, 10, (0, 0, 3))).union(block(12, 20, 6, (0, 0, 12))),
    "0.3 mm living hinge": lambda: THIN_BUT_FINE["0.3 mm living hinge"][0](),
    "two 0.3 mm snap-off tabs": cached_builder(("SHEETS", "two 0.3 mm snap-off tabs"), lambda: far(1).union(block(3, 1, 0.3, (5.5, -3, 0))).union(block(3, 1, 0.3, (5.5, 3, 0)))),
}

def suggested(out):
    """The --hinge option a FAIL line suggests, ready to use."""
    return re.search(r"add (--hinge [\d.]+(?: \d+)?)", out)[1].split()

@pytest.mark.parametrize("name", [*SHEETS, "turned any way up"])
def test_p12_sheet(tmp_path, name):
    path = save(SHEETS[name]() if name in SHEETS else turned(sheet(), tmp_path), tmp_path / "part.stl")
    code, out = gate(path); assert code == 1 and "FAIL thinnest spot" in out and "a sheet at" in out, out
    code, out = gate(path, "--min-wall", 0.4); assert code == 1 and "FAIL thinnest spot" in out, out
    hinge = suggested(out)
    code, out = gate(path, "--min-wall", 0.4, *hinge); assert code == 0 and "PASS hinge" in out and "PASS thinnest spot" in out, out
    code, out = gate(path, "--min-wall", hinge[1]); assert code == 0 and "PASS thinnest spot" in out, out

NOT_SHEETS = {  # thin, but nothing hangs from it, or something thicker holds the part together. Must pass even with --min-wall 0.4
    "0.4 mm sheet": lambda: sheet(0.4),
    "0.3 mm fin on a slab": cached_builder(("NOT_SHEETS", "0.3 mm fin on a slab"), lambda: block(40, 20, 3).union(block(30, 0.3, 8, (0, 0, 3)))),
    "heat sink, 20 fins of 0.3 mm": lambda: block(40, 40, 3).union(cq.Workplane("XY").pushPoints([(-19 + 2 * i, 0) for i in range(20)]).rect(0.3, 40).extrude(15)),
    "0.3 mm pane in a thick frame": lambda: block(40, 40, 5).cut(block(30, 30, 5)).union(block(32, 32, 0.3, (0, 0, 2))),
    "0.3 mm flange round a shaft": lambda: rod(10, 30).union(rod(30, 0.3, 12)),
    "sheet beside a thick bar": lambda: sheet().union(block(15, 3, 3, (6.5, 0, 0))),
    "0.3 mm rib between posts on a base": lambda: block(40, 10, 3).union(block(5, 5, 15, (-10, 0, 0))).union(block(5, 5, 15, (10, 0, 0))).union(block(18, 0.3, 10, (0, 0, 3))),
    "raised text": lambda: THIN_BUT_FINE["raised text"][0](),
    "engraved text": lambda: plate(hole=False).faces(">Z").workplane().text("Abg&8", 10, -0.6, fontPath=FONT),
    "six 0.35 mm flanges round a thick shaft": lambda: functools.reduce(lambda part, i: part.union(rod(34, 0.35, 3 + 4 * i)), range(6), rod(20, 30)),
    "0.3 mm disc in a wheel with one thick spoke": lambda: wheel(0.3).union(block(16, 2, 4, (11, 0, 0))),
    "0.3 mm tube with one thick rib": lambda: spool(0.3).union(block(2, 2, 17, (4.5, 0, 0))),
    "pipe with a 0.4 mm wall": lambda: rod(50, 20).cut(rod(49.2, 20)),
    "0.4 mm tube between two rings": lambda: spool(0.4),
    "0.4 mm disc between a hub and a rim": lambda: wheel(0.4),
    "0.3 mm bridge over a counterbore": lambda: block(20, 20, 8).cut(rod(10, 3)).cut(rod(5, 8)).union(rod(10.5, 0.3, 3)),
}

@pytest.mark.parametrize("name", NOT_SHEETS)
def test_p12_no_false_alarm(tmp_path, name):
    code, out = gate(save(NOT_SHEETS[name](), tmp_path / "part.stl", 0.1), "--min-wall", 0.4)
    assert code == 0 and "PASS thinnest spot" in out, out

# ---------- thin joints of any shape, and hinges that are meant (patch 14) ----------
@cached_part
def wheel(thick, z=3): return rod(10, 8).union(cq.Workplane("XY").circle(20).circle(17).extrude(8)).union(rod(36, thick, z))
@cached_part
def spool(wall): return rod(12, 5).union(rod(12, 5, 12)).union(rod(8, 17)).cut(rod(8 - 2 * wall, 20))
def spool_with_sides(n, wall, r=6):
    prism = lambda r, h, z=0: cq.Workplane("XY").workplane(offset=z).polygon(n, 2 * r).extrude(h)
    return prism(r + 2, 4).union(prism(r + 2, 4, 14)).union(prism(r, 18)).cut(prism(r - wall / np.cos(np.pi / n), 18))
@cached_part
def leaves(thick, gap=2): return block(20, 20, 3, (-10 - gap / 2, 0, 0)).union(block(20, 20, 3, (10 + gap / 2, 0, 0))).union(block(gap + 2, 20, thick))
def prism(points, y=20): return cq.Workplane("XZ").polyline(points).close().extrude(y)
def v_groove(left, half): return block(40, 20, 3).cut(prism([(-half, 3), (half, 3), (0, left)], 60).translate((0, 30, 0)))
def flexure(): return functools.reduce(lambda b, at: b.union(block(0.3, 6, 8, (*at, 0))), [(-10, -12.5), (-10, 12.5), (10, -12.5), (10, 12.5)], block(60, 40, 8).cut(block(50, 30, 8)).union(block(30, 20, 8)))
@cached_part
def blended(waist): return cq.Workplane("XZ").lineTo(10, 0).threePointArc((5 + waist / 2, 5), (10, 10)).lineTo(0, 10).threePointArc((5 - waist / 2, 5), (0, 0)).close().extrude(10)
def two_grooves(shift, thick, skew=0, bottom="round"):
    """A V groove from above and one from below that do not line up: the thinnest place runs at a slant from one to the other."""
    top = prism([(-2, 3), (2, 3), (shift / 2, 1.5 + thick / 2)], 60)
    under = prism([(-2, 0), (2, 0), (-shift / 2, 1.5 - thick / 2)], 60) if bottom == "V" else cq.Workplane("XZ").center(-shift / 2, 0).circle(1.5 - thick / 2).extrude(60)
    return block(40, 20, 3).cut(top.translate((0, 30, 0))).cut(under.translate((0, 30, 0)).rotate((0, 0, 0), (0, 0, 1), skew))
def round_tube(n, wall, inside=None, r=6):
    """A round tube between two rings, saved with only n flat sides, and perhaps another number inside. All corners are on the round shape."""
    many = lambda r, n, h, z=0: cq.Workplane("XY").workplane(offset=z).polygon(n, 2 * r).extrude(h)
    return many(r + 2, n, 4).union(many(r + 2, n, 4, 14)).union(many(r, n, 18)).cut(many(r - wall, inside or n, 18))
def rings_inside(wall): return rod(24, 20).cut(rod(24 - 2 * wall, 12, 4)).cut(rod(16, 20))
def blended_ring(thick):
    """A disc between a hub and a rim that gets thinner little by little from both sides."""
    both = cq.Workplane("XZ").moveTo(0, 0).lineTo(6, 0).threePointArc((11, 4 - thick / 2), (16, 0)).lineTo(20, 0).lineTo(20, 8)
    return both.lineTo(16, 8).threePointArc((11, 4 + thick / 2), (6, 8)).lineTo(0, 8).close().revolve(360, (0, 0, 0), (0, 1, 0))
def filleted_disc(thick, wide, r=1):
    """A disc between a hub and a rim, flat below, with a fillet at both ends of the thin part."""
    a, b = 11 - wide / 2, 11 + wide / 2
    top = cq.Workplane("XZ").moveTo(0, 0).lineTo(20, 0).lineTo(20, 8).lineTo(b + r, 8).lineTo(b + r, thick + r).radiusArc((b, thick), r)
    return top.lineTo(a, thick).radiusArc((a - r, thick + r), r).lineTo(a - r, 8).lineTo(0, 8).close().revolve(360, (0, 0, 0), (0, 1, 0))
def scattered(part, tmp):
    """The same shape with extra corners in random places, so the edges run every way."""
    m, rng = trimesh.load(save(part, tmp / "neat.stl", 0.2)), np.random.default_rng(5)
    for _ in range(3):
        k = (rng.random(len(m.faces)) < 0.5) & (m.area_faces > 0.05)
        (a, b, c), new = m.faces[k].T, len(m.vertices) + np.arange(k.sum())
        inner = (m.triangles[k] * rng.dirichlet((3, 3, 3), k.sum())[:, :, None]).sum(axis=1)
        m = trimesh.Trimesh(np.vstack([m.vertices, inner]), np.vstack([m.faces[~k], *(np.column_stack(t) for t in ((a, b, new), (b, c, new), (c, a, new)))]), process=False)
    return m

JOINTS = {  # name: (part, what the FAIL line has to suggest). The first three used to pass
    "sheet that blends into the blocks": (lambda tmp: blended(0.2), "0.20"),
    "0.3 mm disc between a hub and a rim": (lambda tmp: wheel(0.3), "0.30"),
    "0.3 mm tube between two bored rings": (lambda tmp: spool(0.3), "0.30"),
    "disc flush with the bottom": (lambda tmp: wheel(0.3, 0), "0.30"),
    "disc with holes in it": (lambda tmp: wheel(0.3).cut(cq.Workplane("XY").polarArray(11, 0, 360, 6).circle(2).extrude(20)), "0.30"),
    "disc, turned any way up": (lambda tmp: turned(wheel(0.3), tmp), "0.30"),
    "disc, triangles every way": (lambda tmp: scattered(wheel(0.3), tmp), "0.30"),
    "blended, turned any way up": (lambda tmp: turned(blended(0.2), tmp), "0.20"),
    "blended, triangles every way": (lambda tmp: scattered(blended(0.2), tmp), "0.20"),
    "square tube": (lambda tmp: spool_with_sides(4, 0.3), "0.30"),
    "hexagonal tube": (lambda tmp: spool_with_sides(6, 0.3), "0.30"),
    "living hinge flush with the bottom, 0.2 mm": (lambda tmp: leaves(0.2), "0.20"),
    "living hinge flush with the bottom, 0.25 mm": (lambda tmp: leaves(0.25), "0.25"),
    "V groove": (lambda tmp: v_groove(0.3, 3), "0.30"),
    "steep V groove": (lambda tmp: v_groove(0.3, 1.5), "0.30"),
    "stage on four flexure blades": (lambda tmp: flexure(), "0.30 4"),
    "three blocks in a row, two hinges": (lambda tmp: leaves(0.3).union(leaves(0.3).translate((22, 0, 0))), "0.30 2"),
    # patch 15: these used to pass, or were measured as much thicker than they are
    "two V grooves that do not line up": (lambda tmp: prism([(8.7, 5.6), (0.7, 5.6), (0.7, 2.9), (0.2, 1.6), (-0.7, 2.9), (-0.7, 5.6), (-8.7, 5.6), (-8.7, 0), (-0.7, 0), (0, 1.35), (0.7, 0), (8.7, 0)]), "0.32"),
    "V grooves 0.1 mm apart sideways": (lambda tmp: two_grooves(0.1, 0.2, bottom="V"), "0.23"),
    "V over a round groove, skewed": (lambda tmp: two_grooves(0.3, 0.2, 3), "0.20"),
    "24-sided tube, 0.35 mm": (lambda tmp: spool_with_sides(24, 0.35), "0.35"),
    "0.38 mm round tube, 12 sides": (lambda tmp: round_tube(12, 0.38), "0.38"),
    "0.38 mm round tube, 24 sides": (lambda tmp: round_tube(24, 0.38), "0.38"),
    "disc with 1 mm fillets, flat below": (lambda tmp: filleted_disc(0.2, 3), "0.20"),
    "disc with 1 mm fillets that nearly meet": (lambda tmp: filleted_disc(0.2, 0.5), "0.20"),
    # and these were found, but are near enough to the ones above to break with them
    "V grooves 0.3 mm apart, turned any way up": (lambda tmp: turned(two_grooves(0.3, 0.2, bottom="V"), tmp), "0.33"),
    "0.37 mm round tube, 60 sides outside and 44 inside": (lambda tmp: round_tube(60, 0.37, 44), "0.37"),
    "eight-sided tube, walls 0.37 mm": (lambda tmp: spool_with_sides(8, 0.37), "0.37"),
    "0.3 mm tube with the rings inside": (lambda tmp: rings_inside(0.3), "0.30"),
    "blended disc": (lambda tmp: blended_ring(0.3), "0.30"),
    "blended disc, triangles every way": (lambda tmp: scattered(blended_ring(0.305), tmp), "0.31"),
}

@pytest.mark.parametrize("name", JOINTS)
def test_p14_thin_joint(tmp_path, name):
    part, hinge = JOINTS[name]
    path = save(part(tmp_path), tmp_path / "part.stl", 0.1)
    code, out = gate(path); assert code == 1 and "FAIL thinnest spot" in out and f"--hinge {hinge}\n" in out, out
    code, out = gate(path, "--min-wall", 0.4, "--hinge", *hinge.split()); assert code == 0 and "PASS hinge" in out and "PASS thinnest spot" in out, out

def test_p14_tip_above_a_slanted_disc_is_not_a_neck(tmp_path):
    code, out = gate(save(turned(wheel(2), tmp_path, 2), tmp_path / "part.stl"))        # the lowest point of the hub hangs in the air over the disc
    assert code == 0, out

@cached_part
def two_kinds(): return leaves(0.3).union(leaves(0.2).translate((22, 0, 0)))
def tabs(): return SHEETS["two 0.3 mm snap-off tabs"]()
@cached_part
def wires(n=1, d=0.2, gap=3): return far(gap).union(cq.Workplane("YZ").pushPoints([(2 * i - n + 1, 5) for i in range(n)]).circle(d / 2).extrude(10 + gap))
def bridged(part): return part.union(block(5, 2, 2, (6.5, 4, 0)))              # something stronger beside the wire: nothing falls apart without it
HINGES = {  # (part, options, exit code, what the output has to say)
    "limit stays on for the rest of the part": (lambda: leaves(0.3).cut(rod(4, 9).translate((12, 7.8, 0))), ["--min-wall", 0.4, "--hinge", 0.3], 1, ["PASS hinge 0.3", "FAIL thinnest spot", "the hole at"]),
    "a second sheet nobody named": (two_kinds, ["--hinge", 0.3], 1, ["PASS hinge 0.3", "FAIL thinnest spot", "add --hinge 0.20"]),
    "both sheets named": (two_kinds, ["--hinge", 0.3, "--hinge", 0.2], 0, ["PASS hinge 0.3", "PASS hinge 0.2", "PASS thinnest spot"]),
    "wrong thickness": (lambda: leaves(0.2), ["--hinge", 0.3], 1, ["FAIL hinge 0.3", "0 found", "FAIL thinnest spot"]),
    "fewer than the brief says": (lambda: leaves(0.3), ["--hinge", 0.3, 2], 1, ["FAIL hinge 0.3", "1 found"]),
    "more than the brief says": (tabs, ["--hinge", 0.3], 1, ["FAIL hinge 0.3", "2 found"]),
    "named twice for two": (tabs, ["--hinge", 0.3, "--hinge", 0.3], 0, ["PASS hinge 0.3", "2 found"]),
    "no hinge in the part": (lambda: plate(), ["--hinge", 0.3], 1, ["FAIL hinge 0.3", "0 found", "PASS thinnest spot"]),
    "two tabs, one thinner": (lambda: far(1).union(block(3, 1, 0.3, (5.5, -3, 0))).union(block(3, 1, 0.2, (5.5, 3, 0))), ["--hinge", 0.3], 1, ["PASS hinge 0.3", "add --hinge 0.20"]),
    "two hinges on a narrow block": (lambda: leaves(0.3, 3).union(block(1, 20, 3)), ["--hinge", 0.3, 2], 0, ["PASS hinge 0.3", "2 found"]),
    "hinge thicker than the limit": (lambda: leaves(0.5), ["--hinge", 0.5], 0, ["PASS hinge 0.5", "PASS thinnest spot"]),
    "limit off, hinge still counted": (lambda: leaves(0.3), ["--min-wall", 0, "--hinge", 0.3, 2], 1, ["FAIL hinge 0.3", "1 found"]),
    "a wire is not a hinge": (lambda: WAISTS["neck: blocks joined by a 0.2 mm wire"][0](), ["--hinge", 0.2], 1, ["FAIL hinge 0.2", "FAIL thinnest spot"]),
    "a fin is not a hinge": (lambda: NOT_SHEETS["0.3 mm fin on a slab"](), ["--hinge", 0.3], 1, ["FAIL hinge 0.3", "PASS thinnest spot"]),
    "open mesh": (wall, ["--hinge", 0.3], 1, ["FAIL hinge 0.3", "not a closed solid"]),
}

@pytest.mark.parametrize("name", HINGES)
def test_p14_hinge_option(tmp_path, name):
    part, args, want, say = HINGES[name]
    code, out = gate(save(part(), tmp_path / "part.stl"), *args)
    assert code == want and all(text in out for text in say), f"exit {code}\n{out}"

BAD_SPECS = [["0"], ["-0.3"], ["0.3", "0"], ["0.3", "1.5"], ["0.3", "2", "1"], ["nan"]]
@pytest.mark.parametrize("spec", BAD_SPECS, ids=" ".join)
def test_p14_bad_hinge_option_is_refused(tmp_path, spec):
    assert gate(save(b"", tmp_path / "part.stl"), "--hinge", *spec)[0] == 2

# ---------- wires that are meant (patch 15) ----------
WIRES = {  # (part, what the FAIL line has to suggest)
    **{name: (WAISTS[name][0], hint) for name, hint in {"neck: blocks joined by a 0.2 mm wire": "0.20", "neck: 2 mm long wire, 400 mm part": "0.30", "neck: upright wire": "0.20",
       "neck: short wire between two rounded blocks": "0.20", "neck: diagonal wire": "0.20", "neck: block hanging from an arm by a wire": "0.20", "neck: smooth hourglass, 0.1 mm waist": "0.10"}.items()},
    "square wire, 0.25 x 0.35 mm": (lambda: far(3).union(block(11, 0.35, 0.25, (6.5, 0, 5))), "0.25"),
    "four wires": (lambda: wires(4), "0.20 4"),
    "three blocks in a row, two wires": (lambda: wires().union(wires().translate((13, 0, 0))), "0.20 2"),
    "wire beside a solid bar": (lambda: bridged(wires()), "0.20"),
    "two wires beside a solid bar": (lambda: bridged(wires(2, 0.3)), "0.30 2"),
}

@pytest.mark.parametrize("name", WIRES)
def test_p15_wire(tmp_path, name):
    part, wire = WIRES[name]
    path = save(part(), tmp_path / "part.stl", 0.1)
    code, out = gate(path); assert code == 1 and "FAIL thinnest spot" in out and f"--wire {wire}\n" in out, out
    code, out = gate(path, "--min-wall", 0.4, "--wire", *wire.split()); assert code == 0 and "PASS wire" in out and "PASS thinnest spot" in out, out

WIRE_OPTION = {  # (part, options, exit code, what the output has to say)
    "limit stays on for the rest of the part": (lambda: wires().cut(rod(4, 20).translate((0, 2.8, 0))), ["--min-wall", 0.4, "--wire", 0.2], 1, ["PASS wire 0.2", "FAIL thinnest spot", "the hole at"]),
    "a second wire nobody named": (lambda: wires(1, 0.3).union(wires(2).translate((0, 3, 0))), ["--wire", 0.3], 1, ["PASS wire 0.3", "add --wire 0.20 2"]),
    "both named": (lambda: wires(1, 0.3).union(wires(2).translate((0, 3, 0))), ["--wire", 0.3, "--wire", 0.2, 2], 0, ["PASS wire 0.3", "PASS wire 0.2", "PASS thinnest spot"]),
    "wrong thickness": (wires, ["--wire", 0.3], 1, ["FAIL wire 0.3", "0 found", "FAIL thinnest spot"]),
    "fewer than the brief says": (wires, ["--wire", 0.2, 2], 1, ["FAIL wire 0.2", "1 found"]),
    "more than the brief says": (lambda: wires(4), ["--wire", 0.2, 3], 1, ["FAIL wire 0.2", "4 found"]),
    "named twice for two": (lambda: wires(2), ["--wire", 0.2, "--wire", 0.2], 0, ["PASS wire 0.2", "2 found"]),
    "a nick in the wire": (lambda: wires(1, 0.3).cut(block(0.5, 1, 1, (6.5, 0, 4))), ["--wire", 0.3], 1, ["FAIL wire 0.3", "FAIL thinnest spot"]),
    "a sheet is not a wire": (lambda: leaves(0.3), ["--wire", 0.3], 1, ["FAIL wire 0.3", "0 found", "add --hinge 0.30"]),
    "a wire is still not a hinge": (wires, ["--hinge", 0.2], 1, ["FAIL hinge 0.2", "0 found", "add --wire 0.20"]),
    "a wire and a sheet": (lambda: wires().union(block(11, 3, 0.3, (6.5, 3, 5))), ["--wire", 0.2, "--hinge", 0.3], 0, ["PASS wire 0.2", "PASS hinge 0.3", "PASS thinnest spot"]),
    "a pin that ends in the air is not a wire": (lambda: block(20, 20, 5).union(rod(0.3, 10)), ["--wire", 0.3], 1, ["FAIL wire 0.3", "0 found", "PASS thinnest spot"]),
    "wire thicker than the limit": (lambda: wires(1, 0.6), ["--wire", 0.6], 0, ["PASS wire 0.6", "PASS thinnest spot"]),
    "higher limit": (lambda: wires(1, 0.6), ["--min-wall", 0.8, "--wire", 0.6], 0, ["PASS wire 0.6", "PASS thinnest spot"]),
    "limit off, wire still counted": (wires, ["--min-wall", 0, "--wire", 0.2, 2], 1, ["FAIL wire 0.2", "1 found"]),
    "open mesh": (wall, ["--wire", 0.3], 1, ["FAIL wire 0.3", "not a closed solid"]),
}

@pytest.mark.parametrize("name", WIRE_OPTION)
def test_p15_wire_option(tmp_path, name):
    part, args, want, say = WIRE_OPTION[name]
    code, out = gate(save(part(), tmp_path / "part.stl", 0.1), *args)
    assert code == want and all(text in out for text in say), f"exit {code}\n{out}"

@pytest.mark.parametrize("spec", BAD_SPECS, ids=" ".join)
def test_p15_bad_wire_option_is_refused(tmp_path, spec):
    assert gate(save(b"", tmp_path / "part.stl"), "--wire", *spec)[0] == 2

ROUND_ENOUGH = {  # sound round walls saved with few triangles: the file measures a little under 0.4 mm between the flat sides
    **{f"0.4 mm tube, {n} sides, {2 * r} mm wide": (lambda n=n, r=r: round_tube(n, 0.4, None, r)) for n in (12, 19, 24, 48) for r in (6, 20)},
    "0.42 mm tube, 60 sides outside and 44 inside": lambda: round_tube(60, 0.42, 44),
    "0.45 mm tube with the rings inside": lambda: rings_inside(0.45),
    "0.42 mm blended disc": lambda: blended_ring(0.42),
    "0.42 mm disc with fillets": lambda: filleted_disc(0.42, 0.5),
    "0.42 mm between two grooves": lambda: two_grooves(0.1, 0.42, 1),
}

@pytest.mark.parametrize("name", ROUND_ENOUGH)
def test_p15_no_false_alarm(tmp_path, name):
    code, out = gate(save(ROUND_ENOUGH[name](), tmp_path / "part.stl", 0.1), "--min-wall", 0.4)
    assert code == 0 and "PASS thinnest spot" in out, out

def test_p15_boxes_finds_every_pair():
    import check_stl
    rng = np.random.default_rng(1)
    low, ask = rng.random((900, 3)) * 50, rng.random((300, 3)) * 50
    high, to = low + rng.random((900, 3)) ** 8 * 40, ask + rng.random((300, 3)) ** 4 * 10
    found = [pair for i, j in check_stl.Boxes(low, high).pairs(ask, to, most=500) for pair in zip(i.tolist(), j.tolist())]
    want = np.argwhere(((ask[:, None] <= high) & (to[:, None] >= low)).all(axis=2))
    assert len(found) == len(want) > 300 and set(found) == set(map(tuple, want.tolist()))

def link(i, d=3.2):
    return cq.Workplane("XZ").center(8, 0).circle(d / 2).revolve(360, (-8, 0, 0), (-8, 1, 0)).rotate((0, 0, 0), (1, 0, 0), 45 if i % 2 else -45).translate((i * 12.5, 0, 0))
def knuckle_hinge(gap=0.35):
    across = lambda d, long: rod(d, long).rotate((0, 0, 0), (0, 1, 0), 90).translate((-long / 2, 0, 5))
    pin = block(9, 10, 10, (-10.5, 0, 0)).union(block(9, 10, 10, (10.5, 0, 0))).union(block(30, 20, 3, (0, -14.9, 0))).union(across(4, 30))
    return pin.add(block(12 - 2 * gap, 10, 10).union(block(12 - 2 * gap, 20, 3, (0, 14, 0))).cut(across(4 + 2 * gap, 40)))
def ball_and_socket(gap=0.35):
    ball = lambda r: cq.Workplane("XY").sphere(r).translate((0, 0, 8))
    return ball(6).union(rod(5, 10, 12)).add(rod(18, 12).cut(ball(6 + gap)))
def flexi(n=4):
    """Flat segments, each with a round knob in the socket of the next."""
    one = block(10, 14, 8).union(block(5, 4, 8, (6.5, 0, 0))).union(rod(6, 8).translate((10, 0, 0)))
    rest = one.cut(rod(7, 20).translate((-4, 0, 0))).cut(block(6, 5, 20, (-7, 0, 0)))
    return functools.reduce(lambda a, i: a.add(rest.translate((14 * i, 0, 0))), range(1, n), one)

PRINT_IN_PLACE = {  # sound parts that move, printed in one go: (part, bodies). They need no option but --bodies
    "chain of three links": (lambda tmp: on_bed(trimesh.load(save(link(0).add(link(1)).add(link(2)), tmp / "chain.stl", 0.1))), 3),
    "hinge with a trapped pin": (lambda tmp: knuckle_hinge(), 2),
    "ball in a socket": (lambda tmp: ball_and_socket(), 2),
    "ring that cannot leave its post": (lambda tmp: rod(8, 20).union(rod(14, 2)).union(rod(14, 2, 18)).add(rod(16, 4, 7).cut(rod(9, 40))), 2),
    "roller bearing": (lambda tmp: cq.Workplane("XY").circle(11).circle(9).extrude(7).add(cq.Workplane("XY").circle(6).circle(4).extrude(7)).add(cq.Workplane("XY").polarArray(7.5, 0, 360, 8).circle(1.15).extrude(7)), 10),
    "bending strip of four segments": (lambda tmp: flexi(), 4),
}

@pytest.mark.parametrize("name", PRINT_IN_PLACE)
def test_p14_print_in_place_part_passes(tmp_path, name):
    part, bodies = PRINT_IN_PLACE[name]
    code, out = gate(save(part(tmp_path), tmp_path / "part.stl", 0.1), "--bodies", bodies, "--min-wall", 0.4)
    assert code == 0 and "PASS thinnest spot" in out, f"exit {code}\n{out}"

GAPS = {  # what the check still misses
    "slanted 0.35 mm wire beside a solid bar, not named": (lambda tmp: turned(bridged(wires(1, 0.35)), tmp), []),      # the slices see only wires that run along X, Y or Z
}

# ---------- smooth necks and wires (patch 10) ----------
@pytest.mark.parametrize("name", WAISTS)
def test_p10_waist(tmp_path, name):
    part, args = WAISTS[name]
    path = save(part(), tmp_path / "part.stl")
    code, out = gate(path, *args); assert code == 1 and "FAIL thinnest spot" in out, f"exit {code}\n{out}"
    code, out = gate(path, *args, "--min-wall", 0); assert code == 0, out                  # nothing else is wrong with the part

TIPS = {
    "sharp cone beside a tower": (lambda: cone(10, 0, 40).union(plate((60, 60, 2), hole=False)).union(plate((8, 8, 60), hole=False).translate((14.5, 0, 0))), []),
    "needle": (lambda: cone(2, 0, 40), []),
    "0.3 mm hole": (lambda: plate((10, 10, 10), d=0.3), []),
    "three domes on a plate": (lambda: plate((100, 40, 3), hole=False).union(cq.Workplane("XY").pushPoints([(-30, 0), (0, 0), (30, 0)]).sphere(8).intersect(plate((100, 40, 20), hole=False))), []),
}

@pytest.mark.parametrize("name", TIPS)
def test_p10_no_false_alarm(tmp_path, name):
    part, args = TIPS[name]
    code, out = gate(save(part(), tmp_path / "part.stl"), *args)
    assert code == 0, f"exit {code}\n{out}"


# ---------- the cutter (patch 11) ----------
CUT = {
    "plate with a hole": plate, "ring": lambda: ring(20, 5), "blocks that overlap by a hair": lambda: two(0.05),
    "dome with a hole": dome_with_hole, "cup": cup,
}

@pytest.mark.parametrize("axis", [0, 1, 2], ids="xyz")
@pytest.mark.parametrize("name", CUT)
def test_p11_cutter_agrees_with_trimesh(tmp_path, name, axis):
    import check_stl
    m = trimesh.load(save(CUT[name](), tmp_path / "part.stl", 0.1)); flat = [i for i in range(3) if i != axis]
    cut, (low, high) = check_stl.slicer(m, np.eye(3)[[*flat, axis]]), m.bounds[:, axis]
    for height in low + (high - low) * np.array([0.013, 0.21, 0.503, 0.77, 0.991]):
        _, p, q, after, group, count = cut(height)
        assert np.allclose(q, p[after]), "an outline does not close"
        got = [(*p[group == g].min(axis=0), *p[group == g].max(axis=0)) for g in range(count)]
        want = [(*np.min(loop, axis=0)[flat], *np.max(loop, axis=0)[flat]) for loop in m.section(plane_origin=np.eye(3)[axis] * height, plane_normal=np.eye(3)[axis]).discrete]
        assert len(got) == len(want) and np.allclose(sorted(np.round(got, 3).tolist()), sorted(np.round(want, 3).tolist()), atol=2e-3), f"{height}: {got} {want}"
    assert cut(high + 1)[-1] == 0 and len(cut.spots(high + 1)[0]) == 0                      # past the end of the part


@pytest.mark.parametrize("name", CUT)
def test_p11_first_hit_agrees_with_trimesh(tmp_path, name):
    import check_stl
    m = trimesh.load(save(CUT[name](), tmp_path / "part.stl", 0.2)); rng, limit = np.random.default_rng(1), 12.0
    face = rng.integers(len(m.faces), size=400); start = m.triangles_center[face]
    look = -m.face_normals[face] + rng.normal(0, 0.2, (400, 3)); look /= np.linalg.norm(look, axis=1)[:, None]
    far, _ = check_stl.first_hit(m, start, look, np.column_stack([face, face]), limit)
    want = np.full(400, np.inf); place, ray, _ = m.ray.intersects_location(start, look, multiple_hits=True)
    away = np.linalg.norm(place - start[ray], axis=1); ok = (away > 1e-4) & (away < limit - 1e-3)
    np.minimum.at(want, ray[ok], away[ok])
    assert np.isfinite(want).any() and np.allclose(far, want, atol=1e-6), np.flatnonzero(~np.isclose(far, want, atol=1e-6))


def test_p13_nearest_agrees_with_all_pairs():
    import check_stl
    rng = np.random.default_rng(2); found = 0
    def ragged(corners, x):
        a = np.sort(rng.random(corners)) * 2 * np.pi
        return np.column_stack([np.cos(a) + x, np.sin(a)])[[*range(corners), 0]]
    for n in (3, 40, 180):
        for far in np.arange(1.7, 2.6, 0.05):
            p, q = ragged(n, 0), ragged(70, far)
            fine = lambda loop: np.vstack([np.linspace(a, b, 60) for a, b in zip(loop[:-1], loop[1:])])
            want = min(np.linalg.norm(p[:, None] - fine(q), axis=2).min(), np.linalg.norm(q[:, None] - fine(p), axis=2).min())
            got = check_stl.nearest(p, q, 0.4); found += got < 0.4
            assert abs(got - want) < 0.01 if want < 0.39 else got > 0.38, (n, far, got, want)
    assert found > 10

def test_p13_long_outlines_fit_in_memory():
    import check_stl
    a = np.linspace(0, 2 * np.pi, 12001); circle = np.column_stack([np.cos(a), np.sin(a)])
    tracemalloc.start()
    try:
        gap = check_stl.nearest(50 * circle, 49.7 * circle, 0.4)
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert abs(gap - 0.3) < 1e-3 and peak < 50e6, (gap, peak)                   # comparing all points with all edges ran out of memory here


# ---------- thin necks and webs (patch 09) ----------
@pytest.mark.parametrize("name", NECKS)
def test_p09_thin_spot(tmp_path, name):
    part, args = NECKS[name]
    path = save(part(), tmp_path / "part.stl")
    code, out = gate(path, *args); assert code == 1 and "FAIL thinnest spot" in out, f"exit {code}\n{out}"
    code, out = gate(path, *args, "--min-wall", 0); assert code == 0, out                  # nothing else is wrong with the part

THIN_BUT_FINE = {
    "blocks overlap 0.4 mm": (lambda: two(0.4), []),
    "round groove 0.6 mm from the flat side of a square hole": (lambda: groove(0.6), []),
    "0.5 mm between a hole and the side": (lambda: plate(at=(16.5, 0)), []),
    "wedge that ends in a sharp edge": (lambda: cq.Workplane("XZ").polyline([(0, 0), (40, 0), (40, 8)]).close().extrude(20), []),
    "ring with a round section": (lambda: ring(20, 5), []),
    "cup with a rounded rim": (lambda: cup().faces(">Z").edges().fillet(0.9), []),
    "raised text": (cached_builder(("THIN_BUT_FINE", "raised text"), lambda: plate(hole=False).faces(">Z").workplane().text("Abg&8", 10, 0.6, combine=True, fontPath=FONT)), ["--size", 40, 20, 8.6]),      # --size proves the text is there
    "0.3 mm living hinge": (cached_builder(("THIN_BUT_FINE", "0.3 mm living hinge"), lambda: plate((20, 20, 3), hole=False).translate((-10.5, 0, 0)).union(plate((20, 20, 3), hole=False).translate((10.5, 0, 0))).union(plate((2, 20, 0.3), hole=False))), ["--hinge", 0.3]),
    "loose pin 0.3 mm from its hole": (lambda: plate().union(cq.Workplane("XY").circle(2.7).extrude(8)), ["--bodies", 2]),
}

@pytest.mark.parametrize("name", THIN_BUT_FINE)
def test_p09_no_false_alarm(tmp_path, name):
    part, args = THIN_BUT_FINE[name]
    code, out = gate(save(part(), tmp_path / "part.stl"), *args)
    assert code == 0, f"exit {code}\n{out}"

@pytest.mark.xfail(strict=True, raises=AssertionError, reason="known gap: the checker passes this wrong part")
@pytest.mark.parametrize("name", GAPS)
def test_gap_checker(tmp_path, name):
    part, args = GAPS[name]
    code, out = gate(save(part(tmp_path), tmp_path / "part.stl"), *args)
    if code == "CRASH": pytest.fail(out)
    assert code == 1, out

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
    r = run_find_holes(save(part(), tmp_path / "part.stl"))
    assert r.returncode == 0 and say in r.stdout and r.stdout.count("wide, centre") == cuts, r.stdout + r.stderr[-300:]

@pytest.mark.parametrize("name, data, args, code, say", [
    ("random.stl", bytes(range(256)) * 9, [], 1, "does not open as a mesh"), ("empty.stl", bytes(84), [], 1, "no triangles"), ("missing.stl", None, [], 1, "no such file"),
    ("good.stl", plate, ["--axis", "q"], 2, "invalid choice"), ("good.stl", plate, ["--axis"], 2, "expected one argument"),
    ("open.stl", lambda: raw(M, M.faces[1:]), [], 0, "not a closed solid")], ids=["random bytes", "no triangles", "no file", "wrong axis", "no axis", "open mesh"])
def test_p13_find_holes_explains_a_bad_file_or_option(tmp_path, name, data, args, code, say):
    path = save(data() if callable(data) else data, tmp_path / name) if data is not None else tmp_path / name
    r = run_find_holes(path, *args)
    assert r.returncode == code and say in r.stdout + r.stderr and "Traceback" not in r.stderr, r.stdout + r.stderr[-300:]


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
    src = save(plate(), tmp_path / "part_v1.stl")
    if src != tmp_path / "part_v1.stl": shutil.copyfile(src, tmp_path / "part_v1.stl")
    shutil.copy(CODE / m[1], tmp_path)
    r = run(tmp_path / m[1], *m[2].split(), cwd=tmp_path); assert r.returncode == 0, r.stdout + r.stderr[-300:]
    assert "SKIP" not in r.stdout or "SKIP" in step4(), "step 4 says every line passes, but a line says SKIP"

def test_p06_step4_link_gives_the_script_not_a_web_page():
    assert "check_stl.py](" in step4(), "step 4 names no script"
    assert "/blob/" not in step4() or "raw" in step4().lower(), "saving a GitHub page view saves HTML, which Python cannot run"

def test_p06_install_line_covers_the_checker():
    line = next((l for l in (ROOT / "README.md").read_text().splitlines() if l.startswith("python -m pip install")), "")
    assert {"cadquery", "trimesh", "numpy", "scipy", "networkx", "lxml"} <= set(line.split()), line or "no setup block"
