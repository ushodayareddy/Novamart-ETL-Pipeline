# Individual Contribution Report — Day 04

**Name:** Gunda Jyothsna Sree  
**Role:** Python Data Processing Engineer  
**Project:** NovaMart — Automated ETL Pipeline Development and Troubleshooting  
**Date:** 24 December 2026  
**Technologies:** Python, Pandas, CSV, JSON, GitHub  
**Assigned work orders:** A (Extract and Profile), B (Validate and Quarantine), C (Transform and Standardise), K (Data Quality Scorecard)

## 1. Objective and individual scope

My responsibility was to prepare reliable sales data for the NovaMart ETL pipeline: profile the four source files, identify data-quality exceptions, validate business rules, separate rejected records, transform valid data and produce a data-quality scorecard.

To maintain compatibility with the team, I used the common datasets, `sample.py`, configuration and existing processing functions supplied in the reference implementation. I developed an additional standalone processing runner and a targeted validation test script around those functions. I verified their execution on my Windows laptop and uploaded my generated outputs and execution screenshots to my individual GitHub branch. I did not alter the shared input CSVs, the team's database schema, or the main automation logic.

## 2. Source data (work order A)

| Source file | Records | Purpose |
|---|---:|---|
| customers.csv | 40 | Customer reference data |
| products.csv | 40 | Product reference data and active status |
| stores.csv | 40 | Store reference data and region |
| sales_orders.csv | 40 | Raw sales transactions, including intentional data defects |
| **Total** | **160** | **40 sales rows and 120 master rows** |

The shared sample generator provides reproducible datasets. I retained the supplied input files so that my results could be compared directly with the other team members' results.

The extraction stage uses Pandas to read each CSV, normalise column names, trim whitespace, check mandatory columns and profile row counts, column names, data types, null counts, identical-row duplicates and sample records. The profiling results are saved to `profile.json`. The separate sales validation detects duplicate order IDs even if other fields differ.

## 3. Additional Python implementation

| File | Individual contribution |
|---|---|
| [run_processing.py](../../run_processing.py) | Runs the shared extraction, validation and transformation functions independently of the database; prints the source profile, rejection reasons, quality scorecard, totals and a transformation sample; checks row reconciliation, uniqueness, positive quantities, non-negative net sales and join cardinality. |
| [test_processing.py](../../test_processing.py) | Runs automated assertions on the original, second and clean batches, verifies expected quality counts and sales totals, detects a missing required column and injects extra invalid values in memory without modifying shared input files. |
| [Jyothsna_Python_Readme.md](../../Jyothsna_Python_Readme.md) | Documents how to execute the module, expected results, controlled failure test and integration boundaries. |

The additional runner uses the existing `extract_data()`, `validate_data()` and `transform_data()` functions in the shared pipeline. It creates a timestamped output directory for each execution, preserving earlier run evidence. If extraction or validation raises an exception, it reports a controlled failure, retains available profiling evidence and exits with a non-zero status. It does not open a MySQL connection or perform database loads.

### Processing workflow

CSV source files → extraction and profiling → validation → valid/rejected split → reference enrichment and sales calculation → CSV/JSON reporting → reconciliation checks.

## 4. Business-rule validation (work order B)

The validation stage checks mandatory values, uniqueness of order IDs, customer/product/store references, inactive products, valid ISO dates, positive whole-number quantities, positive unit prices and non-negative discounts that do not exceed the gross amount. Rejection reasons are retained for auditing rather than silently dropping invalid records.

### Rejected rows from the original sales batch

| Order ID | Rejection reason |
|---|---|
| O1 | Invalid quantity; discount cannot be validated against a valid gross amount |
| O2 | Invalid order date |
| O3 | Unknown product ID |
| O5 (second occurrence) | Duplicate order ID |
| O6 | Discount exceeds gross amount |
| O7 | Missing customer ID and unmatched customer reference |
| O40 | Inactive product |

Seven rows were rejected. Some rows trigger multiple rules; the number of individual reasons is not the number of rejected rows. The shared duplicate rule keeps the first occurrence of an order ID and rejects subsequent occurrences.

## 5. Data transformation (work order C)

The valid sales data is standardised by trimming and normalising text, converting dates to the expected format, converting numeric fields and casting valid quantities to integers. Customer, product and store information is joined using their reference IDs. The shared implementation checks many-to-one joins; my runner verifies that the joins do not increase or decrease the accepted row count.

Calculations:

