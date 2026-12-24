"""Phase 0 check: the skill's doctor.py with the guard canary and a smoke boot of the built disc 1.
A script so no shell has to expand "$(python tools/skill.py)" (harnesses may use cmd.exe)."""
import subprocess
import sys
from pathlib import Path

from skill import SCRIPTS

ROOT = Path(__file__).resolve().parents[1]
smoke = subprocess.list2cmdline([sys.executable, "-X", "utf8", f"{SCRIPTS}/emu.py", "build/metamorv_d1_en.cue",
                                 "--out", "work/qa/smoke", "--route", "tools/routes/boot.txt", "--smoke"])
smoke = smoke.replace("\\", "/")  # doctor.py runs it through sh, which eats backslashes
sys.exit(subprocess.run([sys.executable, "-X", "utf8", f"{SCRIPTS}/doctor.py", ".", "--guard", "--smoke", smoke],
                        cwd=ROOT).returncode)
