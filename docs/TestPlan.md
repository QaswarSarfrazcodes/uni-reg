# UniReg – Test Plan (IEEE 829 style) · UNIREG-TP-001 v1.2

## 1. Objectives
* Verify all 10 business rules (BR-01 to BR-10) through 20 testing requirements (TR-01 to TR-20).
* Find and log defects before release (two cycles: v1.0 and v1.1).
* Reach at least 80% statement and branch coverage on `services/`.
* Show both black box and white box techniques with evidence.

## 2. Scope

| In scope | Out of scope |
| --- | --- |
| Authentication, registration, fee, GPA, admin | Real payment gateway (challan only) |
| Functional, security (injection, session), basic performance | Load beyond 50 users, penetration testing |
| Chrome and Firefox on Windows (manual check) | Mobile browsers, Safari |
| Unit (white box), API (black box), performance levels | User acceptance by real students |

## 3. Test approach

| Level | Type | Technique | Tool | Location |
| --- | --- | --- | --- | --- |
| Unit | White box | Statement, branch, basis path; V(G) | pytest, coverage.py | `tests/unit/` |
| API / system | Black box | EP, BVA, decision table, state transition, use case, security | Postman (run with Newman) | `tests/postman/` |
| Non-functional | Performance | Load test, 50 users | Apache JMeter | `tests/jmeter/` |
| Non-functional | Compatibility, usability | Manual check in Chrome and Firefox; message review | Browser | – |
| Regression | Automated | Unit + Postman after every fix | run_all.py, GitHub Actions | `.github/workflows/` |

## 4. Environment
Windows 10/11, Python 3.12, Chrome and Firefox (latest), Postman, Apache JMeter 5.6 (Java). Flask app on `http://127.0.0.1:5000`, SQLite database reset by `seed.py` before every run.

## 5. Test data
`seed.py`: students FA23-BSE-001 to 006 and FA25-BSE-007 (new student), all with password `Pass1234`; 15 courses including SE-301 (50/50 full), HCI-201 (49/50), SE-220 (clashes with SE-201), LAB-101 (2 CH), SEM-100 (1 CH). Admin: `admin` / `Admin1234`. JMeter reads student IDs from `tests/jmeter/students.csv`.

## 6. Entry criteria
Requirements baselined; build runs locally; test data seeded; test cases reviewed by a second member.

## 7. Exit criteria
100% of High and 90% of all test cases executed; no open Critical defect; at most 2 open Major defects with workarounds; branch coverage at least 80% on `services/`.

## 8. Suspension and resumption
Suspend if login is broken (blocks most tests) or the environment is down for more than 4 hours. Resume when TC-AUTH-01 and TC-REG-02 pass.

## 9. Deliverables
This plan, RTM, test case sheet, test data (`seed.py`), unit tests, Postman collection, JMeter plan, execution reports, defect log, coverage report, test summary report, lessons learned.

## 10. Risks

| Risk | Probability | Impact | Mitigation |
| --- | --- | --- | --- |
| App not finished in time | Medium | High | Services built first; unit tests start before the UI |
| Test data changes between runs (e.g. locked account) | High | Medium | Run `seed.py` before every run |
| Member unavailable | Low | High | All artifacts in one repo; backup owner per module |
| Lockout test needs 15 minutes | High | Low | Lock time is configurable (2 s in test mode) |
| Live demo fails (no internet) | Medium | High | App runs fully offline (no CDN); screenshots in slides |
| Scope creep | Medium | Medium | Feature freeze; extra ideas go to Recommendations |

## 11. Roles
See IMPLEMENTATION_PLAN.md, section "Team roles".
