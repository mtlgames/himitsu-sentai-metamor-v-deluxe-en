"""Phase 8 QA tour runner: captures targeted EN graphics/subtitle/stress shots and matching JP reference shots.

    python -X utf8 tools/tour.py en       run targeted EN captures -> work/qa/p8_en/
    python -X utf8 tools/tour.py jp       run JP reference captures -> work/qa/tour_jp/
    python -X utf8 tools/tour.py stress   run stress-save Load/Save/Title captures -> work/qa/p8_stress/
    python -X utf8 tools/tour.py all      run all three groups
"""
import hashlib
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

SCRIPTS = Path(SKILL) / "scripts"
sys.path.append(str(SCRIPTS))
import pool  # noqa: E402

EMU = SCRIPTS / "emu.py"
WARP = "tools/debug/warp.lua"
SUBWATCH = "tools/debug/subwatch.lua"
EN_ROM = {1: "build/metamorv_d1_en.cue", 2: "build/metamorv_d2_en.cue"}
JP_ROM = {
    1: "rom/Himitsu Sentai Metamor V Deluxe (Japan) (Disc 1).cue",
    2: "rom/Himitsu Sentai Metamor V Deluxe (Japan) (Disc 2).cue",
}
SCENE_ID, EPISODE, TITLE, PAUSE, FIGHT, QUEUE = 0x801F700C, 0x801F7024, 0x80073D75, 0x80073EB1, 0x80073F5E, 0x80079F90


def job_key(*parts):
    h = hashlib.sha1()
    for p in parts:
        h.update(str(p).encode("utf-8"))
        h.update(b"\0")
    return h.hexdigest()[:16]


def rom_tag(path):
    st = (ROOT / path).stat()
    return f"{st.st_size}:{int(st.st_mtime)}"


def warp_cmd(rom, out, scene, frames, flag=None, val=None, extra_vars=(), shot_every=None,
             subwatch=False, pics=False, sav=None, route=None, timeout=240):
    cmd = [sys.executable, "-X", "utf8", str(EMU), rom, "--out", str(out)]
    if sav:
        cmd += ["--sav", sav]
    if route:
        cmd += ["--route-str", route]
    else:
        cmd += ["--script", WARP, "--var", f"SCENE='{scene}'"]
        if flag is not None:
            cmd += ["--var", f"SCENE_FLAG={flag}", "--var", f"SCENE_VAL={val}"]
        for v in extra_vars:
            cmd += ["--var", v]
    if subwatch:
        cmd += ["--script", SUBWATCH]
        if pics:
            cmd += ["--var", "PICS=1"]
    cmd += ["--frames", str(frames)]
    if shot_every:
        cmd += ["--shot-every", str(shot_every)]
    return cmd


