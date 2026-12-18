# Postman collection (black box API tests)

`UniReg.postman_collection.json` – 96 requests in 5 folders, 167 assertions. Every assertion name
starts with the test case ID it proves (for example `TC-REG-04: message`).

## Run in the Postman app
1. `python seed.py` (resets the data; needed before every run)
2. Start the app with a 2-second lock time so the lockout test does not wait 15 minutes:
   - cmd: `set UNIREG_LOCK_SECONDS=2` then `flask --app app run`
   - PowerShell: `$env:UNIREG_LOCK_SECONDS="2"` then `flask --app app run`
3. Postman → Import → `UniReg.postman_collection.json` (and `UniReg.postman_environment.json`)
4. Right-click the collection → Run collection → Run. Keep the order as it is.

## Run from the command line
`python run_all.py` does steps 1–4 automatically with Newman
(`npm install -g newman newman-reporter-htmlextra`) and saves `reports/cycle2_postman.html`.
