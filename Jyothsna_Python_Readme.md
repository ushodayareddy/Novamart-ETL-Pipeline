# Day 04 - Python Data Processing (A, B, C, K)

This add-on uses the exact four CSV source files and the existing extraction,
validation and transformation functions from the team's `pipeline.py`.
It does not modify the team files, connect to MySQL, or run the database loader.

## Run from the extracted shared project folder

1. Copy the contents of this add-on into that folder (next to pipeline.py).
2. Install Pandas if needed: `python -m pip install pandas`.
3. Execute `python run_processing.py`.
4. Execute `python test_processing.py`.
5. For the controlled missing-column test: `python run_processing.py --batch missing`.
   It is expected to exit with an error and retain partial profiling.
6. Optional: `python run_processing.py --batch clean` and
   `python run_processing.py --batch batch2`.

Each run creates a timestamped output folder under python_outputs. Keep the
files for the original sales_orders batch and capture your own screenshots
in Screenshots/Jyothsna. Keep the reference inputs unchanged. The shared
sample.py regenerates (and overwrites) the input CSV files; do not rerun it
unless you intend to regenerate them.

Expected original batch results: 40 sales source rows, 33 accepted, 7
rejected, 1 duplicate order ID, 1 row with missing mandatory data, 82.5%
valid, gross 5,974.00 and net 5,809.00. Each master has 40 rows. Batch2 has
39 valid and 1 rejected before database-level duplicate checks. Clean has
39 valid sales. The shared pipeline can flag more than one reason per row;
a count of reasons is therefore not the same as a count of rejected rows.

The test script checks the shared processing functions on the original
batches and extra in-memory edge cases. These are Python-only tests, not
evidence of MySQL loading or recovery. The shared reference assumes valid
masters, ISO dates and two-decimal monetary inputs. Do not change its
function signatures or data contract without coordinating with the team.
