# UniReg – Student Course Registration and Result Portal

Software Testing project (BSSE-7, NUML Islamabad). A small Flask web app plus a full STLC test suite:

* **White box:** unit tests with pytest and coverage.py (basis path, branch and statement coverage)
* **Black box:** Postman collection for the API (EP, BVA, decision table, state transition, security)
* **Performance:** JMeter load test with 50 users
* Defect seeding (10 planted bugs), two test cycles and generated test documents

**Start here:** [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) (step-by-step guide in easy Roman Urdu).

## Quick start (Windows)

```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python seed.py
flask --app app run            :: open http://127.0.0.1:5000  (FA23-BSE-001 / Pass1234)
```

Run the tests and build reports:

```bat
python run_all.py                       :: Cycle 2: unit tests + Postman collection (Newman)
python tools/make_buggy_build.py --run  :: Cycle 1 on build v1.0 with 10 seeded bugs
python tools/build_test_sheet.py        :: refresh docs/TestCases.xlsx from the results
```

Postman in the app: see `tests/postman/README.md`. JMeter: see `tests/jmeter/README.md`.

## Results from the last run

| | Cycle 1 (v1.0, seeded bugs) | Cycle 2 (v1.1, fixed) |
| --- | --- | --- |
| Unit tests (pytest) | 92 / 105 passed | 105 / 105 passed |
| Postman assertions (96 requests) | 144 / 167 passed | 167 / 167 passed |
| Test cases (72) | 54 passed, 16 failed | 71 passed (1 manual not run) |
| Coverage on services/ (statement / branch) | 96.6% / 90.3% | 98.7% / 93.2% |
| JMeter (50 users) | – | 300 samples, average 23 ms, 0% errors |
| Defects | 10 found | 10 closed |

## Documents

* `docs/UniReg_Software_Testing_Project_Report.docx` – full project report with screenshots
* `docs/TestPlan.md` – Phase 2 test plan
* `docs/TestCases.xlsx` – RTM, 72 test cases, execution report, defect log, summary
* `docs/TestSummaryReport.md` – Phase 5 summary, lessons learned, recommendations
* `docs/screenshots/` – every screenshot used in the report
* `reports/` – pytest and Postman HTML reports, coverage HTML, JMeter result summary