- Gross amount = quantity × unit price
- Net sales = gross amount − discount

For example, valid order O8 has quantity 1, unit price 58 and discount 5. Its gross amount is 58 and its net sales are 53.

## 6. Data quality scorecard and reconciliation (work order K)

| Metric | Original sales batch |
|---|---:|
| Total sales input rows | 40 |
| Valid sales rows | 33 |
| Rejected sales rows | 7 |
| Duplicate order-ID rows | 1 |
| Rows with missing mandatory data | 1 |
| Valid percentage | 82.5% |
| Gross amount of valid sales | 5,974.00 |
| Net sales of valid sales | 5,809.00 |

Reconciliation: 40 = 33 + 7. Data quality percentage = (33 / 40) × 100 = 82.5%. The accepted rows contain unique order IDs and retain their row count after enrichment.

The [Python execution outputs](../../python_outputs/) contain timestamped output directories. Successful runs produce:

- `processed.csv`: validated, enriched sales and calculated amounts.
- `rejected.csv`: original rejected sales and their rejection reasons.
- `quality.csv`: counts, duplicate and missing-value metrics, and valid percentage.
- `profile.json`: source-file profiling information.

## 7. Testing and troubleshooting

I executed the Python runner and automated validation tests locally. The test script reported all 13 checks as passed.

| Test / incident | Observed result |
|---|---|
| Original sales batch | 40 source rows, 33 valid, 7 rejected |
| Baseline quality metrics and sales totals | Passed; matches expected figures |
| Second batch | 40 source rows, 39 valid, 1 rejected |
| Clean batch | 39 source rows, 39 valid, 0 rejected; 100% valid |
| Missing discount column | Controlled failure; no processed sales generated for this run |
| Unknown store ID | Rejected |
| Unknown customer ID | Rejected |
| Unknown product ID | Rejected |
| Fractional quantity | Rejected |
| Zero quantity | Rejected |
| Zero unit price | Rejected |
| Negative discount | Rejected |
| Invalid calendar date | Rejected |

The intentionally malformed `missing.csv` file lacks the required discount column. The runner stopped with the message `CONTROLLED FAILURE: missing: empty or missing ['discount']` and retained the partial profiling output. I then ran a separate valid clean batch to confirm that processing continued to work with correct inputs.

The clean batch yielded gross amount 6,950.00 and net sales 6,755.00. The second batch had a pre-load valid rate of 97.5%. Its accepted count is not the number of new records inserted into MySQL; existing order IDs must be checked by the database-loading stage.

## 8. Reproduction and execution evidence

From the project root, run the following commands with Pandas installed:

```cmd
python -m pip install pandas
python run_processing.py
python test_processing.py
python run_processing.py --batch missing
python run_processing.py --batch clean
python run_processing.py --batch batch2
```

The missing-column command is an intentional negative test and should report a controlled failure. Successful and failed processing runs are kept separately under `python_outputs/`.

My [execution screenshots](../../Screenshots/Jyothsna/) show the actual Python processing, automated tests, missing-column incident, clean-batch result and generated files. The screenshots and outputs were submitted through my individual branch, not directly to main.

## 9. Team handoff and individual responsibility

The validated input and processing outputs are available on my individual branch for the team handoff and integration. Shreya's assigned responsibility is MySQL schema creation, connectivity, database-level loading, incremental loading, duplicate prevention, SQL analysis and post-load verification. Ushodaya's assigned responsibility is pipeline orchestration, run logging, failure recovery, monitoring and final integration.

The additional scripts are deliberately database-independent. My work verifies source-to-processed reconciliation; MySQL load counts, database outage and restart, partial-load recovery and warehouse reconciliation must be verified by the relevant team members in the integrated pipeline demonstration.

## 10. GitHub contribution and learning

**Repository:** [Novamart-ETL-Pipeline](https://github.com/ushodayareddy/Novamart-ETL-Pipeline)  
**Individual branch:** [jyothsna-python-module](https://github.com/ushodayareddy/Novamart-ETL-Pipeline/tree/jyothsna-python-module)  
**Implementation commit:** `37d4142` — Add Python data processing and validation tests.

Through this work, I gained practical experience in Pandas data profiling, rule-based validation, exception handling, reference-data joins, reproducible testing, sales reconciliation, data-quality reporting and collaborative development through GitHub branches. My technical processing tasks are complete and ready for final pull-request review and team integration.

**Status:** Individual technical implementation and local Python testing completed; repository merge is subject to the team leader's final review.
