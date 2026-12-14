"""Size of the ASRD change-point test on simulated series with no change.

This is a check of a statistical procedure, not a research result about any
dataset: every series here is simulated on purpose, with no change point, to
measure how often the Monte Carlo p-value of
``simulate_null_change_point_counts`` rejects at the 5% level.

For each case (length n, AR(1) coefficient rho, innovation law) the script
draws ``REPS`` series, counts change points with ``build_change_point_series``,
simulates ``N_SIM`` null series with ``simulate_null_change_point_counts`` and
computes p = (1 + #null >= observed) / (N_SIM + 1).  The rejection rate
should be close to 0.05.

Usage
-----
uv run --locked python scripts/research/cusum_null_calibration.py \\
    --out docs/method_checks/cusum_null_calibration.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from scipy.signal import lfilter

from sovereign_ops.regime_classifier import (
    build_change_point_series,
    simulate_null_change_point_counts,
)

SEED = 20261214
REPS = 150
N_SIM = 150
ALPHA = 0.05
LENGTHS = (150, 1000)
RHOS = (0.0, 0.5, 0.9, 0.98)
INNOVATIONS = ("gaussian", "lognormal")


def innovations(rng: np.random.Generator, kind: str, n: int) -> NDArray[np.float64]:
    if kind == "gaussian":
        return rng.standard_normal(n)
    # centred lognormal(0, 1): skewed, heavy right tail
    return rng.lognormal(0.0, 1.0, n) - float(np.exp(0.5))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--out", type=Path, default=Path("docs/method_checks/cusum_null_calibration.json")
    )
    args = ap.parse_args()
    rng = np.random.default_rng(SEED)
    cases: list[dict[str, object]] = []
    rates: list[float] = []
    for n in LENGTHS:
        for rho in RHOS:
            for kind in INNOVATIONS:
                rejected = 0
                for _rep in range(REPS):
                    x = lfilter([1.0], [1.0, -rho], innovations(rng, kind, n))
                    observed = build_change_point_series(x, dataset_id="ESA-AD-v2").n_detected
                    null = simulate_null_change_point_counts(
                        x, n_sim=N_SIM, seed=int(rng.integers(0, 2**31 - 1))
                    )
                    p = (1 + int(np.sum(null >= observed))) / (N_SIM + 1)
                    rejected += p <= ALPHA
                rate = round(rejected / REPS, 4)
                rates.append(rate)
                cases.append({"n": n, "rho": rho, "innovations": kind, "rejection_rate": rate})
                print(json.dumps(cases[-1]), flush=True)
    out = {
        "purpose": "size check of the ASRD Monte Carlo p-value on simulated no-change series",
        "simulated_data": True,
        "is_research_result": False,
        "seed": SEED,
        "replications_per_case": REPS,
        "null_series_per_replication": N_SIM,
        "alpha": ALPHA,
        "rejection_rate_min": min(rates),
        "rejection_rate_max": max(rates),
        "cases": cases,
    }
    args.out.write_text(json.dumps(out, indent=2) + "\n")
    print(f"rejection rate {min(rates):.3f} to {max(rates):.3f}; wrote {args.out}")


if __name__ == "__main__":
    main()
