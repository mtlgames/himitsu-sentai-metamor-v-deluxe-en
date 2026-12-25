"""Build both patched discs: rom/*.bin -> work/discN/tree (pristine files) -> work/discN/en (changed files)
-> build/metamorv_dN_en.bin + .cue.

    python -X utf8 tools/build.py             the translation
    python -X utf8 tools/build.py --marker    build/metamorv_dN_marker: every text replaced by its own id
"""
import struct
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import check_rom  # noqa: E402
import discdata  # noqa: E402
import fey  # noqa: E402
import gfx  # noqa: E402
import letter  # noqa: E402
import movie  # noqa: E402
import numpy as np  # noqa: E402
import scenes  # noqa: E402
import subfont  # noqa: E402
import subs  # noqa: E402
import transcript  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
DISCS = (1, 2)
EXE_NAME = {1: "SLPS_016.26", 2: "SLPS_016.27"}
PAYLOAD, PAYLOAD_END = 0x800B2300, 0x800BE000  # asm/subs.asm


def tool(name, home="mkpsxiso"):
    hits = sorted((ROOT / "tools" / home).rglob(name + ".exe")) or sorted((ROOT / "tools" / home).rglob(name))
    if not hits:
        sys.exit(f"{name} missing: python -X utf8 \"$(python tools/skill.py)/scripts/fetch_emu.py\" {home}")
    return str(hits[0])


def run(cmd, cwd=ROOT):
    r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, errors="replace")
    if r.returncode:
        raise RuntimeError(f"{cmd[0]} exit {r.returncode}\n{r.stdout[-2000:]}{r.stderr[-2000:]}")


def rom(disc):
    return f"rom/Himitsu Sentai Metamor V Deluxe (Japan) (Disc {disc}).cue"


def out(disc, kind="en"):
    return ROOT / f"build/metamorv_d{disc}_{kind}.bin"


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


def assemble(exe, resident, work):
    """asm/subs.asm onto the EXE, which grows over its zeroed variables up to the end of the payload"""
    work.mkdir(parents=True, exist_ok=True)
    advances, glyphs = subfont.table()
    for name, data in (("advances", advances), ("glyphs", glyphs), ("resident", resident)):
        (work / f"{name}.bin").write_bytes(data)
    (work / "in.exe").write_bytes(exe + bytes(PAYLOAD_END - discdata.EXE_BASE - len(exe)))
    args = [x for k, v in {"EXE_IN": "in.exe", "EXE_OUT": "out.exe", "ADVANCES_BIN": "advances.bin",
                           "GLYPHS_BIN": "glyphs.bin", "RESIDENT_BIN": "resident.bin"}.items() for x in ("-strequ", k, v)]
    run([tool("armips", "armips"), str(ROOT / "asm/subs.asm"), "-root", str(work), "-erroronwarning", *args])
    new = (work / "out.exe").read_bytes().rstrip(b"\0")
    if new[PAYLOAD - discdata.EXE_BASE:][:4] != b"SUBS":
        raise ValueError("no payload in the assembled EXE")
    new += bytes(-len(new) % 2048)
    return new[:0x1C] + struct.pack("<I", len(new) - 2048) + new[0x20:]


def save_title(exe, text):
    """the EXE with `text` as the memory-card title: full-width letters, the only ones every console's card screen shows"""
    at, old = 0x26D4, "ひみつ戦隊　メタモルファイブ　セーブデータ".encode("cp932")
    if exe[at:at + len(old)] != old:
        raise ValueError("the save title is not where it was")
    new = "".join("　" if c == " " else chr(ord(c) + 0xFEE0) if "!" <= c <= "~" else c for c in text).encode("cp932")
    if len(new) > len(old):
        raise ValueError(f"save title {text!r}: {len(new) // 2} letters, room for {len(old) // 2}")
    return exe[:at] + new.ljust(len(old), b"\0") + exe[at + len(old):]


def battle_loading(exe, text="Loading"):
    """Replace the EXE's compressed battle loading banner (0x4BB98, 512B 15-bit pal + 64x48 8bpp) keeping the bar intact."""
    at = 0x4BB98
    raw, comp_len = fey.decompress(exe[at:])
    pal = np.frombuffer(raw[:512], "<u2")
    pal_rgb = np.stack([(pal & 31) * 8, ((pal >> 5) & 31) * 8, ((pal >> 10) & 31) * 8], -1).astype(float)
    px = np.frombuffer(raw[512:], np.uint8).reshape(48, 64).copy()
    back_idx = int(px[0, 0])
    img = pal_rgb[px[:24]].copy()
    img[:] = pal_rgb[back_idx]
    letter.put(img, text, 1, 63, 17, letter.TIGHT, 14, (248, 248, 248), shade=None)
    # Map modified top rows back to nearest palette index while leaving bar rows 24..47 untouched.
    d = ((img[:, :, None, :] - pal_rgb[None, None, :, :]) ** 2).sum(-1)
    px[:24] = d.argmin(-1).astype(np.uint8)
    new_raw = raw[:512] + px.tobytes()
    packed = fey.compress_tight(new_raw)
    if len(packed) > comp_len:
        raise ValueError(f"battle_loading: {len(packed)} > {comp_len}")
    if fey.decompress(packed)[0] != new_raw:
        raise ValueError("battle_loading roundtrip failed")
    return exe[:at] + packed.ljust(comp_len, b"\0") + exe[at + comp_len:]


