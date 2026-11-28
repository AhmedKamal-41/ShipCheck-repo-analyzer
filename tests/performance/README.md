# Performance Tests

## Running locally

Install k6 with `brew install k6` on macOS or follow the [k6 installation guide](https://grafana.com/docs/k6/latest/set-up/install-k6/) for Linux and Windows.

Start the backend and run these commands from `tests/performance`. For the report test, replace `your-report-id` with the UUID of a completed report in your database.

```bash
k6 run health-check.js
REPORT_ID=your-report-id k6 run report-endpoint.js
```

Both scripts default to `http://localhost:8000`. To target a different local address, set `BASE_URL` when running either script.

```bash
BASE_URL=http://127.0.0.1:8080 k6 run health-check.js
```

## Load and thresholds

Each script runs for 40 seconds and ramps up to 10 virtual users. The 95th-percentile response time must stay below 500 ms for health and 1,000 ms for reports. Both scripts require an HTTP error rate below 1% and all response correctness checks to pass.

## CI

CI runs both scripts on pushes to `main` or `master` and on pull requests targeting either branch. The job starts a local backend with a disposable PostgreSQL 16 database, applies the migrations, and seeds the [completed-report fixture](../../frontend/tests/fixtures/report/done.json). The report test receives that fixture’s UUID as `REPORT_ID`.
