"""Reach every scene of both discs from a cold boot: the phase 2 check. Needs build/ (tools/build.py).

    python -X utf8 tools/debug/regen.py [--resume]     run scene_states.py on both scene lists and the edited saves;
                                                       states and proof shots land in work/states/d1 and d2
    python -X utf8 tools/debug/regen.py --marker       the same on the marker build, into work/states_marker
    python -X utf8 tools/debug/regen.py --write       rewrite scenes_d1.tsv and scenes_d2.tsv from the discs

--resume skips scenes whose state is newer than the build. Exit 1 if any scene or save misses.
"""
import shutil
import struct
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path += [str(ROOT / "tools"), str(HERE)]
import discdata  # noqa: E402
import save  # noqa: E402
import scenes  # noqa: E402
from skill import SKILL  # noqa: E402

SCRIPTS = Path(SKILL) / "scripts"
WARP = "tools/debug/warp.lua"
KIND = "marker" if "--marker" in sys.argv else "en"
STATES, SAVES = ROOT / ("work/states" if KIND == "en" else "work/states_marker"), ROOT / "work/saves"
JOBS = 5  # per disc; emu.py itself caps how many run at once on the machine
FRAMES = 15000  # warp.lua stops as soon as the scene shows
SCENE_ID, EPISODE, TITLE, PAUSE = 0x801F700C, 0x801F7024, 0x80073D75, 0x80073EB1
FIGHT, QUEUE = 0x80073F5E, 0x80079F90
CHOICE, PARTNER, KEYWORD, BRIEFING = 0x2F, 0x08, 0x1D, 0x31
EPISODES = {1: (1, 2, 3, 7), 2: (4, 5, 6)}


def disc_scenes(disc):
    return {i: b for i, (d, b) in scenes.scenes().items() if d == disc}


def films(ep):
    """{number: first sector} of that episode's battle movies; unused rows have a huge length, 31 is a white flash"""
    b = (discdata.tree(1) / "B.D").read_bytes()
    rows = (struct.unpack_from("<HH", b, (ep - 1) * 0x20000 + 0x8C80 + i * 8) for i in range(30))
    return {i + 1: at for i, (at, size) in enumerate(rows) if at and size < 0xFF00}


def rows(disc):
    """(name, address, value) of everything the tour must reach on that disc"""
    out = []
    if disc == 1:
        out += [("title", TITLE, 8), ("menu", TITLE, 10), ("load_ask", TITLE, 15), ("profiles", TITLE, 0x5D)]
        out += [(f"item_{i}", TITLE, 13) for i in (1, 2, 3, 7)]
        out += [(f"music_{i}", TITLE, 100) for i in range(8)]
        out += [(f"profile_{i}", TITLE, 0x5F) for i in range(21)]
        out += [("pause", PAUSE, 4)] + [(f"pause_{i}", EPISODE, 2) for i in range(6)]
        out += [("save_ask", PAUSE, 10), ("save_done", PAUSE, 8), ("save_over", PAUSE, 10)]
        out += [("swap", EPISODE, 4), ("debug", 0x80073D12, 0)]
        out += [(f"movie_{i}", 0x801F710C, i) for i in range(3)]
    for i, b in disc_scenes(disc).items():
        flag = SCENE_ID, i & 0xFF
        out.append((f"s{i}", *flag))
        seen = dict.fromkeys((CHOICE, PARTNER, KEYWORD, BRIEFING), 0)
        for _, op, args in scenes.decode(b):
            if op in seen:
                seen[op] += 1
                if op != CHOICE or args[0]:  # 2F 00 closes the choice again
                    out.append((f"s{i}_op{op:02x}_{seen[op]}", *flag))
    shown = set()
    for ep in EPISODES[disc]:
        out.append((f"battle_{ep}", FIGHT, 1))
        out += [(f"battle_{ep}_{m}", FIGHT, 3) for m in range(4 if ep == 1 else 5)]
        for k, at in films(ep).items():
            if at not in shown:
                shown.add(at)
                out.append((f"film_{ep}_{k}", QUEUE, k))
    clip = min(c for c, (f, *_) in discdata.voice_clips().items() if discdata.voice_disc(f) == disc)
    return out + [(f"clip_{clip}", EPISODE, 2 if disc == 1 else 5)]


