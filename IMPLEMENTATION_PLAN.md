# UniReg – Implementation Plan (Asaan Roman Urdu mein)

> Software Testing Project · BSSE-7 · NUML Islamabad
> Team: Syeda Sara Amjad, Qaswar, Asad Ali, M. Abubakar
> Presentation + viva: **18 December 2026**

---

## 0. Yeh project hai kya? (2 minute mein)

Project ke **2 hisse** hain:

1. **UniReg app**: ek chhoti website (Python Flask). Student login karta hai, courses register karta hai, fee challan dekhta hai aur result/GPA dekhta hai. Yeh **"system under test"** hai, yani woh cheez jise hum test kar rahe hain.
2. **Testing**: is app ko STLC ke 5 phases se guzarna:
   Requirement Analysis → Test Planning → Test Case Design → Test Execution → Test Closure.

**Tools (sirf 3, jo class mein parhe):**

| Kaam | Tool |
| --- | --- |
| White box testing (code ke andar) | **pytest + coverage.py** |
| Black box testing (API, bahar se) | **Postman** |
| Performance testing (50 users) | **JMeter** |

**Simple misaal:** App ek car hai. Black box = car chala ke dekhna (brake lagti hai? AC chalta hai?). White box = bonnet khol ke engine ki har wire check karna. Performance = 50 log ek saath car mein baith jayein to bhi chalti hai?

---

## 1. Ready files

| Cheez | File / folder | Phase |
| --- | --- | --- |
| UniReg web app | `app.py`, `services/`, `templates/`, `static/` | System under test |
| Test data (7 students, 15 courses) | `seed.py` | Phase 3 |
| Business logic (white box target) | `services/auth.py`, `registration.py`, `fee.py`, `grading.py` | Phase 3 |
| White box / unit tests (105) | `tests/unit/` | Phase 3 |
| **Postman collection** (96 requests, 167 assertions) | `tests/postman/` | Phase 3 |
| **JMeter plan** (50 users) + students.csv | `tests/jmeter/` | Phase 3 |
| Ek command se tests + reports | `run_all.py` | Phase 4 |
| Defect seeding (10 bugs wala build v1.0) | `tools/make_buggy_build.py` | Phase 4 |
| Test case sheet (RTM, 72 cases, execution, defect log, summary) | `docs/TestCases.xlsx` | Phase 1, 3, 4, 5 |
| **Project report (Word, screenshots ke saath)** | `docs/UniReg_Software_Testing_Project_Report.docx` | Sab phases |
| Test Plan / Summary report | `docs/TestPlan.md`, `docs/TestSummaryReport.md` | Phase 2, 5 |
| Saare screenshots | `docs/screenshots/` | Evidence |

### Asli results

| Cheez | Cycle 1 (v1.0, 10 bugs daale) | Cycle 2 (v1.1, fixed) |
| --- | --- | --- |
| Unit tests (pytest) | 105 mein se **92 pass, 13 fail** | **105 / 105 pass** |
| Postman (96 requests) | 167 assertions mein se **144 pass, 23 fail** | **167 / 167 pass** |
| Test cases (72) | 70 execute, 54 pass, 16 fail | 71 execute, 71 pass |
| Coverage (`services/`) | 96.6% statements, 90.3% branches | **98.7%**, **93.2%** |
| JMeter (50 users) | – | 300 samples, average **23 ms**, **0% errors** |
| Defects | 10 mile | 10 closed |

**Defect detection percentage = 10 ÷ 10 × 100 = 100%.**

---

## 2. Laptop par setup (Windows)

### 2.1 Install (ek dafa)
1. **Python 3.12**: install ke waqt **"Add Python to PATH"** zaroor tick karo.
2. **Postman** desktop app (postman.com).
3. **JMeter**: jmeter.apache.org se zip, extract karo. Is ke liye **Java** (JDK 17 ya naya) chahiye.
4. (Optional) **Node.js**: sirf agar Postman collection command line (Newman) se chalani hai.

