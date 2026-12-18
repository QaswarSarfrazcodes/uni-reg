"""Build docs/TestCases.xlsx from the catalog and the real test results.

Run after both cycles:
    python tools/make_buggy_build.py --run      # Cycle 1 on build v1.0 (seeded bugs)
    python run_all.py                           # Cycle 2 on build v1.1 (fixed)
    python tools/build_test_sheet.py

Sheets: Legend, RTM, Test Cases, Execution Report, Defect Log, Summary.
Execution counts and summary numbers are Excel formulas over the Test Cases
and Defect Log sheets, so editing a status cell updates every total.
"""
import json
import os
import re
import sys

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from test_catalog import MODULES, REQUIREMENTS, TEST_CASES  # noqa: E402

REPORTS = os.path.join(ROOT, "reports")
OUT = os.path.join(ROOT, "docs", "TestCases.xlsx")

FONT = "Arial"
HEAD_FILL = PatternFill("solid", start_color="12355B")
SUB_FILL = PatternFill("solid", start_color="E8EEF5")
INPUT_FILL = PatternFill("solid", start_color="FFFF00")
GREEN = PatternFill("solid", start_color="D9F2E1")
RED = PatternFill("solid", start_color="FBDADA")
GREY = PatternFill("solid", start_color="EDEDED")
AMBER = PatternFill("solid", start_color="FFF1CC")
THIN = Side(style="thin", color="C9D2DC")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def load(name, default):
    path = os.path.join(REPORTS, name)
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return default


def load_key():
    path = os.path.join(ROOT, "build", "seeded_bugs_answer_key.json")
    if os.path.exists(path):
        return json.load(open(path, encoding="utf-8"))
    from make_buggy_build import SEEDED_BUGS  # noqa: E402
    return [{"bug_id": b[0], "file": b[1], "title": b[4], "severity": b[5], "priority": b[6],
             "catching_tcs": b[7]} for b in SEEDED_BUGS]


def manual_results():
    """Cases not run by pytest or Postman. Edit reports/manual_results.json to record your own runs."""
    data = load("manual_results.json", {})
    jm = load("jmeter_summary.json", None)
    if "TC-NFR-01" not in data and jm:
        t = jm["Total"]
        ok = t["avg_ms"] < 2000 and t["error_pct"] == 0
        data["TC-NFR-01"] = {"cycle1": "Not Run", "cycle2": "Pass" if ok else "Fail",
                             "actual": f"JMeter: {t['samples']} samples, average {t['avg_ms']} ms, "
                                       f"90% line {t['p90_ms']} ms, errors {t['error_pct']:.2f}%"}
    data.setdefault("TC-NFR-02", {"cycle1": "Not Run", "cycle2": "Not Run",
                                  "actual": "Open the site in Chrome and Firefox and repeat TC-AUTH-01 and TC-REG-02"})
    return data


def style_header(ws, row, ncols):
    for col in range(1, ncols + 1):
        cell = ws.cell(row=row, column=col)
        cell.font = Font(name=FONT, bold=True, color="FFFFFF", size=10)
        cell.fill = HEAD_FILL
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER


def style_body(ws, first_row, last_row, ncols, wrap_cols=()):
    for r in range(first_row, last_row + 1):
        for c in range(1, ncols + 1):
            cell = ws.cell(row=r, column=c)
            if cell.font is None or not cell.font.bold:
                cell.font = Font(name=FONT, size=10)
            cell.border = BORDER
            cell.alignment = Alignment(vertical="top", wrap_text=c in wrap_cols)


def widths(ws, values):
    for i, w in enumerate(values, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def status_colors(ws, rng):
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Pass"'], fill=GREEN))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Fail"'], fill=RED))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Blocked"'], fill=AMBER))
    ws.conditional_formatting.add(rng, CellIsRule(operator="equal", formula=['"Not Run"'], fill=GREY))


def title(ws, text, sub=None):
    ws["A1"] = text
    ws["A1"].font = Font(name=FONT, bold=True, size=14, color="12355B")
    if sub:
        ws["A2"] = sub
        ws["A2"].font = Font(name=FONT, italic=True, size=9, color="555555")


