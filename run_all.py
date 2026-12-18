"""Run the automated tests in one go and save the reports.

    python run_all.py                    # Cycle 2 (default name)
    python run_all.py --cycle cycle1     # name the cycle

What it runs:
  1. White box / unit tests with pytest + coverage (tests/unit)
  2. Black box API tests: the Postman collection (tests/postman), run with Newman
     against a fresh copy of the app. Needs Node.js + Newman
     (npm install -g newman newman-reporter-htmlextra). Without Newman this step is
     skipped; run the collection in the Postman app instead (see IMPLEMENTATION_PLAN.md).

JMeter (performance) is run separately: see tests/jmeter/README.md.

Creates in reports/:
    <cycle>_unit.html            pytest HTML report
    coverage/index.html          coverage report (open in a browser)
    <cycle>_postman.html         Newman HTML report of the Postman run
    tc_results_<cycle>.json      Pass/Fail per test case ID
    <cycle>_summary.json         counts per suite
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.abspath(__file__))
COLLECTION = os.path.join("tests", "postman", "UniReg.postman_collection.json")
RANK = {"Pass": 0, "Blocked": 1, "Fail": 2}


def run_unit(cycle):
    junit = os.path.join("reports", f"{cycle}_unit.xml")
    cmd = [sys.executable, "-m", "pytest", "tests/unit", "-q", "-p", "no:cacheprovider",
           f"--junitxml={junit}", f"--html=reports/{cycle}_unit.html", "--self-contained-html",
           "--cov=services", "--cov-branch", "--cov-report=term",
           "--cov-report=html:reports/coverage", f"--cov-report=json:reports/{cycle}_coverage.json"]
    print("\n=== UNIT / WHITE BOX tests: pytest tests/unit --cov=services --cov-branch")
    code = subprocess.call(cmd, cwd=ROOT)
    counts = {"suite": "unit (pytest)", "tests": 0, "passed": 0, "failed": 0, "exit_code": code}
    if os.path.exists(junit):
        suite = ET.parse(junit).getroot()
        suite = suite.find("testsuite") if suite.tag == "testsuites" else suite
        counts["tests"] = int(suite.get("tests", 0))
        counts["failed"] = int(suite.get("failures", 0)) + int(suite.get("errors", 0))
        counts["passed"] = counts["tests"] - counts["failed"] - int(suite.get("skipped", 0))
    return counts


def start_app():
    """Start UniReg on a free port with a fresh database and a 2-second lock time."""
    sys.path.insert(0, ROOT)
    import logging
    logging.getLogger("werkzeug").setLevel(logging.ERROR)   # keep the Newman output readable
    from werkzeug.serving import make_server
    from app import create_app
    from seed import seed

    db = os.path.join(tempfile.mkdtemp(), "postman_run.db")
    seed(db)
    app = create_app({"DATABASE": db, "LOCK_SECONDS": 2})
    httpd = make_server("127.0.0.1", 0, app, threaded=True)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_port}"


def has_htmlextra():
    """True if the newman-reporter-htmlextra package is installed globally."""
    npm = shutil.which("npm")
    if not npm:
        return False
    try:
        root = subprocess.run([npm, "root", "-g"], capture_output=True, text=True, timeout=60).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return False
    return os.path.isdir(os.path.join(root, "newman-reporter-htmlextra"))


def run_postman(cycle):
    counts = {"suite": "API (Postman/Newman)", "requests": 0, "assertions": 0, "passed": 0, "failed": 0, "exit_code": 0}
    newman = shutil.which("newman")
    if not newman:
        print("\n=== POSTMAN: newman not found, skipped. Run tests/postman/UniReg.postman_collection.json "
              "in the Postman app, or: npm install -g newman newman-reporter-htmlextra")
        counts["skipped"] = True
        return counts, {}
    httpd, base = start_app()
    json_out = os.path.join("reports", f"{cycle}_postman.json")
    reporters = "cli,json"
    extra = ["--reporter-json-export", json_out]
    if has_htmlextra():
        reporters += ",htmlextra"
        extra += ["--reporter-htmlextra-export", os.path.join("reports", f"{cycle}_postman.html"),
                  "--reporter-htmlextra-title", f"UniReg API tests ({cycle})"]
    cmd = [newman, "run", COLLECTION, "--env-var", f"baseUrl={base}", "-r", reporters, "--color", "off"] + extra
    print(f"\n=== POSTMAN API tests: newman run {COLLECTION}")
    counts["exit_code"] = subprocess.call(cmd, cwd=ROOT)
    httpd.shutdown()

    tc = {}
    if os.path.exists(json_out):
        run = json.load(open(json_out, encoding="utf-8"))["run"]
        counts["requests"] = run["stats"]["requests"]["total"]
        counts["assertions"] = run["stats"]["assertions"]["total"]
        counts["failed"] = run["stats"]["assertions"]["failed"]
        counts["passed"] = counts["assertions"] - counts["failed"]
        for ex in run["executions"]:
            for a in ex.get("assertions", []):
                status = "Fail" if a.get("error") else "Pass"
                for tc_id in re.findall(r"TC-[A-Z]+-\d+", a["assertion"]):
                    entry = tc.setdefault(tc_id, {"status": "Pass", "tests": []})
                    if RANK[status] > RANK[entry["status"]]:
                        entry["status"] = status
                    detail = a["error"]["message"] if a.get("error") else ""
                    entry["tests"].append({"test": f"Postman: {ex['item']['name']} :: {a['assertion']}",
                                           "status": status, "detail": detail[:300]})
    return counts, tc


def merge(path, extra):
    data = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    for tc_id, entry in extra.items():
        old = data.get(tc_id)
        if old is None:
            data[tc_id] = entry
        else:
            old["tests"].extend(entry["tests"])
            if RANK[entry["status"]] > RANK[old["status"]]:
                old["status"] = entry["status"]
    json.dump(data, open(path, "w", encoding="utf-8"), indent=2, sort_keys=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cycle", default="cycle2")
    args = parser.parse_args()

    os.chdir(ROOT)
    os.makedirs("reports", exist_ok=True)
    os.environ["UNIREG_CYCLE"] = args.cycle
    tc_file = os.path.join("reports", f"tc_results_{args.cycle}.json")
    if os.path.exists(tc_file):
        os.remove(tc_file)

    unit = run_unit(args.cycle)
    postman, tc = run_postman(args.cycle)
    merge(tc_file, tc)

    coverage = {}
    cov_file = os.path.join("reports", f"{args.cycle}_coverage.json")
    if os.path.exists(cov_file):
        totals = json.load(open(cov_file, encoding="utf-8"))["totals"]
        coverage = {
            "statement_percent": round(100 * totals["covered_lines"] / max(1, totals["num_statements"]), 1),
            "branch_percent": round(100 * totals.get("covered_branches", 0) / max(1, totals.get("num_branches", 1)), 1),
        }
    summary = {"cycle": args.cycle, "unit": unit, "postman": postman, "coverage": coverage}
    json.dump(summary, open(os.path.join("reports", f"{args.cycle}_summary.json"), "w", encoding="utf-8"), indent=2)

    print("\n================ SUMMARY", args.cycle)
    print(f"Unit / white box (pytest): {unit['passed']} passed, {unit['failed']} failed (of {unit['tests']})")
    if postman.get("skipped"):
        print("API (Postman/Newman): skipped, newman not installed")
    else:
        print(f"API (Postman/Newman): {postman['requests']} requests, {postman['passed']} assertions passed, "
              f"{postman['failed']} failed (of {postman['assertions']})")
    if coverage:
        print(f"Coverage on services/: statements {coverage['statement_percent']}%, branches {coverage['branch_percent']}%")
    print(f"Per-test-case results: {tc_file}")
    ok = unit["exit_code"] == 0 and postman["exit_code"] == 0
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