def log_exe_writes(orig, new, path):
    """Write every in-place EXE change in romdiff.py --writes format (OFFSET ORIG_HEX NEW_HEX writer)."""
    base = discdata.EXE_BASE
    regions = [
        (0x1C, 0x20, "exe_header_size"),
        (0x26D4, 0x26D4 + 42, "save_title"),
        (0x4BB98, 0x4BB98 + 1711, "battle_loading"),
        *((addr - base, addr - base + n * 12, f"str_dir_d{disc}") for disc, (addr, n) in discdata.STR_DIR.items()),
        *((at - base, at - base + size, name) for at, size, name in (
            (0x80016190, 4, "hook_title"), (0x8002335C, 8, "hook_load"), (0x80030DFC, 4, "hook_story"),
            (0x800363B4, 4, "hook_film"), (0x80038428, 8, "hook_voice_start"), (0x80038940, 8, "hook_film_start"),
            (0x8001B088, 4, "load_ep_w"), (0x8001B10C, 4, "load_ep_dx"), (0x8001B118, 8, "load_ep_dw"),
            (0x8001B138, 8, "load_ep_col"), (0x8001B154, 4, "load_ep_end_col"), (0x8001B160, 4, "load_ep_end_x"),
            (0x8001B180, 4, "load_ep_end_v"), (0x8002C308, 4, "save_ep_w"), (0x8002C334, 4, "save_ep_dw"),
            (0x8002C34C, 4, "save_ep_dx"), (0x8002C368, 4, "save_ep_shift"), (0x8002C370, 4, "save_ep_col"),
            (0x8002C378, 16, "save_ep_end"),
        )),
    ]
    lines = ["# EXE in-place writes (romdiff.py --writes format)"]
    for lo, hi, name in sorted(regions):
        if orig[lo:hi] != new[lo:hi]:
            lines.append(f"{lo:06X} {orig[lo:hi].hex()} {new[lo:hi].hex()} {name}")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def edit(kind):
    """{disc: {file name: new bytes}}"""
    rows = subs.script()
    sub = subs.Subs(subs.marker(rows) if kind == "marker" else rows)
    orig_exe = discdata.exe()
    exe, new = orig_exe, {}
    old = {disc: discdata.str_files(disc) for disc in DISCS}
    pictures, shared = {}, {}
    if kind == "marker":
        pictures, bg, bd = gfx.marker(old[2] | old[1], *((discdata.tree(1) / n).read_bytes() for n in ("BG.D", "B.D")))
        shared = {"BG.D": bg, "B.D": bd}
    else:
        letter.main()
        pictures, bg, bd = gfx.english(old[2] | old[1], *((discdata.tree(1) / n).read_bytes() for n in ("BG.D", "B.D")))
        shared = {"BG.D": bg, "B.D": bd, "MET.1": movie.build().read_bytes()}
    for disc in DISCS:
        files = {i: pictures.get(i, b) for i, b in old[disc].items()}
        files = {i: sub.scene(i, b) if scenes.is_scene(i) else b for i, b in files.items()}
        data, exe = discdata.pack_str(disc, files, exe)
        new[disc] = {"STR.D": data, **shared}
    title = "[80011ed4] Quick Fox" if kind == "marker" else transcript.read(ROOT / "script/exe.tsv")[0]["en"]
    if title:
        exe = save_title(exe, title)
    if kind != "marker":
        exe = battle_loading(exe, "Loading")
    work = ROOT / f"work/asm_{kind}"
    exe = assemble(exe, sub.resident, work)
    log_exe_writes(orig_exe, exe, work / "exe_writes.txt")
    (work / "clips").mkdir(exist_ok=True)
    for name, data in sub.pages.items():  # for warp.lua's clip viewer
        if name.isdigit():
            (work / f"clips/{name}.bin").write_bytes(subs.listing({int(name): data}))
    for disc in DISCS:
        new[disc][EXE_NAME[disc]] = exe
    return new


def write(disc, files, kind):
    """the changed files beside the pristine tree, and a layout that takes them from there"""
    home = ROOT / f"work/disc{disc}"
    layout = (home / "layout.xml").read_text(encoding="utf-8")
    (home / kind).mkdir(exist_ok=True)
    for name, data in files.items():
        (home / kind / name).write_bytes(data)
        if layout.count(f'<file name="{name}"') != 1:
            raise ValueError(f"disc {disc}: {name} not in layout.xml")
        layout = layout.replace(f'<file name="{name}"', f'<file name="{name}" source="{kind}/{name}"')
    path = home / f"layout_{kind}.xml"
    path.write_text(layout, encoding="utf-8")
    return path


def build(kind="en"):
    with ThreadPoolExecutor() as pool:
        list(pool.map(unpack, DISCS))
        new = edit(kind)
        return list(pool.map(lambda d: pack(write(d, new[d], kind), out(d, kind)), DISCS))


if __name__ == "__main__":
    check_rom.check()
    for path in build("marker" if "--marker" in sys.argv else "en"):
        print(path.relative_to(ROOT))
