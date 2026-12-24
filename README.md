# NovaMart | Day 04 lab
Restore a retail sales feed after an interrupted load. Start with a fresh training database. Run commands inside this folder.
## Workflow
```mermaid
flowchart TD
A[Four CSV files] --> B[Profile and check columns]
B --> C[Validate orders]
C --> D[Rejected CSV and table]
C --> E[Join masters and calculate net sales]
E --> F[Insert unseen orders in MySQL]
F --> G[Reconcile and export SQL results]
B --> H[Run log and local summary]
G --> H
```
## Setup
Use Python 3.10+ and MySQL 8.0.16+. Create a virtual environment with python -m venv .venv and activate it. Install with python -m pip install -r requirements.txt. Input examples are included. sample.py regenerates them and overwrites sample edits.
Run schema.sql in MySQL Workbench once. Set the host and user in config.json. Use a local training account with schema permissions. Set MYSQL_PASSWORD in the terminal environment. In bash use read -s MYSQL_PASSWORD then export MYSQL_PASSWORD. Keep credentials out of Git and screenshots.
## Demo sequence
Run each command separately. The first and fifth failures are intentional.
```
python pipeline.py --mysql --interrupt
python pipeline.py --mysql
python pipeline.py --mysql
python pipeline.py --mysql --batch batch2
python pipeline.py --mysql --batch missing
python pipeline.py --mysql --batch clean
```
For practice only omit --mysql to use SQLite. The included practice_evidence came from SQLite. Capture your own MySQL runs. For the outage test stop only your own isolated test MySQL service, run the normal --mysql command, show runs/<run_id>/summary.json, restart the service and rerun. A connection failure can only be logged locally. Never stop a shared server.
## Expected results and testing
On an empty database start with 40 sales rows. Seven fail due to quantity, date, reference, duplicate, missing customer, discount or inactive product. Five inserts persist before interruption. Recovery inserts 28 and skips five. Replay skips 33. Batch two adds 20 and skips 19 with one inactive product. Expect 53 sales before clean. Missing discount fails before loading. Clean contains 39 new valid orders and should reach success.
Check quality.csv, rejected.csv, profile.json, processed.csv and summary.json per run. Each checkN.csv corresponds to line N of checks.sql. Checks 6, 7 and 11 must be empty except headers. The runner binds :run automatically. Check 10 shows pending valid rows per historical run. Rejected rows are counted separately on every attempt.
## Scope
Only sales count toward reconciliation. Preflight failures show zero counts when counts are unavailable. Any rejects within the configured 25% tolerance give partial_success. Higher rates fail the batch. Incremental mode always skips existing IDs and fails on net amount conflicts. Assumes immutable masters, first occurrence wins, ISO dates, two-decimal prices, sequential runs and small samples. One commit per sale makes interruption visible. No automatic retry or scheduler.
## Team demonstration
Spend one minute on the incident, two on input and rejects, two on MySQL and recovery, and two on verification. Capture actual terminal output, SQL totals, failed log and recovered run. Each person records their own changes, tools, test result, issue, fix and commit link. Do not claim practice evidence as your own MySQL execution.
