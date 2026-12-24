"""Build both patched discs: rom/*.bin -> work/discN/tree (pristine files) -> build/metamorv_dN_en.bin + .cue.

    python -X utf8 tools/build.py

No edits are applied yet, so the output equals the dumps.
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import check_rom  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DISCS = (1, 2)


def tool(name):
    hits = sorted((ROOT / "tools/mkpsxiso").rglob(name + ".exe")) or sorted((ROOT / "tools/mkpsxiso").rglob(name))
    if not hits:
        sys.exit(f"{name} missing: python -X utf8 \"$(python tools/skill.py)/scripts/fetch_emu.py\" mkpsxiso")
    return str(hits[0])


def run(cmd):
    r = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, errors="replace")
    if r.returncode:
        raise RuntimeError(f"{cmd[0]} exit {r.returncode}\n{r.stdout[-2000:]}{r.stderr[-2000:]}")


def rom(disc):
    return f"rom/Himitsu Sentai Metamor V Deluxe (Japan) (Disc {disc}).cue"


def out(disc):
    return ROOT / f"build/metamorv_d{disc}_en.bin"


def unpack(disc):
    layout = ROOT / f"work/disc{disc}/layout.xml"
    if not layout.exists():  # written last by dumpsxiso, so it marks a complete tree
        layout.parent.mkdir(parents=True, exist_ok=True)
        # relative -x: it is written verbatim into layout.xml
        run([tool("dumpsxiso"), "-x", f"work/disc{disc}/tree", "-s", f"work/disc{disc}/layout.xml", rom(disc)])
    return layout


def pack(layout, image):
    image.parent.mkdir(exist_ok=True)
    run([tool("mkpsxiso"), "-y", "-o", str(image), "-c", str(image.with_suffix(".cue")), str(layout)])
    return image


def build(disc):
    return pack(unpack(disc), out(disc))


if __name__ == "__main__":
    check_rom.check()
    with ThreadPoolExecutor() as pool:
        for path in pool.map(build, DISCS):
            print(path.relative_to(ROOT))