### 2.2 Project setup
`unireg` folder mein cmd kholo:
```bat
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

### 2.3 Website chalao
```bat
python seed.py
flask --app app run
```
Browser: **http://127.0.0.1:5000**

| Login | ID | Password |
| --- | --- | --- |
| Normal student | FA23-BSE-001 | Pass1234 |
| Prerequisite fail (PF = F) | FA23-BSE-002 | Pass1234 |
| Probation (max 15 CH) | FA23-BSE-003 | Pass1234 |
| 60% discount cap | FA23-BSE-004 | Pass1234 |
| Sibling discount | FA23-BSE-005 | Pass1234 |
| Lockout test | FA23-BSE-006 | Pass1234 |
| Naya student (koi result nahi) | FA25-BSE-007 | Pass1234 |
| Admin (`/admin/login`) | admin | Admin1234 |

Band karne ke liye **Ctrl + C**.

### 2.4 White box tests (pytest)
```bat
pytest tests/unit -v --cov=services --cov-branch
```
Coverage report dekhna ho to: `python run_all.py` chalao, phir `reports/coverage/index.html` kholo.

### 2.5 Postman (black box) – live demo ka sab se acha hissa
1. `python seed.py` (har run se pehle zaroori, warna lockout student locked reh jata hai)
2. App ko 2 second lock time ke saath chalao, taake lockout test 15 minute na ruke:
   ```bat
   set UNIREG_LOCK_SECONDS=2
   flask --app app run
   ```
3. Postman → **Import** → `tests/postman/UniReg.postman_collection.json`
4. Collection par right-click → **Run collection** → **Run**. Order mat badlo.
5. 96 requests chalengi, sab green. Kisi request ko kholo to **Tests** tab mein assertions dikhengi (jaise `TC-FEE-02: total = 48200`).

### 2.6 JMeter (performance)
1. Website chal rahi ho (`flask --app app run`).
2. JMeter kholo (`bin\jmeter.bat`) → File → Open → `tests/jmeter/unireg_load.jmx`
3. Green **Start** button dabao.
4. **Summary Report** aur **Aggregate Report** par click karo: Average, 90% Line, Error %, Throughput.
5. Pass ki shart: average 2 second se kam aur 0% errors. Humara result: average 23 ms, 0% errors.

### 2.7 Sab kuch ek command se + Cycle 1 / Excel
```bat
python tools/make_buggy_build.py --run
python run_all.py
python tools/build_test_sheet.py
```
Pehli line: 10 bugs wala build v1.0 aur us par tests (Cycle 1). Doosri: fixed code (Cycle 2). Teesri: Excel sheet asli results se. `run_all.py` Postman collection bhi chalata hai agar Newman install ho (`npm install -g newman newman-reporter-htmlextra`); warna Postman app mein chala lo.

---

## 3. Har phase asaan zabaan mein

### Phase 1 – Requirement Analysis
10 business rules (BR-01 se BR-10) se 20 testing requirements (TR-01 se TR-20): 15 functional, 5 non-functional, aur un ka **RTM**.
**Viva point:** "Fast" aur "user friendly" testable nahi the. Inhein measurable banaya: "50 users par average 2 second se kam" (TR-16, JMeter) aur "har rejection par specific message" (TR-19).
**File:** `docs/TestCases.xlsx` → sheet **RTM**.

### Phase 2 – Test Planning
Scope, tools (pytest, Postman, JMeter), environment, risks, schedule, entry/exit criteria.
**Exit criteria:** 90% cases execute, koi Critical bug open nahi, branch coverage 80%+. Humara: 98.6% executed, 0 open, 93.2% branch.

### Phase 3 – Test Case Design

| Technique | Kis rule par | Misaal | Kahan test hua |
| --- | --- | --- | --- |
| **Equivalence Partitioning** | BR-01, BR-06 | Valid ID vs galat format; marks 0–100 valid, -1/101/"abc" invalid | pytest + Postman |
| **Boundary Value Analysis** | BR-03, BR-06, BR-10 | 11/12/21/22 credit hours; marks 49/50, 84/85; late day 7/8 | pytest + Postman |
| **Decision Table** | BR-09 | 3 conditions → 2³ = 8 rules (R1–R8) | pytest + Postman |
| **State Transition** | BR-02 | 0 → 1 → 2 failures → Locked → unlock | pytest + Postman (folder 5) |
| **Basis path (white box)** | `calculate_fee()` | 6 decisions → V(G) = 7 → 7 paths | pytest |
| **Branch / statement coverage** | `services/` | 98.7% / 93.2% | pytest + coverage.py |
| **Load test** | TR-16 | 50 users, average < 2 s | JMeter |

Har test ke saath test case ID likhi hai: pytest mein `@pytest.mark.tc("TC-REG-01")`, Postman mein assertion ka naam `TC-REG-01: ...`. Is se har run ke baad Excel khud bhar jata hai.

### Phase 4 – Execution + Defects
1. `make_buggy_build.py` ne **10 bugs** daale (build v1.0). Yeh **defect seeding** hai.
2. **Cycle 1:** 13 unit tests aur 23 Postman assertions fail → 16 test cases fail → 10 defects log.
3. Fixed code (v1.1) par **Cycle 2** → sab pass → defects "Closed".

**Defect life cycle:** New → Assigned → Fixed → Retested → Closed.
**Severity vs priority:** severity = nuqsan kitna; priority = fix kitni jaldi.

### Phase 5 – Closure
Summary report, artifacts archive, lessons learned, recommendations. Exit criteria met → **Release**.

---

## 4. Code samjho (viva)

```
unireg/
  app.py            Flask routes (pages + JSON API) – services/ ko call karta hai
  seed.py           database reset + test data
  run_all.py        unit tests + Postman (Newman) ek command se
  services/         business logic = white box target
  templates/ static/ HTML + CSS (internet ke baghair chalta hai)
  tests/
    unit/           pytest white box tests
    postman/        Postman collection + environment
    jmeter/         JMeter plan + students.csv
  tools/            defect seeding, Excel builder, test case catalog
  docs/             report, test plan, Excel, screenshots
  reports/          HTML reports, coverage
