import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

from docx_kit import Report  # noqa: E402,F401
import figs  # noqa: E402,F401

REPO_URL = "https://github.com/KvitselV/service-center-requests"
OUT = HERE


def git(*args):
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8").stdout


def most_changed_file():
    changes = Counter()
    for line in git("log", "--all", "--numstat", "--format=").splitlines():
        parts = line.split("\t")
        if len(parts) == 3 and parts[0].isdigit() and not parts[2].endswith((".docx", ".png", ".xlsx")):
            changes[parts[2]] += int(parts[0]) + int(parts[1])
    return changes.most_common(1)[0]


def out(n):
    return OUT / f"Отчёт_ЛР{n}_Квицель.docx"
