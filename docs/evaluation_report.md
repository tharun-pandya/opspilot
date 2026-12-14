# Evaluation report

## OCR and extraction

| Noise | Documents | Needs review | Mean field accuracy | Field error recall | Silent error share |
| --- | --- | --- | --- | --- | --- |
| clean | 300 | 26.3% | 99.2% | 93.8% | 0.4% |
| light | 300 | 20.0% | 99.4% | 66.7% | 1.7% |
| heavy | 300 | 99.7% | 49.9% | 100.0% | 0.0% |

Field error recall is the share of documents with a wrong field that were sent to review. Silent error share is the share of accepted documents that still hide a wrong field. Heavy noise goes to a human on purpose.

## Prediction

| Model | MAE | RMSE | R2 |
| --- | --- | --- | --- |
| Predictor | 14.828 | 25.788 | 0.999 |
| GlobalMeanBaseline | 700.942 | 928.198 | -0.0 |
| FamilyOpMeanBaseline | 632.31 | 838.476 | 0.184 |
| LinearPerGroupBaseline | 16.491 | 21.605 | 0.999 |

The table above is the held-out order-based test split.

| Time source | Mean tardiness | Std tardiness |
| --- | --- | --- |
| family_op_mean | 1,731,575 | 321,223 |
| predictor | 1,440,097 | 412,306 |
| true_standard | 1,433,114 | 449,991 |

Planning with better time estimates changes realised tardiness in the replay.

## Schedule comparison

| Jobs | Method | Weighted tardiness | Late jobs | Makespan | Utilisation | Runtime (s) |
| --- | --- | --- | --- | --- | --- | --- |
| 20 | fifo | 349,021 | 16.8 | 29,552 | 48.4% | 0.0 |
| 20 | edd | 337,109 | 17.0 | 29,316 | 48.5% | 0.0 |
| 20 | cpsat | 99,259 | 8.0 | 25,185 | 56.0% | 10.93 |
| 40 | fifo | 1,850,709 | 37.6 | 51,525 | 55.1% | 0.0 |
| 40 | edd | 1,808,471 | 38.7 | 51,062 | 55.6% | 0.0 |
| 40 | cpsat | 1,189,751 | 28.1 | 50,277 | 56.6% | 10.316 |
| 60 | fifo | 4,762,982 | 59.1 | 75,597 | 56.9% | 0.0 |
| 60 | edd | 4,772,005 | 59.4 | 75,467 | 56.9% | 0.0 |
| 60 | cpsat | 3,825,528 | 48.6 | 76,564 | 56.6% | 10.295 |

CP-SAT reached optimality in 0 runs and only feasibility in 30 runs.

## Disruptions

| Reaction | Mean tardiness change | Std change | Replan seconds |
| --- | --- | --- | --- |
| keep_plan | 10,134 | 23,901 | 0.0 |
| edd_replan | 525,745 | 435,625 | 0.0004 |
| cpsat_replan | -3,391 | 205,169 | 5.252 |

Both re-plans had no validator violations; keeping the old plan can overlap new downtime in 76 cases.

## Limits

- Data is synthetic; no real factory was measured.
- Every day counts as a working day; weekends and shifts are ignored.
- Setup time is inside the predicted minutes, not a separate operation.
- Only one operation can run on a machine at a time.
- In the stress test, keeping the old plan is scored on the old job list, so it is not penalised for ignoring a rush order. That makes it look better than it really is.
- Keeping the old plan after a breakdown can violate the checker; re-plans are checked and must pass.
- The Disruptions page re-plans every job. Frozen operations are used only in the stress test.
- Template B and C layouts and wording are fixed; a new form layout needs new labels in `config.py`.
- Results come from time-limited solver runs, so they change a little between machines.
