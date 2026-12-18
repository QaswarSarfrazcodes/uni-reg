"""Root conftest: makes services/ importable and records results per test case ID.

Tag a test with the test case IDs it proves:
    @pytest.mark.tc("TC-REG-01")
After the run, reports/tc_results_<cycle>.json maps every TC ID to
Pass / Fail / Blocked. tools/build_test_sheet.py reads it to fill the
execution report and defect log in docs/TestCases.xlsx.
"""
import json
import os

import pytest

_RANK = {"Pass": 0, "Blocked": 1, "Fail": 2}
_results = {}


def pytest_configure(config):
    config.addinivalue_line("markers", "tc(*ids): test case IDs this test proves")


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    # Record the call phase; also record setup errors (e.g. browser missing)
    if rep.when == "call" or (rep.when == "setup" and not rep.passed):
        if rep.passed:
            status = "Pass"
        elif rep.skipped:
            status = "Blocked"
        else:
            status = "Fail"
        for marker in item.iter_markers("tc"):
            for tc_id in marker.args:
                entry = _results.setdefault(tc_id, {"status": "Pass", "tests": []})
                if _RANK[status] > _RANK[entry["status"]]:
                    entry["status"] = status
                entry["tests"].append({"test": item.nodeid, "status": status,
                                       "detail": _short(rep) if status != "Pass" else ""})


def _short(rep):
    text = str(rep.longrepr) if rep.longrepr else ""
    lines = [ln for ln in text.splitlines() if ln.startswith("E ")]
    return " | ".join(ln[2:].strip() for ln in lines[:3])[:400] or text[-300:]


def pytest_sessionfinish(session, exitstatus):
    if not _results:
        return
    cycle = os.environ.get("UNIREG_CYCLE", "latest")
    os.makedirs("reports", exist_ok=True)
    path = os.path.join("reports", f"tc_results_{cycle}.json")
    merged = {}
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            merged = json.load(fh)
    for tc_id, entry in _results.items():
        old = merged.get(tc_id)
        if old is None:
            merged[tc_id] = entry
        else:
            old["tests"].extend(entry["tests"])
            if _RANK[entry["status"]] > _RANK[old["status"]]:
                old["status"] = entry["status"]
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(merged, fh, indent=2, sort_keys=True)