```

**`calculate_fee()` ki cyclomatic complexity:** 6 decisions (D1 late > 7, D2 merit, D3 need, D4 sibling, D5 cap > 60%, D6 late fine) → **V(G) = 6 + 1 = 7** → 7 paths (TC-WB-01 se 07).

**Lockout ko 15 minute ruke baghair kaise test kiya?** Unit test mein time parameter (`now`) pass karte hain. Postman ke liye app `UNIREG_LOCK_SECONDS=2` se chalti hai aur request 2.5 second ruk kar bhejte hain.

**SQL injection kaise roka?** Har query parameterised hai (`WHERE id = ?`), aur ID ka format check `' OR '1'='1` ko pehle hi reject karta hai. Postman request TC-AUTH-12 yeh check karti hai.

---

## 5. Presentation (slides) mein kya badla
Updated slides mein Selenium hata diya hai aur yeh slides add ki hain: execution results (Cycle 1 vs 2), Postman screenshot, JMeter screenshot, coverage, defect log, closure. Tools table ab: pytest, coverage.py, Postman, JMeter, GitHub, Excel.

---

## 6. Team roles (suggestion)

| Member | Role | Present karega |
| --- | --- | --- |
| Syeda Sara Amjad | Test Lead / Analyst | Intro + Phase 1 (business rules, TRs, RTM) |
| Asad Ali | Test Planner + black box designer | Phase 2 + EP, BVA, decision table, state transition |
| Qaswar | White box + tools | V(G) = 7, coverage, **Postman live run**, JMeter result |
| M. Abubakar | Developer + defect manager | Phase 4 + 5: execution, defect log, closure |

### 20-minute plan

| Time | Kaun | Kya |
| --- | --- | --- |
| 0:00–2:00 | Sara | Project intro, modules |
| 2:00–4:30 | Sara | Requirement analysis, 20 TRs |
| 4:30–7:00 | Asad | Test plan, tools, risks |
| 7:00–10:30 | Asad | Black box techniques + test data |
| 10:30–13:30 | Qaswar | White box (V(G) = 7, coverage) + Postman live run + JMeter |
| 13:30–16:30 | Abubakar | Execution results, defect log |
| 16:30–19:00 | Abubakar + Sara | Closure, lessons learned |
| 19:00–20:00 | Sab | Questions |

---

## 7. Agar kuch na chale

| Masla | Hal |
| --- | --- |
| `python` not recognized | Python dobara install, "Add to PATH" tick |
| PowerShell mein `activate` error | cmd use karo |
| "Account locked" | `python seed.py` |
| Postman mein lockout requests fail | App `set UNIREG_LOCK_SECONDS=2` ke saath chalao aur `seed.py` pehle |
| JMeter nahi khulta | Java install karo (`java -version` check) |
| Port 5000 busy | `flask --app app run --port 5001` aur Postman/JMeter mein port badlo |

---

## 8. Viva ke sawal

| Sawal | Jawab |
| --- | --- |
| Black box mein kya use kiya? | EP, BVA, decision table, state transition, security; tool: **Postman** (96 requests) |
| White box mein kya use kiya? | Basis path (V(G) = 7), branch, statement coverage; tool: **pytest + coverage.py** |
| Performance kaise test ki? | **JMeter**: 50 threads, ramp-up 10 s, 2 loops; average 23 ms, 0% errors |
| 15 nahi, 11/12/21/22 kyun? | BVA: bugs boundary par hote hain. BUG-01 (21 reject) aur BUG-10 (day 7) boundary ne pakre |
| Decision table mein kitne rules? | 3 conditions → 2³ = 8 |
| 100% coverage = koi bug nahi? | Nahi. Missing requirement ya ghalat expected value phir bhi miss ho sakti hai |
| Postman mein assertion kya hai? | Test script jo check karti hai, jaise `pm.response.to.have.status(400)` aur message |
| JMeter mein 90% Line kya hai? | 90% requests is time se kam mein complete hui (humara 64 ms) |
| Throughput kya hai? | Har second kitni requests handle hui (humara 30.5/sec) |
| Defect seeding aur DDP? | 10 bugs jaan bujh ke daale, 10 pakre → 100% |
| Regression testing? | Fix ke baad saare tests dobara chalana (Cycle 2) |

---

## 9. Final checklist

- [ ] `python run_all.py` laptop par green
- [ ] Postman collection laptop par ek dafa chala li (seed + `UNIREG_LOCK_SECONDS=2`)
- [ ] JMeter plan khol ke ek dafa Start kiya
- [ ] Updated slides aur Word report check kar liye
- [ ] (Optional) Chrome aur Firefox dono mein site khol ke TC-NFR-02 Excel mein Pass likh do
