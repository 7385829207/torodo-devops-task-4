# Task 4: Canary Rollout Controller

## 1. Project Overview

The goal of this project was to build a Python-based safety controller that detects problems during a canary deployment and helps prevent a bad software release from reaching all users.

The controller compares the 5xx error rate of the baseline version with the canary version.

## 2. Data Analysis

I used three CSV files:
- canary_runs.csv
- canary_metrics.csv
- outcomes.csv

I grouped the request and error counts by run, minute and deployment group.

Error Rate (%) = (Total 5xx Errors / Total Requests) × 100

I created two charts:
- R01: Good release
- R04: Bad release

## 3. Canary Stop Rule

The controller checks:
- Minimum number of canary requests.
- Canary error rate compared with baseline.
- Minimum difference between the two error rates.
- Whether the condition continues for two consecutive minutes.

If all conditions are met, the controller recommends STOP. Otherwise, it recommends GO.

## 4. Rule Improvement Results

| Rule | Bad Releases Stopped | Good Releases Wrongly Stopped | Bad Releases Missed |
|---|---:|---:|---:|
| 2.0x | 6 | 12 | 4 |
| 2.5x | 4 | 4 | 6 |
| 3.0x | 3 | 0 | 7 |

I selected the 2.5x rule as a compromise between false stops and missed bad releases.

## 5. Testing

I performed three tests:

1. High canary error rate: STOP expected – PASSED.
2. Low canary error rate: GO expected – PASSED.
3. Insufficient canary requests: GO expected – PASSED.

All three tests passed successfully.

## 6. Mistakes and Limitations

The controller can incorrectly stop a healthy release because of temporary errors. It can also miss a bad release when the issue does not increase 5xx errors significantly.

The 2.5x rule still missed six bad releases and incorrectly stopped four good releases in this dataset.

## 7. Human Decision

The controller provides a STOP or GO recommendation based on metrics. A human operator must review the error graphs, logs, application health, traffic conditions and business impact before deciding whether to continue, pause or roll back a deployment.

## 8. Conclusion

This project helped me understand canary deployments, error-rate monitoring, Python automation, backtesting, threshold tuning and release safety.

The controller was tested locally using historical CSV data. It was not connected to a production server.