def table(disc):
    return "".join(f"{n}\t0x{a:08X}=0x{v:02X}\n" for n, a, v in rows(disc))


def path(disc):
    return HERE / f"scenes_d{disc}.tsv"


def skill(script, *args):
    return [sys.executable, "-X", "utf8", str(SCRIPTS / script), *map(str, args)]


def cards():
    """edited memory cards, from one the game writes now: full = 18 slots, everything at its maximum"""
    out = STATES / "_card"
    subprocess.run(skill("emu.py", f"build/metamorv_d1_{KIND}.cue", "--out", out, "--script", WARP, "--var", "SCENE='save_done'",
                         "--var", f"SCENE_FLAG={PAUSE}", "--var", "SCENE_VAL=8", "--frames", FRAMES),
                   cwd=ROOT, check=True, capture_output=True)
    SAVES.mkdir(parents=True, exist_ok=True)
    base = SAVES / "base.mcd"
    shutil.copy(out / "memcard1.mcd", base)
    eyecatches = {d: [i for i, b in disc_scenes(d).items() if any(op == save.EYECATCH for _, op, _ in scenes.decode(b))
                      and i % 100] for d in (1, 2)}
    for d in (1, 2):
        order = eyecatches[d][::3] + eyecatches[3 - d][::3]
        full = [x for n, i in enumerate(order[:save.SLOTS]) for x in ("--slot", str(n + 1), str(i))]
        save.main([str(base), str(SAVES / f"d{d}_full.mcd"), *full, "--trust", "700", "--count", "99", "--unlock", "--keywords"])
        save.main([str(base), str(SAVES / f"d{d}_low.mcd"), "--slot", "1", str(eyecatches[d][-1]), "--trust", "0"])


LOAD = "2600 -;6 start;2000 -;6 start;600 -;6 down;45 -;6 circle;400 -;6 circle;120 -;6 circle;2500 -"


def main(resume):
    cards()
    procs = []
    for d in (1, 2):
        (STATES / f"d{d}").mkdir(parents=True, exist_ok=True)
        for old in (STATES / f"d{d}").glob("*.sstate"):  # --resume must not trust states an older warp.lua made
            if old.stat().st_mtime < (ROOT / WARP).stat().st_mtime:
                old.unlink()
        log = open(STATES / f"d{d}.log", "w", encoding="utf-8")
        cmd = skill("scene_states.py", "regen", path(d).relative_to(ROOT), "--rom", f"build/metamorv_d{d}_{KIND}.cue",
                    "--warp", WARP, "--var", f"LISTS='work/asm_{KIND}/clips/'", "--out", STATES / f"d{d}", "--jobs", JOBS, "--frames", FRAMES,
                    "--sav-cases", f"work/saves/d{d}_*.mcd", "--sav-route", LOAD, "--sav-flag", f"{PAUSE:X}=1",
                    *["--resume"] * resume)
        procs.append((d, log, subprocess.Popen(cmd, cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)))
    bad = 0
    for d, log, p in procs:
        bad |= p.wait()
        log.close()
        lines = (STATES / f"d{d}.log").read_text(encoding="utf-8").splitlines()
        print(f"disc {d}:", *[x for x in lines if not x.startswith("[")], sep="\n  ")
    return bad


if __name__ == "__main__":
    if "--write" in sys.argv:
        for disc in (1, 2):
            path(disc).write_text(table(disc), encoding="utf-8", newline="\n")
            print(path(disc).relative_to(ROOT), len(rows(disc)), "scenes")
    else:
        sys.exit(1 if main("--resume" in sys.argv) else 0)