def en_jobs():
    base = ROOT / "work/qa/p8_en"
    specs = [
        # (name, disc, scene, frames, flag, val, extra_vars, shot_every, subwatch, pics)
        ("ep1_card", 1, "s101_c1002", 8000, SCENE_ID, 101, ("RUN=0",), None, False, False),
        ("ep2_card", 1, "s201_c2002", 8000, SCENE_ID, 201, (), None, False, False),
        ("ep3_card", 1, "s301_c3001", 8000, SCENE_ID, 301 & 0xFF, (), None, False, False),
        ("ep4_card", 2, "s401_c4002", 8000, SCENE_ID, 0x91, (), None, False, False),
        ("ep5_card", 2, "s501_c5002", 8000, SCENE_ID, 0xF5, (), None, False, False),
        ("ep6_card", 2, "s601_c6004", 8000, SCENE_ID, 0x59, (), None, False, False),
        ("ep7_card", 1, "s701_c7002", 8000, SCENE_ID, 0xBD, (), None, False, False),
        ("end_card_106", 1, "s200", 8000, SCENE_ID, 0xC8, (), None, False, False),
        ("end_card_109", 2, "s500", 8000, SCENE_ID, 0xF4, (), None, False, False),
        ("land_title", 1, "s801", 4500, None, None, ("RUN=1",), 400, True, True),
        ("land_math", 1, "s801_c8508", 4000, None, None, ("RUN=1",), 400, True, False),
        ("prop_school_gate", 1, "s101", 8000, SCENE_ID, 101, (), None, False, False),
        ("prop_street", 1, "s304", 8000, SCENE_ID, 0x30, (), None, False, False),
        ("prop_timetable", 1, "s308", 8000, SCENE_ID, 0x34, (), None, False, False),
        ("prop_news_703", 1, "s703_c7015", 8000, SCENE_ID, 0xBF, (), None, False, False),
        ("prop_news_707", 1, "s707_c7040", 8000, SCENE_ID, 0xC3, (), None, False, False),
        ("prop_poster_105", 1, "s105_c1025", 4500, None, None, ("RUN=1",), 400, True, True),
        ("cast_s101", 1, "s101", 5500, None, None, ("RUN=1",), 250, True, False),
        ("preview_116", 1, "s116", 4000, None, None, ("RUN=1",), 350, False, False),
        ("preview_213", 1, "s213", 4000, None, None, ("RUN=1",), 350, False, False),
        ("preview_315", 1, "s315", 4000, None, None, ("RUN=1",), 350, False, False),
        ("preview_416", 2, "s416", 4000, None, None, ("RUN=1",), 350, False, False),
        ("preview_515", 2, "s515", 4000, None, None, ("RUN=1",), 350, False, False),
        ("preview_722", 1, "s722", 4000, None, None, ("RUN=1",), 350, False, False),
        ("credits_d2", 2, "s802", 9500, None, None, ("RUN=1",), 300, True, False),
        ("opening_movie", 1, "movie_0", 15000, None, None, ("RUN=1",), 500, False, False),
        ("sub_story_202", 1, "s202", 4500, None, None, ("RUN=1",), 400, True, True),
        ("sub_story_115", 1, "s115_op2f_1", 4000, None, None, ("RUN=1",), 400, True, True),
        ("sub_film_1_5", 1, "film_1_5", 3500, None, None, ("RUN=1",), 300, True, True),
        ("sub_film_2_6", 1, "film_2_6", 3500, None, None, ("RUN=1",), 300, True, True),
        ("sub_film_7_30", 1, "film_7_30", 3500, None, None, ("RUN=1",), 300, True, True),
        ("sub_clip_1001", 1, "clip_1001", 4000, None, None, ("RUN=1", "COUNT=6", "LISTS='work/asm_en/clips/'"), None, True, True),
        ("sub_clip_4001", 2, "clip_4001", 3000, None, None, ("RUN=1", "COUNT=4", "LISTS='work/asm_en/clips/'"), None, True, True),
        ("sub_menu_title", 1, "title", 4000, None, None, ("RUN=1",), 400, True, True),
    ]
    jobs = []
    for name, d, scene, frames, flag, val, ev, se, sw, pics in specs:
        out = base / name
        rom = EN_ROM[d]
        ev = [x for x in ev if x != "RUN=0"]
        cmd = warp_cmd(rom, out, scene, frames, flag, val, ev, se, sw, pics)
        jobs.append(dict(name=name, cmd=cmd, marker=out / ".done", key=job_key(name, rom_tag(rom), scene, frames, se, sw),
                         timeout=300, cwd=ROOT))
    # Cold boot without warp to catch STR9999 memory card check / loading text
    out = base / "boot_check"
    cmd = warp_cmd(EN_ROM[1], out, None, 450, route="450 -", shot_every=30)
    jobs.append(dict(name="boot_check", cmd=cmd, marker=out / ".done",
                     key=job_key("boot_check", rom_tag(EN_ROM[1])), timeout=180, cwd=ROOT))
    return jobs


