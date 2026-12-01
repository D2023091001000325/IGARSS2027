#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Heatmaps of proposed MAPE / ERR20 over the 15-scenario (horizon x demand) grid."""

from __future__ import annotations

import argparse
import csv
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman"],
    "font.size": 9,
    "axes.labelsize": 10,
})


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--csv", default="output/reconstruction_15/scenario_summary_m200.csv")
    ap.add_argument("--out-dir", default="output/reconstruction_15")
    args = ap.parse_args()

    rows = list(csv.DictReader(Path(args.csv).open(encoding="utf-8")))
    horizons = sorted({int(r["horizon_s"]) for r in rows})
    demands = sorted({float(r["demand_vph"]) for r in rows})

    mape_grid = np.full((len(horizons), len(demands)), np.nan)
    err_grid = np.full((len(horizons), len(demands)), np.nan)
    for r in rows:
        i = horizons.index(int(r["horizon_s"]))
        j = demands.index(float(r["demand_vph"]))
        mape_grid[i, j] = float(r["proposed_mape"])
        err_grid[i, j] = float(r["proposed_err20"])

    fig, axes = plt.subplots(1, 2, figsize=(9, 3.4))
    for ax, grid, title, cmap in [
        (axes[0], mape_grid, "Proposed MAPE (%)", "YlGnBu_r"),
        (axes[1], err_grid, "Proposed ERR20 (%)", "YlGnBu"),
    ]:
        im = ax.imshow(grid, aspect="auto", cmap=cmap, vmin=np.nanmin(grid),
                       vmax=np.nanmax(grid))
        ax.set_xticks(range(len(demands)), [f"{int(d)}" for d in demands])
        ax.set_yticks(range(len(horizons)), [f"{h//60} min" for h in horizons])
        ax.set_xlabel("Demand (veh/h)")
        ax.set_title(title)
        for i in range(len(horizons)):
            for j in range(len(demands)):
                ax.text(j, i, f"{grid[i, j]:.1f}", ha="center", va="center",
                        fontsize=8, color="black")
        fig.colorbar(im, ax=ax, shrink=0.85)
    fig.suptitle("Reconstruction at m=200 across 15 scenarios (10 seeds)", fontsize=10)
    fig.tight_layout()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for ext in ("pdf", "png"):
        fig.savefig(out_dir / f"m200_heatmap.{ext}", bbox_inches="tight")
    print(f"Wrote {out_dir / 'm200_heatmap.pdf'} and .png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
