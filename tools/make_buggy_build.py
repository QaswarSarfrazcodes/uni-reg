"""Defect seeding: create build v1.0 with known bugs, run the suites on it (Cycle 1).

Defect seeding is a recognised technique: someone who is NOT a tester plants
known bugs and keeps the list secret. The testers run their suite and report
what failed. Afterwards the answer key shows how many seeded bugs were caught:

    defect detection % = seeded bugs found / seeded bugs planted x 100

Usage (from the project root):
    python tools/make_buggy_build.py            # create build/unireg_v1.0 only
    python tools/make_buggy_build.py --run      # create it AND run Cycle 1 on it

The fixed code in the project root is build v1.1 (Cycle 2 = python run_all.py).
"""
import argparse
import glob
import json
import os
import shutil
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build", "unireg_v1.0")
IGNORE = shutil.ignore_patterns("venv", ".venv", "build", "reports", "instance", ".git",
                                "__pycache__", ".pytest_cache", "*.pyc", "docs")

# id, file, find, replace, title, severity, priority, test cases expected to catch it
SEEDED_BUGS = [
    ("BUG-01", "services/registration.py",
     "    if total_ch > MAX_CH:", "    if total_ch >= MAX_CH:",
     "21 credit hours rejected (off-by-one on maximum)", "Major", "High",
     ["TC-REG-03"]),
    ("BUG-02", "services/grading.py",
     '(85, "A", 4.0),', '(86, "A", 4.0),',
     "Marks 85 graded B+ instead of A", "Major", "High",
     ["TC-GPA-06", "TC-ADM-03"]),
    ("BUG-03", "services/fee.py",
     "    if discount > MAX_DISCOUNT:                        # D5",
     "    if discount > 0.65:                                # D5",
     "Discount exceeds 60% cap (65% applied)", "Critical", "High",
     ["TC-FEE-02", "TC-FEE-04", "TC-WB-06"]),
    ("BUG-04", "services/grading.py",
     "    if not results:\n        return 0.0\n", "",
     "Results/GPA crash for a student with no results (ZeroDivisionError)", "Major", "Medium",
     ["TC-WB-08"]),
    ("BUG-05", "services/auth.py",
     "    if locked_until is not None and now < locked_until:",
     "    if locked_until is not None:",
     "Account lock never lifted after lock time", "Major", "Medium",
     ["TC-AUTH-10", "TC-AUTH-11"]),
    ("BUG-06", "app.py",
     '    @app.route("/register", methods=["GET", "POST"])\n    @login_required\n',
     '    @app.route("/register", methods=["GET", "POST"])\n',
     "/register opens without login (no session check)", "Critical", "High",
     ["TC-SEC-02"]),
    ("BUG-07", "services/registration.py",
     '            return False, f"Time clash between {slots[slot]} and {code}"',
     '            return False, "Error"',
     "Time clash shows unclear message 'Error'", "Minor", "Low",
     ["TC-REG-10", "TC-NFR-03"]),
    ("BUG-08", "services/auth.py",
     "    if not (PASSWORD_MIN <= len(password) <= PASSWORD_MAX):",
     "    if not (PASSWORD_MIN <= len(password) <= PASSWORD_MAX + 1):",
     "17-character password accepted (maximum is 16)", "Minor", "Medium",
     ["TC-AUTH-07"]),
    ("BUG-09", "services/grading.py",
     "    return cgpa is not None and cgpa < PROBATION_CGPA",
     "    return cgpa is not None and cgpa <= PROBATION_CGPA",
     "Student with CGPA exactly 2.00 treated as on probation", "Major", "Medium",
     ["TC-REG-05", "TC-REG-06"]),
    ("BUG-10", "services/registration.py",
     "    if days_late <= LATE_DAYS_ALLOWED:",
     "    if days_late < LATE_DAYS_ALLOWED:",
     "Registration blocked on day 7 of the late period", "Major", "Medium",
     ["TC-FEE-10"]),
]


def create_build():
    if os.path.exists(BUILD):
        shutil.rmtree(BUILD)
    shutil.copytree(ROOT, BUILD, ignore=IGNORE)
    for bug_id, rel, find, replace, *_ in SEEDED_BUGS:
        path = os.path.join(BUILD, rel)
        text = open(path, encoding="utf-8").read()
        if text.count(find) != 1:
            sys.exit(f"{bug_id}: pattern not found exactly once in {rel}; was the code changed?")
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(text.replace(find, replace))
    key = [{"bug_id": b[0], "file": b[1], "title": b[4], "severity": b[5], "priority": b[6],
            "catching_tcs": b[7], "planted_code": b[3].strip() or "(lines removed)",
            "correct_code": b[2].strip()} for b in SEEDED_BUGS]
    os.makedirs(os.path.join(ROOT, "reports"), exist_ok=True)
    with open(os.path.join(ROOT, "build", "seeded_bugs_answer_key.json"), "w", encoding="utf-8") as fh:
        json.dump(key, fh, indent=2)
    print(f"Build v1.0 with {len(SEEDED_BUGS)} seeded bugs created at {BUILD}")
    print("Answer key (keep it away from the testers): build/seeded_bugs_answer_key.json")


def run_cycle1():
    subprocess.call([sys.executable, "run_all.py", "--cycle", "cycle1"], cwd=BUILD)
    # Copy the Cycle 1 evidence back into the main reports folder
    for path in glob.glob(os.path.join(BUILD, "reports", "*cycle1*")):
        shutil.copy(path, os.path.join(ROOT, "reports"))
    print("Cycle 1 reports copied to reports/ (files with 'cycle1' in the name)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--run", action="store_true", help="run Cycle 1 on the buggy build")
    args = parser.parse_args()
    create_build()
    if args.run:
        run_cycle1()