def stress_jobs():
    base = ROOT / "work/qa/p8_stress"
    # Route: boot -> press Start on title -> Wait -> press Start on logos -> Menu (New Game) -> Down once to Load -> Circle -> Wait for Page 1 -> Right for Page 2
    load_p1 = "2600 -;6 start;2000 -;6 start;600 -;6 down;45 -;6 circle;500 -"
    load_p2 = load_p1 + ";6 right;180 -"
    title_full = "2600 -;6 start;2000 -;6 start;600 -"
    specs = [
        ("d1_full_title", 1, "work/saves/d1_full.mcd", title_full, 5500),
        ("d1_full_load_p1", 1, "work/saves/d1_full.mcd", load_p1, 6000),
        ("d1_full_load_p2", 1, "work/saves/d1_full.mcd", load_p2, 6500),
        ("d2_full_load_p1", 2, "work/saves/d2_full.mcd", load_p1, 6000),
        ("d2_full_load_p2", 2, "work/saves/d2_full.mcd", load_p2, 6500),
        ("d1_low_load_p1", 1, "work/saves/d1_low.mcd", load_p1, 6000),
        ("d2_low_load_p1", 2, "work/saves/d2_low.mcd", load_p1, 6000),
    ]
    jobs = []
    for name, d, sav, route, frames in specs:
        out = base / name
        rom = EN_ROM[d]
        cmd = warp_cmd(rom, out, None, frames, sav=sav, route=route)
        jobs.append(dict(name=name, cmd=cmd, marker=out / ".done",
                         key=job_key(name, rom_tag(rom), rom_tag(sav), route), timeout=240, cwd=ROOT))
    # Pause -> Save overwrite screen with d1_full.mcd
    out = base / "d1_full_save_ask"
    cmd = warp_cmd(EN_ROM[1], out, "save_ask", 8000, PAUSE, 10, sav="work/saves/d1_full.mcd")
    jobs.append(dict(name="d1_full_save_ask", cmd=cmd, marker=out / ".done",
                     key=job_key("d1_full_save_ask", rom_tag(EN_ROM[1]), rom_tag("work/saves/d1_full.mcd")),
                     timeout=240, cwd=ROOT))
    return jobs


