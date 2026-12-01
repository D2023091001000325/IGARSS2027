#!/usr/bin/env python3
"""复现并修正 IGARSS 论文的三张需求-响应图。

相对原图 avg_duration.png / avg_waitingTime.png / avg_timeLoss.png 的修正：
    1. 横轴改为真实发车间隔（s/veh）与需求率（veh/h）双轴，避免
       "Departure Interval = 20/50/..." 被审稿人误读为 20 秒/车
       （实际是 2/5/... 秒/车，即命名参数除以 10）。
    2. 图例用 30/60/120 min 而非 1800/3600/7200 s，更符合论文阅读习惯。
    3. 数据直接从 tripinfo CSV 重算，不再依赖手工整理的 summary.csv。

运行：
    E:/python3146/python.exe plot_figures.py --data-dir E:/Sumo/result/202611
"""

from __future__ import annotations

import argparse
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from analyze_experiments import METRIC_COLS, METRIC_LABELS, build_summary, load_tripinfo

HORIZON_LABELS: dict[int, str] = {1800: "30 min", 3600: "60 min", 7200: "120 min"}
HORIZON_COLORS: dict[int, str] = {1800: "#1f77b4", 3600: "#2ca02c", 7200: "#d62728"}
HORIZON_MARKERS: dict[int, str] = {1800: "o", 3600: "s", 7200: "^"}


def plot_metric(summary: pd.DataFrame, metric: str, out_dir: Path) -> None:
    """绘制单个指标的需求-响应曲线。

    Args:
        summary: build_summary 返回的汇总表。
        metric: 逐车指标列名（duration / waitingTime / timeLoss）。
        out_dir: 图片输出目录。
    """
    col = f"avg_{metric}"
    fig, ax1 = plt.subplots(figsize=(7.2, 4.6), dpi=300)

    for horizon in sorted(summary["horizon_s"].unique()):
        sub = summary[summary["horizon_s"] == horizon].sort_values("interval_s")
        ax1.plot(
            sub["interval_s"],
            sub[col],
            marker=HORIZON_MARKERS[horizon],
            color=HORIZON_COLORS[horizon],
            linewidth=1.6,
            markersize=5,
            label=HORIZON_LABELS[horizon],
        )

    ax1.set_xlabel("Departure interval (s/veh)", fontsize=11)
    ax1.set_ylabel(METRIC_LABELS[metric], fontsize=11)
    ax1.set_title(f"Average {METRIC_LABELS[metric].lower()} vs. departure interval", fontsize=12)
    ax1.grid(True, linestyle="--", alpha=0.5)
    ax1.legend(title="Simulation horizon", fontsize=9, title_fontsize=9)

    # 双上轴显示需求率，便于读者把它和基本图联系起来
    ax2 = ax1.twiny()
    ax2.set_xlim(ax1.get_xlim())
    # 只保留落在可视范围内的刻度，避免 twiny 自动继承越界刻度（如 103 veh/h）
    xmin, xmax = ax1.get_xlim()
    valid = [t for t in ax1.get_xticks() if 0 < t <= xmax and t >= xmin]
    ax2.set_xticks(valid)
    ax2.set_xticklabels([f"{3600 / t:.0f}" for t in valid])
    ax2.set_xlabel("Demand (veh/h)", fontsize=11)

    fig.tight_layout()
    path = out_dir / f"fig_{metric}.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {path}")


def plot_combined(summary: pd.DataFrame, out_dir: Path) -> None:
    """绘制三指标并排合成图（论文 Fig. 3 候选）。

    Args:
        summary: build_summary 返回的汇总表。
        out_dir: 图片输出目录。
    """
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.2), dpi=300)
    for axis, metric in zip(axes, METRIC_COLS):
        col = f"avg_{metric}"
        for horizon in sorted(summary["horizon_s"].unique()):
            sub = summary[summary["horizon_s"] == horizon].sort_values("interval_s")
            axis.plot(
                sub["interval_s"],
                sub[col],
                marker=HORIZON_MARKERS[horizon],
                color=HORIZON_COLORS[horizon],
                linewidth=1.5,
                markersize=4,
                label=HORIZON_LABELS[horizon],
            )
        axis.set_xlabel("Interval (s/veh)", fontsize=10)
        axis.set_ylabel(METRIC_LABELS[metric], fontsize=10)
        axis.grid(True, linestyle="--", alpha=0.5)
        axis.legend(fontsize=8)
    fig.tight_layout()
    path = out_dir / "fig_demand_response_combined.png"
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved {path}")


def main() -> None:
    """命令行入口。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, default=Path(r"E:\Sumo\result\202611"))
    parser.add_argument("--out-dir", type=Path, default=Path(__file__).parent / "output")
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    trips = load_tripinfo(args.data_dir)
    summary = build_summary(trips)
    for metric in METRIC_COLS:
        plot_metric(summary, metric, args.out_dir)
    plot_combined(summary, args.out_dir)


if __name__ == "__main__":
    main()