def main():
    c1 = load("tc_results_cycle1.json", {})
    c2 = load("tc_results_cycle2.json", {})
    s1 = load("cycle1_summary.json", {})
    s2 = load("cycle2_summary.json", {})
    manual = manual_results()
    key = load_key()

    def status(results, cycle, tc):
        if tc in manual:
            return manual[tc][cycle]
        return results.get(tc, {}).get("status", "Not Run")

    def detail(results, tc):
        if tc in manual:
            return manual[tc].get("actual", "")
        tests = results.get(tc, {}).get("tests", [])
        bad = [t for t in tests if t["status"] != "Pass"]
        if not bad:
            return "As expected" if tests else ""
        t = bad[0]
        return f"{t['test'].split('::')[-1]}: {t['detail']}"[:300]

    bug_for_tc = {}
    for bug in key:
        for tc in bug["catching_tcs"]:
            if c1.get(tc, {}).get("status") == "Fail":
                bug_for_tc.setdefault(tc, []).append(bug["bug_id"])

    wb = Workbook()

    # ------------------------------------------------------------------ Legend
    ws = wb.active
    ws.title = "Legend"
    title(ws, "UniReg – Test Case Workbook", "Generated by tools/build_test_sheet.py from real pytest and Postman results")
    rows = [
        ("Sheet", "What it holds"),
        ("RTM", "Phase 1: 20 testing requirements traced to test cases, with Cycle 2 status"),
        ("Test Cases", "Phase 3: every test case (ID, steps, data, expected) + Phase 4 status for Cycle 1 and 2"),
        ("Execution Report", "Phase 4: planned / executed / passed / failed per module (formulas)"),
        ("Defect Log", "Phase 4: defects found in Cycle 1 on build v1.0, retested in Cycle 2 on v1.1"),
        ("Summary", "Phase 5: Test Summary Report numbers (formulas + values from the run)"),
        ("", ""),
        ("Status values", "Pass · Fail · Blocked · Not Run (type exactly these words; totals update)"),
        ("Cells to edit", "Status columns in Test Cases, Status column in Defect Log, yellow cells in Summary"),
        ("Cycle 1", "Build v1.0 = code with 10 seeded bugs (tools/make_buggy_build.py --run)"),
        ("Cycle 2", "Build v1.1 = fixed code in the project root (python run_all.py)"),
        ("Example row", "TC-REG-01 · Registration · 11 credit hours rejected · BVA · Edge · ... · Pass"),
    ]
    for i, (a, b) in enumerate(rows, start=4):
        ws.cell(row=i, column=1, value=a)
        ws.cell(row=i, column=2, value=b)
    style_header(ws, 4, 2)
    style_body(ws, 5, 3 + len(rows), 2, wrap_cols=(2,))
    widths(ws, [20, 95])

    # ------------------------------------------------------------------ RTM
    ws = wb.create_sheet("RTM")
    title(ws, "Requirements Traceability Matrix (Phase 1 deliverable)")
    head = ["TR ID", "Testing requirement", "Source", "Technique", "Priority", "Test cases", "# cases",
            "Cycle 2 status"]
    ws.append([])
    ws.append(head)
    hr = 3
    style_header(ws, hr, len(head))
    for tr, text, src, tech, prio, tcs in REQUIREMENTS:
        sts = [status(c2, "cycle2", tc) for tc in tcs]
        if "Fail" in sts:
            overall = "Fail"
        elif "Not Run" in sts and len(set(sts)) == 1:
            overall = "Not Run"
        elif "Not Run" in sts or "Blocked" in sts:
            overall = "Blocked"
        else:
            overall = "Pass"
        ws.append([tr, text, src, tech, prio, ", ".join(tcs), len(tcs), overall])
    last = ws.max_row
    style_body(ws, hr + 1, last, len(head), wrap_cols=(2, 4, 6))
    status_colors(ws, f"H{hr + 1}:H{last}")
    ws.freeze_panes = "B4"
    widths(ws, [8, 48, 9, 20, 9, 46, 8, 12])

    # ------------------------------------------------------------------ Test Cases
    ws = wb.create_sheet("Test Cases")
    title(ws, "Test cases (Phase 3) and execution results (Phase 4)")
    head = ["TC ID", "Module", "Title", "Technique", "Type", "Precondition", "Steps", "Test data",
            "Expected result", "Automated in", "Cycle 1 (v1.0)", "Cycle 1 actual result",
            "Cycle 2 (v1.1)", "Cycle 2 actual result", "Defect ID"]
    ws.append([])
    ws.append(head)
    style_header(ws, 3, len(head))
    for tc in TEST_CASES:
        tc_id = tc[0]
        ws.append(list(tc) + [status(c1, "cycle1", tc_id), detail(c1, tc_id),
                              status(c2, "cycle2", tc_id), detail(c2, tc_id),
                              ", ".join(bug_for_tc.get(tc_id, []))])
    tc_last = ws.max_row
    style_body(ws, 4, tc_last, len(head), wrap_cols=(3, 6, 7, 8, 9, 12, 14))
    status_colors(ws, f"K4:K{tc_last}")
    status_colors(ws, f"M4:M{tc_last}")
    ws.freeze_panes = "C4"
    ws.auto_filter.ref = f"A3:{get_column_letter(len(head))}{tc_last}"
    widths(ws, [12, 14, 30, 16, 11, 22, 30, 24, 30, 14, 11, 40, 11, 26, 10])

    # ------------------------------------------------------------------ Execution Report
    ws = wb.create_sheet("Execution Report")
    title(ws, "Test execution report (Phase 4)",
          "Counts are formulas over the 'Test Cases' sheet; change a status there and these update")
    tc_rng = f"'Test Cases'!$B$4:$B${tc_last}"
    blocks = [("Cycle 1 – build v1.0 (seeded bugs)", "K"), ("Cycle 2 – build v1.1 (after fixes)", "M")]
    row = 4
    total_rows = {}
    for label, col in blocks:
        ws.cell(row=row, column=1, value=label).font = Font(name=FONT, bold=True, size=12, color="12355B")
        row += 1
        head = ["Module", "Planned", "Executed", "Passed", "Failed", "Blocked", "Not Run", "Pass %"]
        for i, h in enumerate(head, start=1):
            ws.cell(row=row, column=i, value=h)
        style_header(ws, row, len(head))
        first = row + 1
        st_rng = f"'Test Cases'!${col}$4:${col}${tc_last}"
        for m in MODULES:
            row += 1
            ws.cell(row=row, column=1, value=m)
            ws.cell(row=row, column=2, value=f'=COUNTIF({tc_rng},A{row})')
            ws.cell(row=row, column=4, value=f'=COUNTIFS({tc_rng},A{row},{st_rng},"Pass")')
            ws.cell(row=row, column=5, value=f'=COUNTIFS({tc_rng},A{row},{st_rng},"Fail")')
            ws.cell(row=row, column=6, value=f'=COUNTIFS({tc_rng},A{row},{st_rng},"Blocked")')
            ws.cell(row=row, column=7, value=f'=COUNTIFS({tc_rng},A{row},{st_rng},"Not Run")')
            ws.cell(row=row, column=3, value=f"=B{row}-G{row}")
            ws.cell(row=row, column=8, value=f"=IF(C{row}=0,0,D{row}/C{row})")
        row += 1
        ws.cell(row=row, column=1, value="Total")
        for c in range(2, 8):
            L = get_column_letter(c)
            ws.cell(row=row, column=c, value=f"=SUM({L}{first}:{L}{row - 1})")
        ws.cell(row=row, column=8, value=f"=IF(C{row}=0,0,D{row}/C{row})")
        total_rows[col] = row
        style_body(ws, first, row, 8)
        for c in range(1, 9):
            ws.cell(row=row, column=c).font = Font(name=FONT, bold=True, size=10)
            ws.cell(row=row, column=c).fill = SUB_FILL
        for r in range(first, row + 1):
            ws.cell(row=r, column=8).number_format = "0.0%"
        row += 3
    # automated runs (pytest unit tests and Postman/Newman assertions)
    ws.cell(row=row, column=1, value="Automated runs").font = Font(name=FONT, bold=True, size=12, color="12355B")
    row += 1
    head = ["Cycle", "Suite", "Checks", "Passed", "Failed"]
    for i, h in enumerate(head, start=1):
        ws.cell(row=row, column=i, value=h)
    style_header(ws, row, len(head))
    first = row + 1
    for name, summ in (("Cycle 1", s1), ("Cycle 2", s2)):
        u, pm = summ.get("unit"), summ.get("postman")
        if u:
            row += 1
            for i, v in enumerate([name, "Unit / white box (pytest tests)", u["tests"], u["passed"], u["failed"]], start=1):
                ws.cell(row=row, column=i, value=v)
        if pm and not pm.get("skipped"):
            row += 1
            for i, v in enumerate([name, f"API black box (Postman: {pm['requests']} requests, assertions)",
                                   pm["assertions"], pm["passed"], pm["failed"]], start=1):
                ws.cell(row=row, column=i, value=v)
    style_body(ws, first, row, len(head))
    row += 1
    ws.cell(row=row, column=1, value="Source: reports/cycle1_summary.json and reports/cycle2_summary.json "
                                     "(pytest JUnit XML and Newman JSON). JMeter: reports/jmeter_summary.json").font = \
        Font(name=FONT, italic=True, size=9)
    widths(ws, [36, 10, 10, 10, 10, 10, 10, 10])

    # ------------------------------------------------------------------ Defect Log
    ws = wb.create_sheet("Defect Log")
    title(ws, "Defect log (Phase 4)",
          "Defects found by the Cycle 1 run on build v1.0; retested in Cycle 2 on v1.1. "
          "Life cycle: New -> Assigned -> Fixed -> Retested -> Closed")
    head = ["Bug ID", "Title", "Found by TC", "Module", "Severity", "Priority", "Steps to reproduce",
            "Expected", "Actual (Cycle 1)", "Found in", "Fixed in", "Status", "Found by suite?"]
    ws.append([])
    ws.append(head)
    style_header(ws, 3, len(head))
    catalog = {tc[0]: tc for tc in TEST_CASES}
    for bug in key:
        found = [tc for tc in bug["catching_tcs"] if c1.get(tc, {}).get("status") == "Fail"]
        ref = catalog[(found or bug["catching_tcs"])[0]]
        fixed = all(status(c2, "cycle2", tc) == "Pass" for tc in bug["catching_tcs"])
        ws.append([bug["bug_id"], bug["title"], ", ".join(found) or "(not detected)", ref[1],
                   bug["severity"], bug["priority"], f"{ref[5]}. {ref[6]} ({ref[7]})", ref[8],
                   detail(c1, found[0]) if found else "", "v1.0", "v1.1" if fixed else "",
                   "Closed" if fixed else "Open", "Yes" if found else "No"])
    d_last = ws.max_row
    style_body(ws, 4, d_last, len(head), wrap_cols=(2, 3, 7, 8, 9))
    ws.conditional_formatting.add(f"E4:E{d_last}", CellIsRule(operator="equal", formula=['"Critical"'], fill=RED))
    ws.conditional_formatting.add(f"E4:E{d_last}", CellIsRule(operator="equal", formula=['"Major"'], fill=AMBER))
    ws.conditional_formatting.add(f"L4:L{d_last}", CellIsRule(operator="equal", formula=['"Closed"'], fill=GREEN))
    ws.conditional_formatting.add(f"L4:L{d_last}", CellIsRule(operator="equal", formula=['"Open"'], fill=RED))
    ws.freeze_panes = "C4"
    widths(ws, [9, 34, 22, 15, 10, 9, 40, 30, 46, 9, 9, 9, 10])
    ws.cell(row=d_last + 2, column=1,
            value="Severity: Critical = wrong money or security hole; Major = rule broken; Minor = message or "
                  "cosmetic. Bugs were planted by defect seeding (tools/make_buggy_build.py).").font = \
        Font(name=FONT, italic=True, size=9)

    # ------------------------------------------------------------------ Summary
    ws = wb.create_sheet("Summary")
    title(ws, "Test Summary Report (Phase 5)")
    t1, t2 = total_rows["K"], total_rows["M"]
    er = "'Execution Report'"
    dl = f"'Defect Log'"
    cov = s2.get("coverage", {})
    u2, p2 = s2.get("unit", {}), s2.get("postman", {})
    rows = [
        ("Item", "Value", "Notes"),
        ("Project / build tested", "UniReg v1.0 (Cycle 1), v1.1 (Cycle 2)", ""),
        ("Test cases planned", f"={er}!B{t2}", "From Execution Report"),
        ("Cycle 1 executed", f"={er}!C{t1}", ""),
        ("Cycle 1 passed", f"={er}!D{t1}", ""),
        ("Cycle 1 failed", f"={er}!E{t1}", ""),
        ("Cycle 2 executed", f"={er}!C{t2}", ""),
        ("Cycle 2 passed", f"={er}!D{t2}", ""),
        ("Cycle 2 failed", f"={er}!E{t2}", ""),
        ("Cycle 2 pass %", f"={er}!H{t2}", ""),
        ("Cycle 2 executed % of planned", f"=IF(B5=0,0,B9/B5)", "Exit criterion: at least 90%"),
        ("Automated checks (Cycle 2)", f"{u2.get('tests', 0)} unit tests + {p2.get('assertions', 0)} Postman assertions",
         "Source: reports/cycle2_summary.json"),
        ("Statement coverage, services/", (cov.get("statement_percent") or 0) / 100,
         "Source: reports/cycle2_coverage.json (coverage.py)"),
        ("Branch coverage, services/", (cov.get("branch_percent") or 0) / 100, "Target 80%"),
        ("Defects found", f'=COUNTIF({dl}!M4:M{d_last},"Yes")', ""),
        ("Defects closed", f'=COUNTIF({dl}!L4:L{d_last},"Closed")', ""),
        ("Defects open", f'=COUNTIF({dl}!L4:L{d_last},"Open")', ""),
        ("Critical / Major / Minor",
         f'=COUNTIF({dl}!E4:E{d_last},"Critical")&" / "&COUNTIF({dl}!E4:E{d_last},"Major")&" / "&'
         f'COUNTIF({dl}!E4:E{d_last},"Minor")', ""),
        ("Seeded bugs planted", len(key), "Input: number of bugs in tools/make_buggy_build.py"),
        ("Defect detection percentage", "=IF(B21=0,0,B17/B21)", "found / planted"),
        ("Exit criteria met?",
         '=IF(AND(B13>=0.9,B19=0,B16>=0.8),"Yes","No")',
         "Executed >= 90%, no open defects, branch coverage >= 80%"),
        ("Recommendation", '=IF(B23="Yes","Release","Release with known issues")', "Edit if the team decides otherwise"),
    ]
    for i, r in enumerate(rows, start=3):
        for j, v in enumerate(r, start=1):
            ws.cell(row=i, column=j, value=v)
    style_header(ws, 3, 3)
    style_body(ws, 4, 2 + len(rows), 3, wrap_cols=(3,))
    for r in (12, 13, 15, 16, 22):
        ws.cell(row=r, column=2).number_format = "0.0%"
    for r in (14, 15, 16, 21):
        ws.cell(row=r, column=2).font = Font(name=FONT, size=10, color="0000FF")
    ws["B21"].fill = INPUT_FILL
    ws["B21"].comment = Comment("Input. Change if you plant a different number of bugs.", "UniReg")
    widths(ws, [34, 36, 60])

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    wb.save(OUT)
    print(f"Saved {OUT}")


if __name__ == "__main__":
    main()