def jp_jobs():
    base = ROOT / "work/qa/tour_jp/_raw"
    specs = [
        ("title", 1, "title", TITLE, 8),
        ("menu", 1, "menu", TITLE, 10),
        ("load_ask", 1, "load_ask", TITLE, 15),
        ("profiles", 1, "profiles", TITLE, 0x5D),
        ("profile_0", 1, "profile_0", TITLE, 0x5F),
        ("profile_20", 1, "profile_20", TITLE, 0x5F),
        ("music_0", 1, "music_0", TITLE, 100),
        ("music_7", 1, "music_7", TITLE, 100),
        ("item_1", 1, "item_1", TITLE, 13),
        ("item_2", 1, "item_2", TITLE, 13),
        ("item_3", 1, "item_3", TITLE, 13),
        ("item_7", 1, "item_7", TITLE, 13),
        ("pause", 1, "pause", PAUSE, 4),
        ("save_ask", 1, "save_ask", PAUSE, 10),
        ("save_done", 1, "save_done", PAUSE, 8),
        ("save_over", 1, "save_over", PAUSE, 10),
        ("swap", 1, "swap", EPISODE, 4),
        ("ep1_card", 1, "s101_c1002", SCENE_ID, 101),
        ("ep2_card", 1, "s201_c2002", SCENE_ID, 201),
        ("ep3_card", 1, "s301_c3001", SCENE_ID, 301 & 0xFF),
        ("ep4_card", 2, "s401_c4002", SCENE_ID, 0x91),
        ("ep5_card", 2, "s501_c5002", SCENE_ID, 0xF5),
        ("ep6_card", 2, "s601_c6004", SCENE_ID, 0x59),
        ("ep7_card", 1, "s701_c7002", SCENE_ID, 0xBD),
        ("end_card_106", 1, "s200", SCENE_ID, 0xC8),
        ("end_card_109", 2, "s500", SCENE_ID, 0xF4),
        ("land_title", 1, "s801", SCENE_ID, 801 & 0xFF),
        ("prop_school_gate", 1, "s101", SCENE_ID, 101),
        ("prop_street", 1, "s304", SCENE_ID, 0x30),
        ("prop_timetable", 1, "s308", SCENE_ID, 0x34),
        ("prop_news_703", 1, "s703_c7015", SCENE_ID, 0xBF),
        ("prop_news_707", 1, "s707_c7040", SCENE_ID, 0xC3),
        ("battle_1", 1, "battle_1", FIGHT, 1),
        ("battle_1_0", 1, "battle_1_0", FIGHT, 3),
        ("battle_2", 1, "battle_2", FIGHT, 1),
        ("battle_2_0", 1, "battle_2_0", FIGHT, 3),
        ("battle_7_3", 1, "battle_7_3", FIGHT, 3),
        ("s103_op2f_1", 1, "s103_op2f_1", SCENE_ID, 0x67),
        ("s105_op2f_1", 1, "s105_op2f_1", SCENE_ID, 0x69),
        ("s105_op1d_1", 1, "s105_op1d_1", SCENE_ID, 0x69),
        ("s114_op31_1", 1, "s114_op31_1", SCENE_ID, 0x72),
        ("s202_op08_1", 1, "s202_op08_1", SCENE_ID, 0xCA),
        ("s304_op2f_1", 1, "s304_op2f_1", SCENE_ID, 0x30),
        ("s718_op31_1", 1, "s718_op31_1", SCENE_ID, 0xCE),
    ]
    jobs = []
    for name, d, scene, flag, val in specs:
        out = base / name
        rom = JP_ROM[d]
        cmd = warp_cmd(rom, out, scene, 8000, flag, val)
        jobs.append(dict(name=name, cmd=cmd, marker=out / ".done", key=job_key(name, rom_tag(rom), scene),
                         timeout=240, cwd=ROOT))
    return jobs


def flatten_jp():
    raw = ROOT / "work/qa/tour_jp/_raw"
    dst = ROOT / "work/qa/tour_jp"
    dst.mkdir(parents=True, exist_ok=True)
    for d in raw.iterdir():
        final = d / "final.png"
        if d.is_dir() and final.exists():
            shutil.copy2(final, dst / f"{d.name}.png")


def run_group(label, jobs, workers=5):
    print(f"=== {label}: {len(jobs)} jobs (workers={workers}) ===")
    by_name = {j["name"]: j for j in jobs}

    def run_one(name):
        j = by_name[name]
        out = Path(j["marker"]).parent
        out.mkdir(parents=True, exist_ok=True)
        return pool.run_cmd(j["cmd"], out / "run.log", j["timeout"])

    res = pool.run_pool(list(by_name), run_one, workers=workers,
                        key=lambda n: by_name[n]["key"],
                        marker=lambda n: by_name[n]["marker"])
    bad = [(n, s) for n, s in res.items() if s not in ("ok", "skipped")]
    for n, s in bad:
        print(f"FAIL {n}: {s}")
    skipped = sum(1 for s in res.values() if s == "skipped")
    print(f"=== {label}: {len(res) - len(bad)}/{len(res)} ok ({skipped} skipped) ===")
    return len(bad)


def main():
    which = sys.argv[1] if len(sys.argv) > 1 else "all"
    bad = 0
    if which in ("en", "all"):
        bad += run_group("EN targeted", en_jobs(), workers=5)
    if which in ("stress", "all"):
        bad += run_group("Stress saves", stress_jobs(), workers=4)
    if which in ("jp", "all"):
        bad += run_group("JP reference", jp_jobs(), workers=5)
        flatten_jp()
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
