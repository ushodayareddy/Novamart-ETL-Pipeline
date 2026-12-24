import json
from pathlib import Path
from datetime import datetime
import pandas as pd


# Define input and output folders
RUNS_FOLDER = Path("runs")
OUTPUT_FOLDER = Path("monitoring_reports")

OUTPUT_FOLDER.mkdir(exist_ok=True)


# Read all pipeline execution logs
def read_pipeline_logs():
    records = []

    for file in RUNS_FOLDER.glob("*/summary.json"):
        try:
            with open(file, "r", encoding="utf-8") as f:
                data = json.load(f)
                records.append(data)

        except (OSError, json.JSONDecodeError) as error:
            print(f"Unable to read {file}: {error}")

    return pd.DataFrame(records)


# Generate monitoring report
def generate_monitoring_report():

    df = read_pipeline_logs()

    if df.empty:
        print("No pipeline execution logs found.")
        return

    df = df.sort_values("started").reset_index(drop=True)

    total_runs = len(df)
    successful = (df["status"] == "success").sum()
    failed = (df["status"] == "failed").sum()
    partial = (df["status"] == "partial_success").sum()

    total_inserted = df["inserted"].sum()
    total_rejected = df["rejected_rows"].sum()
    total_skipped = df["skipped"].sum()

    total_duration = df["seconds"].sum()
    average_duration = df["seconds"].mean()

    # Identify failures and subsequent recovery
    failures = df[df["status"] == "failed"].copy()

    def recovery_status(row):
        later_runs = df[
            (df["batch"] == row["batch"])
            & (df["started"] > row["started"])
            & (df["status"].isin(["success", "partial_success"]))
        ]

        if later_runs.empty:
            return "No successful retry recorded"

        return "Recovered on later run"

    failures["recovery_status"] = [
        recovery_status(row)
        for _, row in failures.iterrows()
    ]

    # Display monitoring dashboard
    print("\n" + "=" * 55)
    print("       NOVAMART ETL MONITORING REPORT")
    print("=" * 55)

    print("Generated:", datetime.now().strftime("%d-%m-%Y %H:%M:%S"))

    print("\nPIPELINE EXECUTION SUMMARY")
    print("-" * 55)

    print("Total Executions       :", total_runs)
    print("Successful Runs        :", successful)
    print("Failed Runs            :", failed)
    print("Partial Success Runs   :", partial)

    print("\nRECORD PROCESSING SUMMARY")
    print("-" * 55)

    print("Total Inserted Records :", total_inserted)
    print("Rejections Across Runs :", total_rejected)
    print("Skipped Across Runs    :", total_skipped)

    print("\nPERFORMANCE SUMMARY")
    print("-" * 55)

    print("Total Duration         :", round(total_duration, 3), "seconds")
    print("Average Duration       :", round(average_duration, 3), "seconds")

    print("\nFAILURE AND RECOVERY DETAILS")
    print("-" * 55)

    for _, row in failures.iterrows():
        print("\nBatch    :", row["batch"])
        print("Error    :", row["error"])
        print("Recovery :", row["recovery_status"])

    # Prepare consolidated summary
    summary = pd.DataFrame([{
        "total_executions": total_runs,
        "successful_runs": successful,
        "failed_runs": failed,
        "partial_success_runs": partial,
        "total_inserted": total_inserted,
        "rejections_across_runs": total_rejected,
        "skipped_across_runs": total_skipped,
        "total_duration": round(total_duration, 3),
        "average_duration": round(average_duration, 3)
    }])

    # Export reports
    df.to_csv(
        OUTPUT_FOLDER / "execution_history.csv",
        index=False
    )

    failures.to_csv(
        OUTPUT_FOLDER / "failure_recovery_report.csv",
        index=False
    )

    summary.to_csv(
        OUTPUT_FOLDER / "monitoring_summary.csv",
        index=False
    )

    print("\n" + "=" * 55)
    print("Monitoring reports generated successfully!")
    print("Output folder: monitoring_reports")
    print("=" * 55)


if __name__ == "__main__":
    generate_monitoring_report()