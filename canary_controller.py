
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

# Project folders
BASE_DIR = Path(__file__).resolve().parent
HISTORY_DIR = BASE_DIR / "history"
CHARTS_DIR = BASE_DIR / "charts"
RESULTS_DIR = BASE_DIR / "results"

CHARTS_DIR.mkdir(exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

# Read CSV files
metrics = pd.read_csv(HISTORY_DIR / "canary_metrics.csv")
outcomes = pd.read_csv(HISTORY_DIR / "outcomes.csv")

# Combine route data by run, minute and group
data = (
    metrics.groupby(["run_id", "minute", "group"], as_index=False)
    .agg(
        requests=("requests", "sum"),
        errors_5xx=("errors_5xx", "sum")
    )
)

data["error_rate"] = (
    data["errors_5xx"] / data["requests"]
) * 100

# Create baseline and canary comparison
def get_run_data(run_id):
    run = data[data["run_id"] == run_id]

    baseline = run[run["group"] == "baseline"][
        ["minute", "requests", "error_rate"]
    ].rename(columns={
        "requests": "baseline_requests",
        "error_rate": "baseline_rate"
    })

    canary = run[run["group"] == "canary"][
        ["minute", "requests", "error_rate"]
    ].rename(columns={
        "requests": "canary_requests",
        "error_rate": "canary_rate"
    })

    return pd.merge(baseline, canary, on="minute").sort_values("minute")


# Create charts for R01 and R04
def create_chart(run_id):
    run = get_run_data(run_id)

    plt.figure(figsize=(10, 5))
    plt.plot(
        run["minute"], run["baseline_rate"],
        marker="o", label="Baseline"
    )
    plt.plot(
        run["minute"], run["canary_rate"],
        marker="o", label="Canary"
    )

    plt.title(f"Canary vs Baseline Error Rate - {run_id}")
    plt.xlabel("Minute")
    plt.ylabel("5xx Error Rate (%)")
    plt.legend()
    plt.grid(True)

    plt.savefig(CHARTS_DIR / f"{run_id}_chart.png")
    plt.close()

    print(f"Chart created: charts/{run_id}_chart.png")


create_chart("R01")
create_chart("R04")


# Canary safety rule

def should_stop(canary_rate, baseline_rate,
                canary_requests, ratio_limit,
                min_requests, min_gap):

    if canary_requests < min_requests:
        return False

    rate_difference = canary_rate - baseline_rate

    if rate_difference < min_gap:
        return False

    if canary_rate > baseline_rate * ratio_limit:
        return True

    return False


def check_run(run_id, ratio_limit, min_requests,
              min_gap, consecutive_minutes):

    run = get_run_data(run_id)
    consecutive_count = 0

    for _, row in run.iterrows():

        stop = should_stop(
            row["canary_rate"],
            row["baseline_rate"],
            row["canary_requests"],
            ratio_limit,
            min_requests,
            min_gap
        )

        if stop:
            consecutive_count += 1
        else:
            consecutive_count = 0

        if consecutive_count >= consecutive_minutes:
            return True, int(row["minute"])

    return False, None


# Backtest all 40 runs

def backtest(ratio_limit, min_requests, min_gap, consecutive_minutes):
    results = []

    for run_id in outcomes["run_id"]:
        stopped, minute = check_run(
            run_id,
            ratio_limit,
            min_requests,
            min_gap,
            consecutive_minutes
        )

        outcome = outcomes.loc[
            outcomes["run_id"] == run_id, "outcome"
        ].iloc[0]

        results.append({
            "run_id": run_id,
            "actual_outcome": outcome,
            "decision": "STOP" if stopped else "GO",
            "stop_minute": minute
        })

    result_df = pd.DataFrame(results)

    bad_stopped = len(result_df[
        (result_df["actual_outcome"] == "bad") &
        (result_df["decision"] == "STOP")
    ])

    good_stopped = len(result_df[
        (result_df["actual_outcome"] == "good") &
        (result_df["decision"] == "STOP")
    ])

    bad_missed = len(result_df[
        (result_df["actual_outcome"] == "bad") &
        (result_df["decision"] == "GO")
    ])

    return result_df, bad_stopped, good_stopped, bad_missed

# Try three different limits
settings = [
    (2.0, 200, 0.10, 2),
    (2.5, 250, 0.20, 2),
    (3.0, 300, 0.30, 2)
]

summary = []

for ratio, minimum, gap, consecutive in settings:

    result_df, bad_stopped, good_stopped, bad_missed = backtest(
        ratio, minimum, gap, consecutive
    )

    result_df.to_csv(
        RESULTS_DIR / f"improved_{ratio}_{minimum}.csv",
        index=False
    )

    summary.append({
        "ratio_limit": ratio,
        "minimum_requests": minimum,
        "minimum_rate_difference": gap,
        "consecutive_minutes": consecutive,
        "bad_releases_stopped": bad_stopped,
        "good_releases_stopped_by_mistake": good_stopped,
        "bad_releases_missed": bad_missed
    })

    print("\n------------------------------")
    print("Ratio:", ratio)
    print("Minimum requests:", minimum)
    print("Minimum rate difference:", gap)
    print("Consecutive minutes:", consecutive)
    print("Bad releases stopped:", bad_stopped)
    print("Good releases wrongly stopped:", good_stopped)
    print("Bad releases missed:", bad_missed)

summary_df = pd.DataFrame(summary)

summary_df.to_csv(
    RESULTS_DIR / "improved_limits_comparison.csv",
    index=False
)

print("\nFINAL IMPROVED COMPARISON")
print(summary_df.to_string(index=False))
print("\nImproved controller completed!")