# JMeter performance test (TR-16, TC-NFR-01)

Plan: `unireg_load.jmx` – 50 students (threads), ramp-up 10 s, 2 loops. Each student logs in
(student IDs from `students.csv`), registers 12 credit hours and opens the fee challan.
Pass criterion: average response time under 2 seconds and 0% errors.

## Run in the JMeter window (GUI)
1. `python seed.py` and start the app: `flask --app app run`
2. Open JMeter (`bin\jmeter.bat`), File → Open → `tests/jmeter/unireg_load.jmx`
3. Press the green Start button
4. Click **Summary Report** / **Aggregate Report** to see Average, 90% Line, Error % and Throughput

## Run from the command line (with an HTML dashboard)
```
jmeter -n -t tests/jmeter/unireg_load.jmx -l reports/jmeter/results.jtl -e -o reports/jmeter/dashboard
```
Open `reports/jmeter/dashboard/index.html`.

Last recorded run: 300 samples, average 23 ms, 90% line 64 ms, max 135 ms, 0.00% errors,
30.5 requests per second (see `reports/jmeter_summary.json`).
