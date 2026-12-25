"""Assemble readable Phase 8 QA contact sheets into work/qa/tour/ using $SKILL/scripts/sheet.py.

    python -X utf8 tools/qa_sheets.py
"""
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SKILL  # noqa: E402

SHEET = Path(SKILL) / "scripts/sheet.py"
TOUR = ROOT / "work/qa/tour"
STATES = ROOT / "work/states"
P8_EN = ROOT / "work/qa/p8_en"
P8_STRESS = ROOT / "work/qa/p8_stress"
TOUR_JP = ROOT / "work/qa/tour_jp"


def run_sheet(srcs, out, cols=3, div=1, max_tiles=9, changed=None, zoom=None):
    if not srcs:
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-X", "utf8", str(SHEET), *[str(s) for s in srcs],
           "--cols", str(cols), "--div", str(div), "--max", str(max_tiles), "--out", str(out)]
    if changed is not None:
        cmd += ["--changed", str(changed)]
    if zoom is not None:
        cmd += ["--zoom", str(zoom)]
    r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        raise RuntimeError(f"sheet.py failed on {out}: {r.stdout}\n{r.stderr}")


def copy_one(src, dst):
    if src.exists():
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dst)
        return True
    return False


def main():
    if TOUR.exists():
        shutil.rmtree(TOUR)
    TOUR.mkdir(parents=True, exist_ok=True)

    # 1. Exact single-frame EN screens that have JP reference twins (matched 1:1 with work/qa/tour_jp/<id>.png)
    jp_ids = sorted(p.stem for p in TOUR_JP.glob("*.png")) if TOUR_JP.exists() else []
    copied_jp_pairs = 0
    for name in jp_ids:
        candidates = [
            P8_EN / name / "final.png",
            STATES / "d1" / f"{name}.png",
            STATES / "d2" / f"{name}.png",
        ]
        for c in candidates:
            if copy_one(c, TOUR / "pairs" / f"{name}.png"):
                copied_jp_pairs += 1
                break
    # Also keep exact top-level filenames for pairs matching tour_jp? Better: copy directly to TOUR/<id>.png
    # so vqa.py finds Path(a.jp) / f"{i}.png" with id = <name> (no subfolder mismatch!).
    for p in (TOUR / "pairs").glob("*.png"):
        shutil.move(str(p), str(TOUR / p.name))
    if (TOUR / "pairs").exists():
        (TOUR / "pairs").rmdir()

    # 2. All 21 profiles (2x2 sheets at div=1 -> 640x480 zoomed by vqa.py)
    profs = sorted((STATES / "d1").glob("profile_*.png"), key=lambda p: int(p.stem.split("_")[1]))
    run_sheet(profs, TOUR / "profiles_all/sheet.png", cols=2, div=1, max_tiles=4)

    # 3. All 8 music pages (48 track titles!)
    musics = sorted((STATES / "d1").glob("music_*.png"), key=lambda p: int(p.stem.split("_")[1]))
    run_sheet(musics, TOUR / "music_all/sheet.png", cols=2, div=1, max_tiles=4)

    # 4. All battle command menus (battle_N_M)
    battle_cmds = sorted([p for d in (1, 2) for p in (STATES / f"d{d}").glob("battle_*_*.png")])
    run_sheet(battle_cmds, TOUR / "battle_cmds/sheet.png", cols=2, div=1, max_tiles=4)

    # 5. All choice / keyword / partner / briefing screens (op2f, op1d, op08, op31)
    ops = sorted([p for d in (1, 2) for p in (STATES / f"d{d}").glob("s*_op*.png")])
    run_sheet(ops, TOUR / "story_ops/sheet.png", cols=2, div=1, max_tiles=6)

    # 6. All story scene proof shots (d1 + d2) — 3x3 native 1:1 (960x720)
    scenes = sorted([p for d in (1, 2) for p in (STATES / f"d{d}").glob("s*.png") if "_op" not in p.stem])
    run_sheet(scenes, TOUR / "scenes/sheet.png", cols=3, div=1, max_tiles=9)

    # 7. All battle films (d1 + d2) — 3x3 native 1:1 (960x720)
    films = sorted([p for d in (1, 2) for p in (STATES / f"d{d}").glob("film_*.png")])
    run_sheet(films, TOUR / "films/sheet.png", cols=3, div=1, max_tiles=9)

    # 8. Stress saves (individual frames so full load/save text is crystal clear!)
    if P8_STRESS.exists():
        for d in sorted(P8_STRESS.iterdir()):
            if d.is_dir() and (d / "final.png").exists():
                copy_one(d / "final.png", TOUR / "stress" / f"{d.name}.png")

    # 9. Targeted sequence sheets (credits, opening movie, boot check, cast captions, previews, math book, poster, subtitles)
    seq_dirs = [
        ("boot_check", 3, 1, 9, 0.01),
        ("credits_d2", 2, 1, 6, 0.03),
        ("opening_movie", 2, 1, 6, 0.05),
        ("cast_s101", 2, 1, 6, 0.02),
        ("land_title", 2, 1, 6, 0.02),
        ("land_math", 2, 1, 6, 0.02),
        ("prop_poster_105", 2, 1, 6, 0.02),
        ("preview_116", 2, 1, 6, 0.03),
        ("preview_213", 2, 1, 6, 0.03),
        ("preview_315", 2, 1, 6, 0.03),
        ("preview_416", 2, 1, 6, 0.03),
        ("preview_515", 2, 1, 6, 0.03),
        ("preview_722", 2, 1, 6, 0.03),
        ("sub_story_202", 2, 1, 4, 0.002),
        ("sub_story_115", 2, 1, 4, 0.002),
        ("sub_film_1_5", 2, 1, 4, 0.002),
        ("sub_film_2_6", 2, 1, 4, 0.002),
        ("sub_film_7_30", 2, 1, 4, 0.002),
        ("sub_clip_1001", 2, 1, 4, None),
        ("sub_clip_4001", 2, 1, 4, None),
        ("sub_menu_title", 2, 1, 4, 0.002),
    ]
    for name, cols, div, max_t, chg in seq_dirs:
        d = P8_EN / name
        if d.is_dir():
            frames = sorted(d.glob("f*.png"))
            if frames:
                run_sheet(frames, TOUR / "seq" / f"{name}.png", cols=cols, div=div, max_tiles=max_t, changed=chg)

    # 10. Also include movie_1, movie_2, pause_0..5 proof shots
    extras = sorted([p for p in (STATES / "d1").glob("movie_*.png")]
                    + [p for p in (STATES / "d1").glob("pause_*.png")]
                    + [p for p in (STATES / "d1").glob("debug.png")])
    run_sheet(extras, TOUR / "extras/sheet.png", cols=2, div=1, max_tiles=6)

    total = sorted(TOUR.rglob("*.png"))
    print(f"Created {len(total)} QA sheets/frames under {TOUR.relative_to(ROOT)} ({copied_jp_pairs} with JP twins)")


if __name__ == "__main__":
    main()
