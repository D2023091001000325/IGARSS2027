#!/usr/bin/env python3
"""IGARSS 2027 论文数据支撑脚本：从 SUMO tripinfo 原始输出复现全部指标与相关性分析。

设计目的：
    1. 单一数据源：所有论文数字都由本脚本从 tripinfo CSV 重新计算，杜绝手工誊抄。
    2. 指标口径统一：明确 interval 列名与真实发车间隔的换算关系（interval/10）。
    3. 输出正文可直接引用的表格：描述统计、相关性矩阵、需求-响应回归。

运行：
    E:/python312/python.exe analyze_experiments.py --data-dir E:/Sumo/result/202611

依赖：
    pip install pandas numpy scipy openpyxl
"""

from __future__ import annotations

import argparse
import re
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

# 指标列名与论文中的符号映射
METRIC_COLS: tuple[str, ...] = ("duration", "waitingTime", "timeLoss")
# 汇总表中的对应列名（加 avg_ 前缀）
SUMMARY_METRIC_COLS: tuple[str, ...] = tuple(f"avg_{col}" for col in METRIC_COLS)
METRIC_LABELS: dict[str, str] = {
    "duration": "Trip duration (s)",
    "waitingTime": "Waiting time (s)",
    "timeLoss": "Time loss (s)",
}

# 覆盖率标记：summary.csv 中 interval 是"命名参数"，真实间隔 = interval / 10 秒
# 依据：randomTrips.py 的 -p 参数为 p 秒/车；文件名 dur1800_p20 -> 间隔 2.0 s/veh
INTERVAL_DIVISOR = 10.0
SECONDS_PER_HOUR = 3600.0


def parse_experiment_name(name: str) -> tuple[int, float]:
    """从 tripinfo_dur1800_p20.csv 这类文件名解析仿真时长与命名间隔。

    Args:
        name: 文件名（不含扩展名）。

    Returns:
        (duration_seconds, named_interval)。

    Raises:
        ValueError: 文件名不符合预期格式。
    """
    match = re.search(r"dur(\d+)_p(\d+)", name)
    if match is None:
        raise ValueError(f"无法解析实验名: {name}")
    return int(match.group(1)), float(match.group(2))


def load_tripinfo(data_dir: Path) -> pd.DataFrame:
    """读取目录下所有 tripinfo_*.csv，打上实验标签后合并。

    Args:
        data_dir: 包含 tripinfo_*.csv 的目录。

    Returns:
        合并后的逐车数据框，含 duration_s / horizon_s / named_interval /
        interval_s / demand_vph 等派生列。

    Raises:
        FileNotFoundError: 目录下没有 tripinfo CSV。
    """
    files = sorted(data_dir.glob("tripinfo_*.csv"))
    if not files:
        raise FileNotFoundError(f"在 {data_dir} 下未找到 tripinfo_*.csv")

    frames: list[pd.DataFrame] = []
    for file in files:
        horizon, named_interval = parse_experiment_name(file.stem)
        df = pd.read_csv(file, encoding="utf-8-sig")
        # 数值化：SUMO 输出的数值列偶尔带空字符串
        for col in METRIC_COLS:
            df[col] = pd.to_numeric(df[col], errors="coerce")
        df = df.dropna(subset=list(METRIC_COLS))
        df["source_file"] = file.name
        df["horizon_s"] = horizon
        df["named_interval"] = named_interval
        # 关键换算：真实发车间隔 = 命名参数 / 10
        df["interval_s"] = named_interval / INTERVAL_DIVISOR
        # 需求率 = 3600 / 间隔（ veh/h）
        df["demand_vph"] = SECONDS_PER_HOUR / df["interval_s"]
        frames.append(df)

    return pd.concat(frames, ignore_index=True)


def build_summary(trips: pd.DataFrame) -> pd.DataFrame:
    """按实验聚合出论文 Table 级别的汇总统计。

    Args:
        trips: load_tripinfo 返回的逐车数据。

    Returns:
        每个场景一行的汇总表，含均值、p95、样本量。
    """
    grouped = trips.groupby(["horizon_s", "interval_s", "demand_vph"], as_index=False)
    summary = grouped.agg(
        vehicle_count=("id", "count"),
        avg_duration=("duration", "mean"),
        avg_waitingTime=("waitingTime", "mean"),
        avg_timeLoss=("timeLoss", "mean"),
        p95_duration=("duration", lambda s: float(np.percentile(s, 95))),
        p95_waitingTime=("waitingTime", lambda s: float(np.percentile(s, 95))),
        p95_timeLoss=("timeLoss", lambda s: float(np.percentile(s, 95))),
    )
    # 按仿真时长、需求率降序排列（需求高 -> 拥堵重）
    return summary.sort_values(["horizon_s", "demand_vph"], ascending=[True, False]).reset_index(drop=True)


