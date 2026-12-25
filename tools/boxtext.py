"""Every text with the box it is shown in, for the skill's boxes.py: phase 5's check.

    python -X utf8 tools/boxtext.py [--boot]    write work/qa/boxtext.tsv, then run boxes.py on it and docs/boxes.tsv
                                                --boot also starts both marker discs up to the title menu
Subtitles are listed page by page, as they wrap on screen.
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import scenes  # noqa: E402
import subs  # noqa: E402
import transcript  # noqa: E402
from skill import SKILL  # noqa: E402

OUT, BOXES = ROOT / "work/qa/boxtext.tsv", ROOT / "docs/boxes.tsv"
# first match wins; a new source with no row here stops the check
GROUPS = [(re.compile(p), g) for p, g in [
    (r"MET", "opening_movie"), (r"STR2000@(e100|4193d)", "choice_screen"), (r"STR2000@", "story_choice"),
    (r"STR100\d", "keyword"), (r"STR101\d$|BD@", "battle_label"), (r"STR2002", "title_menu"), (r"STR2003", "save_menu"),
    (r"STR2005", "save_message"), (r"STR3001", "title_art"), (r"STR301\d", "music_title"), (r"STR4\d\d\d", "profile_card"),
    (r"STR5\d\d\d", "disc_swap"), (r"STR60[01]1", "credits_title"), (r"STR6032", "prop"),(r"STR6999", "credits"), (r"STR8000", "clear_save"),
    (r"STR9999", "boot_check"), (r"STR101@", "cast_caption"), (r"STR(116|213|315|416|515|722)$", "preview_title"),
    (r"STR(105|703|707)@|STR703|BG(7|19|20|50|139)$", "prop"), (r"STR\d\d\d$", "place_name"), (r"BG(106|109)$", "end_card"),
    (r"BG118$", "land_title"), (r"BG\d+$", "title_card")]]


def group(source):
    return next((g for p, g in GROUPS if p.match(source)), f"UNKNOWN {source}")


def subtitle_groups():
    """{clip id: group}: where each voice clip is heard"""
    land = set(subs.scene_clips(scenes.scenes()[801][1]))
    story = {c for i, (_, b) in scenes.scenes().items() if i != 801 for c in subs.scene_clips(b)}
    return {c: "sub_story" if c in story else "sub_land" for c in land | story}


def rows():
    where = subtitle_groups()
    for name, lines in subs.script().items():
        g = ("opening_movie" if name == "met" else "sub_film" if name.startswith("film_")
             else where.get(int(name), "sub_menu"))
        for r in lines:
            en = "|".join(subs.pages(r["en"])).replace("\n", "\\n") if r["en"] else ""
            yield r["id"], g, r["ja"], en
    for path in sorted((ROOT / "script/graphics").glob("*.tsv")):
        for r in transcript.read(path):
            yield r["id"], group(r["id"].rsplit("_", 1)[0]), r["ja"], r["en"]
    for r in transcript.read(ROOT / "script/exe.tsv"):
        yield r["id"], "card_title", r["ja"], r["en"]


def main():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text("".join("\t".join(r) + "\n" for r in rows()), encoding="utf-8", newline="\n")
    jobs = [["boxes.py", OUT, BOXES, "--root", ROOT]]
    if "--boot" in sys.argv:
        jobs += [["emu.py", f"build/metamorv_d{d}_marker.cue", "--out", f"work/qa/smoke_{d}marker", "--route", "tools/routes/boot.txt",
                  "--smoke"] for d in (1, 2)]
    running = [subprocess.Popen([sys.executable, "-X", "utf8", str(Path(SKILL) / "scripts" / j[0]), *map(str, j[1:])], cwd=ROOT)
               for j in jobs]
    return 1 if any([p.wait() for p in running]) else 0


if __name__ == "__main__":
    sys.exit(main())
