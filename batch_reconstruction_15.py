#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Batch reconstruction experiment over all 15 SUMO scenarios.

For each horizon (1800/3600/7200 s) x departure interval (2/5/10/15/30 s/veh)
scenario, this script:
  1. Runs SUMO with --vehroute-output.exit-times true to obtain per-edge truth
     (reusing an existing vehroute file when present).
  2. Calls reconstruct_field.load_network / load_ground_truth / sample_observations
     / reconstruct / evaluate at m = 200 with 10 random seeds.
  3. Writes one consolidated table: scenario_summary_m200.csv.

Low-demand scenarios have fewer than 200 vehicles, so OD pairs are sampled
with replacement; the table reports the number of unique routes available.

Usage
-----
  E:/python3146/python.exe batch_reconstruction_15.py \
      --sumo "C:/Program Files (x86)/SUMO/bin/sumo" \
      --net data/net/nc_drivable_tls.net.xml \
      --rou-dir data/rou \
      --out-dir output/reconstruction_15
"""

from __future__ import annotations

import argparse
import csv
import subprocess
from pathlib import Path

import numpy as np

# Import the single-scenario experiment functions (same Python environment).
from reconstruct_field import (
    load_network,
    load_ground_truth,
    sample_observations,
    reconstruct,
    evaluate,
)

HORIZONS = (1800, 3600, 7200)
PERIODS = (20, 50, 100, 150, 300)  # naming parameter; real interval = p/10 s/veh
M_TARGET = 200
SEEDS = 10
METHODS = ("zerofill", "classprior", "proposed")


def pad_period(p: int) -> str:
    """Period label as used in file names (01, 05, 10, 20, 50, 100, 150, 300)."""
    return f"{p:02d}" if p < 10 else str(p)


def ensure_vehroute(sumo: Path, net: Path, rou: Path, out: Path, horizon: int) -> None:
    """Generate a vehroute XML with per-edge exit times if it does not exist."""
    if out.exists() and out.stat().st_size > 0:
        return
    cmd = [
        str(sumo),
        "--net-file", str(net),
        "--route-files", str(rou),
        "--begin", "0",
        "--end", str(horizon + 1000),
        "--vehroute-output", str(out),
        "--vehroute-output.exit-times", "true",
        "--no-step-log", "true",
        "--duration-log.disable", "true",
        "--ignore-route-errors", "true",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
    if result.returncode != 0:
        raise RuntimeError(f"SUMO failed for {rou.name}:\n{result.stderr[-800:]}")
    if not out.exists() or out.stat().st_size == 0:
        raise RuntimeError(f"SUMO produced empty vehroute for {rou.name}")


def run_scenario(net: dict, vehroute: Path, tau_free_from_net: np.ndarray) -> dict:
    """Run m=200 reconstruction with 10 seeds and return aggregated metrics."""
    tau_true, counts, routes = load_ground_truth(vehroute, net)
    usable = [seq for _, seq in routes if len(seq) >= 3]
    metrics = {mm: {"mape": [], "err20": []} for mm in METHODS}

    for seed in range(SEEDS):
        rng = np.random.default_rng(20261104 + seed)
        H, y = sample_observations(net, tau_true, routes, M_TARGET, rng, 0.02)
        for method in METHODS:
            tau_hat = reconstruct(net, H, y, tau_true, method, lam_s=2.0, lam_c=1.0)
            mape, err20 = evaluate(tau_hat, tau_true)
            metrics[method]["mape"].append(mape)
            metrics[method]["err20"].append(err20)

    return {
        "vehicles": len(routes),
        "usable_routes": len(usable),
        "observed_edges": int((counts > 0).sum()),
        "with_replacement": len(usable) < M_TARGET,
        "metrics": metrics,
    }


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--sumo", default="C:/Program Files (x86)/SUMO/bin/sumo")
    ap.add_argument("--net", default="data/net/nc_drivable_tls.net.xml")
    ap.add_argument("--rou-dir", default="data/rou")
    ap.add_argument("--vehroute-dir", default="data/result/202611/vehroute")
    ap.add_argument("--out-dir", default="output/reconstruction_15")
    args = ap.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    vehroute_dir = Path(args.vehroute_dir)
    vehroute_dir.mkdir(parents=True, exist_ok=True)

    print("[1/2] Loading network once ...")
    net = load_network(Path(args.net))
    print(f"      edges={net['n']}, connections={sum(len(v) for v in net['adj'].values())}")

    rows: list[dict[str, object]] = []
    print("[2/2] Processing 15 scenarios (m=200, 10 seeds each) ...")
    for horizon in HORIZONS:
        for period in PERIODS:
            label = f"dur{horizon}_p{pad_period(period)}"
            rou = Path(args.rou_dir) / f"nc_changbei_{label}.rou.xml"
            vehroute = vehroute_dir / f"vehroute_{label}.xml"
            if not rou.exists():
                print(f"  {label}: route file missing, skipped")
                continue

            print(f"  {label}: generating vehroute ...", flush=True)
            ensure_vehroute(Path(args.sumo), Path(args.net), rou, vehroute, horizon)
            result = run_scenario(net, vehroute, net["tau_free"])

            row: dict[str, object] = {
                "scenario": label,
                "horizon_s": horizon,
                "period_param": period,
                "interval_s": period / 10,
                "demand_vph": 3600 / (period / 10),
                "vehicles": result["vehicles"],
                "usable_routes": result["usable_routes"],
                "observed_edges": result["observed_edges"],
                "with_replacement": result["with_replacement"],
            }
            for method in METHODS:
                mm = result["metrics"][method]
                row[f"{method}_mape"] = round(float(np.mean(mm["mape"])), 2)
                row[f"{method}_mape_std"] = round(float(np.std(mm["mape"], ddof=1)), 2)
                row[f"{method}_err20"] = round(float(np.mean(mm["err20"])), 2)
                row[f"{method}_err20_std"] = round(float(np.std(mm["err20"], ddof=1)), 2)
            rows.append(row)
            print(f"    vehicles={result['vehicles']:4d}  "
                  f"Proposed MAPE={row['proposed_mape']:5.2f}%  "
                  f"ERR20={row['proposed_err20']:5.2f}%"
                  f"{'  (sampled with replacement)' if result['with_replacement'] else ''}",
                  flush=True)

    csv_path = out_dir / "scenario_summary_m200.csv"
    with csv_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"\nDone: {csv_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
