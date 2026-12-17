#!/usr/bin/env python3
"""Export STLs, render PNGs and run collision checks for the microbot.

    python3 build.py            # everything
    python3 build.py stl        # only STL export (+ bounding boxes)
    python3 build.py png        # only renders
    python3 build.py check      # only collision checks
"""
import itertools
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
SCAD = HERE / "microbot.scad"
STL_DIR = HERE / "stl"
PNG_DIR = HERE / "renders"

PRINTED = ["base", "deck", "cam_mast", "front_wheel", "dock"]
EXPORTS = PRINTED + ["test_piece"]
COMPONENTS = ["motors", "wheels", "battery", "ups", "pi", "camera", "hbridge", "capacitor"]

# Pairs that overlap on purpose.
EXPECTED = {
    frozenset(["deck", "motors"]): "deck clamps the motors (motor_squeeze)",
}

# name: (part, camera "tx,ty,tz,rx,ry,rz,dist")
VIEWS = {
    "assembly_iso": ("assembly", "35,0,35,62,0,35,440"),
    "assembly_side": ("assembly", "35,0,40,90,0,0,440"),
    "assembly_top": ("assembly", "35,0,30,0,0,0,440"),
    "robot_front": ("robot", "25,0,40,80,0,90,380"),
    "robot_rear_iso": ("robot", "25,0,35,62,0,215,380"),
    "robot_under": ("robot", "25,0,30,125,0,35,380"),
    "exploded": ("exploded", "25,0,55,68,0,35,560"),
    "base": ("base", "27,0,12,50,0,35,320"),
    "deck": ("deck", "17,0,5,50,0,35,300"),
    "cam_mast": ("cam_mast", "-15,-62,17,55,0,205,230"),
    "cam_slot": ("printed", "-12,0,72,70,0,140,170"),
    "front_wheel": ("front_wheel", "0,0,4,55,0,35,140"),
    "printed_front": ("printed", "25,0,38,65,0,40,380"),
    "printed_rear": ("printed", "25,0,38,60,0,215,380"),
    "printed_side": ("printed", "25,0,40,90,0,0,380"),
    "dock": ("dock", "-5,0,40,65,0,215,380"),
    "dock_back": ("dock", "-5,0,40,65,0,35,380"),
    "test_piece": ("test_piece", "0,0,3,45,0,25,230"),
    "test_piece_guide": ("test_piece_guide", "0,0,3,38,0,0,250"),
}


def openscad(out: Path, defines: dict[str, str], extra: list[str] | None = None) -> subprocess.CompletedProcess:
    cmd = ["openscad", "-o", str(out)]
    for key, value in defines.items():
        cmd += ["-D", f'{key}="{value}"']
    cmd += (extra or []) + [str(SCAD)]
    return subprocess.run(cmd, capture_output=True, text=True)


def stl_stats(path: Path) -> tuple[float, list[float], list[float]]:
    """Volume (mm3) and bounding box of an ASCII STL."""
    verts = [tuple(map(float, m.groups())) for m in re.finditer(
        r"vertex\s+(\S+)\s+(\S+)\s+(\S+)", path.read_text())]
    volume = 0.0
    for a, b, c in zip(verts[0::3], verts[1::3], verts[2::3]):
        volume += (a[0] * (b[1] * c[2] - b[2] * c[1])
                   - a[1] * (b[0] * c[2] - b[2] * c[0])
                   + a[2] * (b[0] * c[1] - b[1] * c[0])) / 6
    if not verts:
        return 0.0, [0, 0, 0], [0, 0, 0]
    lo = [min(v[i] for v in verts) for i in range(3)]
    hi = [max(v[i] for v in verts) for i in range(3)]
    return abs(volume), lo, hi


def export_stl() -> bool:
    STL_DIR.mkdir(exist_ok=True)

    def one(part: str) -> tuple[str, subprocess.CompletedProcess]:
        return part, openscad(STL_DIR / f"{part}.stl", {"part": part})

    ok = True
    with ThreadPoolExecutor(8) as pool:
        for part, result in pool.map(one, EXPORTS):
            problems = [line for line in result.stderr.splitlines() if "WARNING" in line or "ERROR" in line]
            if result.returncode or problems:
                ok = False
                print(f"  {part}: FAILED\n" + "\n".join(problems or [result.stderr]))
                continue
            volume, lo, hi = stl_stats(STL_DIR / f"{part}.stl")
            size = " x ".join(f"{h - l:.1f}" for l, h in zip(lo, hi))
            print(f"  {part:12s} {size:>22s} mm   {volume / 1000:5.1f} cm3   z0={lo[2]:.2f}")
    return ok


def render_png() -> bool:
    PNG_DIR.mkdir(exist_ok=True)

    def one(name: str) -> tuple[str, subprocess.CompletedProcess]:
        part, camera = VIEWS[name]
        return name, openscad(PNG_DIR / f"{name}.png", {"part": part},
                              ["--imgsize=1400,1000", f"--camera={camera}", "--colorscheme=Tomorrow"])

    ok = True
    with ThreadPoolExecutor(8) as pool:
        for name, result in pool.map(one, VIEWS):
            if result.returncode:
                ok = False
                print(f"  {name}: FAILED\n{result.stderr}")
    print(f"  {len(VIEWS)} renders in {PNG_DIR}")
    return ok


def check() -> bool:
    solids = PRINTED + COMPONENTS
    pairs = [p for p in itertools.combinations(solids, 2) if not set(p) <= set(COMPONENTS)]
    tmp = Path(tempfile.mkdtemp())

    def one(pair: tuple[str, str]) -> tuple[tuple[str, str], float]:
        out = tmp / f"{pair[0]}__{pair[1]}.stl"
        result = openscad(out, {"check_a": pair[0], "check_b": pair[1]}, ["-D", "$fn=32"])
        if result.returncode and "empty" not in result.stderr:
            raise RuntimeError(f"{pair}: {result.stderr}")
        return pair, stl_stats(out)[0] if out.exists() else 0.0

    ok = True
    with ThreadPoolExecutor(8) as pool:
        for pair, volume in pool.map(one, pairs):
            if volume < 0.01:
                continue
            reason = EXPECTED.get(frozenset(pair))
            if reason:
                print(f"  expected  {pair[0]} / {pair[1]}: {volume:.2f} mm3 ({reason})")
            else:
                ok = False
                print(f"  COLLISION {pair[0]} / {pair[1]}: {volume:.2f} mm3")
    print(f"  {len(pairs)} pairs checked, {'no unexpected collisions' if ok else 'COLLISIONS FOUND'}")
    return ok


def main() -> int:
    what = sys.argv[1:] or ["stl", "png", "check"]
    steps = {"stl": export_stl, "png": render_png, "check": check}
    ok = True
    for name in what:
        print(f"[{name}]")
        ok = steps[name]() and ok
    echo_file = Path(tempfile.mkdtemp()) / "dims.echo"
    openscad(echo_file, {"part": "robot"})
    print("[dimensions]")
    for line in echo_file.read_text().splitlines():
        if "DIM" in line:
            print("  " + line.split("DIM ")[1].rstrip('"'))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
