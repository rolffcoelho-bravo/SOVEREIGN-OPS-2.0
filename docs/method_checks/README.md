# Method checks

Files here check statistical procedures on **simulated** data on purpose.
They are not research results about any dataset and are never reported as
evidence; every published result is in `results/` and comes from real data.

| File | Produced by | What it checks |
|---|---|---|
| `cusum_null_calibration.json` | `scripts/research/cusum_null_calibration.py` | Size of the ASRD change-point test (Monte Carlo p-value of `simulate_null_change_point_counts`) on AR(1) series with no change |