def correlation_analysis(summary: pd.DataFrame) -> pd.DataFrame:
    """计算发车间隔与三项指标的相关性（Pearson + Spearman）。

    为什么同时给两种相关系数：
        Pearson 衡量线性关系；Spearman 基于秩次，对非线性单调关系更稳健。
        交通流在接近饱和时呈非线性，两者差异本身就是有意义的发现。

    Args:
        summary: build_summary 返回的汇总表。

    Returns:
        长表格式的相关性结果，列：metric / method / r / p_value / n。
    """
    rows: list[dict[str, object]] = []
    x = summary["interval_s"].to_numpy(dtype=float)
    for metric, col in zip(METRIC_COLS, SUMMARY_METRIC_COLS):
        y = summary[col].to_numpy(dtype=float)
        for method, func in (("pearson", stats.pearsonr), ("spearman", stats.spearmanr)):
            result = func(x, y)
            rows.append(
                {
                    "metric": METRIC_LABELS[metric],
                    "method": method,
                    "r": round(float(result.statistic), 4),
                    "p_value": float(result.pvalue),
                    "n": len(x),
                }
            )
    return pd.DataFrame(rows)


def demand_response_fit(summary: pd.DataFrame) -> pd.DataFrame:
    """对每个仿真时长拟合指标 = a * ln(demand) + b，量化需求-响应弹性。

    对数形式来自交通流基本图的经验形态：拥堵前指标随需求缓慢上升，
    接近通行能力后加速上升，取对数可近似线性化。

    Args:
        summary: build_summary 返回的汇总表。

    Returns:
        每个 horizon × 指标的拟合结果表。
    """
    rows: list[dict[str, object]] = []
    for horizon in sorted(summary["horizon_s"].unique()):
        sub = summary[summary["horizon_s"] == horizon]
        x = np.log(sub["demand_vph"].to_numpy(dtype=float))
        for metric, col in zip(METRIC_COLS, SUMMARY_METRIC_COLS):
            y = sub[col].to_numpy(dtype=float)
            slope, intercept, r_value, p_value, std_err = stats.linregress(x, y)
            rows.append(
                {
                    "horizon_s": horizon,
                    "metric": METRIC_LABELS[metric],
                    "slope_per_ln_vph": round(float(slope), 4),
                    "intercept": round(float(intercept), 4),
                    "r_squared": round(float(r_value**2), 4),
                    "p_value": float(p_value),
                }
            )
    return pd.DataFrame(rows)


def main() -> None:
    """命令行入口：生成三张表并打印到终端。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=Path(r"E:\Sumo\result\202611"),
        help="tripinfo CSV 所在目录",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path(__file__).parent / "output",
        help="表格输出目录",
    )
    args = parser.parse_args()

    args.out_dir.mkdir(parents=True, exist_ok=True)
    trips = load_tripinfo(args.data_dir)
    summary = build_summary(trips)
    corr = correlation_analysis(summary)
    fit = demand_response_fit(summary)

    summary_path = args.out_dir / "scenario_summary.csv"
    corr_path = args.out_dir / "correlations.csv"
    fit_path = args.out_dir / "demand_response_fit.csv"

    summary.to_csv(summary_path, index=False, encoding="utf-8-sig")
    corr.to_csv(corr_path, index=False, encoding="utf-8-sig")
    fit.to_csv(fit_path, index=False, encoding="utf-8-sig")

    print(f"Loaded {len(trips)} vehicle records from {args.data_dir}")
    print("\n=== Scenario summary (发表用表格) ===")
    print(summary.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
    print("\n=== Correlation analysis ===")
    print(corr.to_string(index=False))
    print("\n=== Demand-response fit (log-linear) ===")
    print(fit.to_string(index=False))
    print(f"\nSaved to: {summary_path}, {corr_path}, {fit_path}")


if __name__ == "__main__":
    main()
