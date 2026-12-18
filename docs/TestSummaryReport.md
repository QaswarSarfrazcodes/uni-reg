# UniReg – Test Summary Report and Lessons Learned (Phase 5)

Numbers below come from the real runs saved in `reports/`. If you rerun on your own laptop, update them from `reports/cycle1_summary.json`, `reports/cycle2_summary.json`, `reports/jmeter_summary.json` and `docs/TestCases.xlsx` (Summary sheet).

## 1. Test Summary Report

| Item | Value |
| --- | --- |
| Project / builds tested | UniReg v1.0 (Cycle 1, 10 seeded bugs) and v1.1 (Cycle 2, fixed) |
| Test cases planned | 72 (58 black box, 14 white box) |
| Cycle 1 executed / passed / failed | 70 / 54 / 16 (2 non-functional cases not run on v1.0) |
| Cycle 2 executed / passed / failed | 71 / 71 / 0 (TC-NFR-02 Firefox check still to do) |
| Unit / white box tests (pytest) | Cycle 1: 92 of 105 passed · Cycle 2: 105 of 105 passed |
| Postman API tests (96 requests) | Cycle 1: 144 of 167 assertions passed · Cycle 2: 167 of 167 passed |
| Statement / branch coverage on `services/` | 98.7% / 93.2% (target 80%) |
| Defects found / fixed / open | 10 / 10 / 0 |
| Defects by severity | Critical 2, Major 6, Minor 2 |
| Defect detection percentage | 10 seeded bugs found ÷ 10 planted × 100 = **100%** |
| Performance (TR-16, JMeter) | 50 users, 300 samples, average 23 ms, 90% line 64 ms, 0.00% errors (pass) |
| Exit criteria met? | Yes: 98.6% executed, no open defects, branch coverage 93.2% |
| Recommendation | **Release** v1.1, after the Firefox check (TC-NFR-02) |

### Defects (from the Defect Log sheet)

| Bug ID | Title | Found by | Severity | Status |
| --- | --- | --- | --- | --- |
| BUG-01 | 21 credit hours rejected (off-by-one) | TC-REG-03 | Major | Closed |
| BUG-02 | Marks 85 graded B+ instead of A | TC-GPA-06, TC-ADM-03 | Major | Closed |
| BUG-03 | Discount exceeds 60% cap (Rs 42,800 instead of 48,200) | TC-FEE-02, TC-FEE-04, TC-WB-06 | Critical | Closed |
| BUG-04 | GPA crashes for a student with no results | TC-WB-08 | Major | Closed |
| BUG-05 | Account lock never lifted | TC-AUTH-10, TC-AUTH-11 | Major | Closed |
| BUG-06 | /register opens without login | TC-SEC-02 | Critical | Closed |
| BUG-07 | Clash message just says "Error" | TC-REG-10, TC-NFR-03 | Minor | Closed |
| BUG-08 | 17-character password accepted | TC-AUTH-07 | Minor | Closed |
| BUG-09 | CGPA exactly 2.00 treated as probation | TC-REG-05, TC-REG-06 | Major | Closed |
| BUG-10 | Registration blocked on late day 7 | TC-FEE-10 | Major | Closed |

Points for the viva:

* BUG-09 (CGPA 2.00) and BUG-10 (day 7) were caught **only** by boundary value tests.
* BUG-03 (discount cap) was caught by decision table rule R1 in Postman and by basis path TC-WB-06 in the unit tests.
* BUG-04 (empty GPA list) was caught by the white box path test and by the Postman request for the new student (HTTP 500).
* BUG-06 was caught by the Postman security request: `/register` returned 500 instead of a redirect to `/login`.

## 2. Archived artifacts

| Folder | Contents |
| --- | --- |
| `docs/` | Project report (Word), test plan, TestCases.xlsx (RTM, cases, execution, defects, summary), this report, screenshots |
| `tests/` | unit (pytest), postman (collection + environment), jmeter (plan + students.csv) |
| `reports/` | pytest HTML and Postman (Newman) HTML reports for both cycles, coverage HTML, JMeter summary |
| `build/` (created by the seeding tool) | build v1.0 with seeded bugs and the answer key |

## 3. Lessons learned

| Area | What went well | What to improve |
| --- | --- | --- |
| Requirements | Numeric rules made BVA and decision tables easy | "Fast" and "user friendly" had to be rewritten as TR-16 and TR-19; agree measurable criteria on day 1 |
| Design | Boundary tests found BUG-09 and BUG-10 that normal values missed | Design white box cases before coding, not after |
| Postman | Naming every assertion with its TC ID filled the execution report automatically | Running the collection twice without reseeding left the lockout student locked; always run `seed.py` first |
| JMeter | Summary and Aggregate Reports gave clear pass/fail numbers | A typo in students.csv (FA23 instead of FA25) caused 16% errors until fixed; check test data files first |
| Team | Shared repo kept all artifacts together | Defect reports need exact steps; the sheet now takes them from the test case |

## 4. Recommendations

1. Write test cases alongside requirements (shift-left) and review them with the developer.
2. Keep business logic in pure functions (`services/`) so it is easy to unit test and measure.
3. Run the unit tests and the Postman collection in CI from the first commit.
4. Add UI automation (for example Selenium) in a later version to test the web pages themselves.
5. Extend performance testing to 200+ users and add a stress test.
