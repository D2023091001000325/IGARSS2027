"""Export the 15-scenario m=200 reconstruction results to a formatted Excel workbook.

Usage:
    python export_m200_excel.py

Input : output/reconstruction_15/scenario_summary_m200.csv
Output: output/reconstruction_15/m200_results.xlsx
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "output" / "reconstruction_15" / "scenario_summary_m200.csv"
OUT = ROOT / "output" / "reconstruction_15" / "m200_results.xlsx"

COL_GROUPS = {
    "scenario": "场景标识", "horizon_s": "仿真时长(s)", "period_param": "发车间隔参数",
    "interval_s": "真实间隔(s/veh)", "demand_vph": "需求(veh/h)", "vehicles": "车辆数",
    "usable_routes": "可用路线", "observed_edges": "覆盖边(/610)",
    "with_replacement": "有放回采样",
    "zerofill_mape": "ZeroFill MAPE(%)", "zerofill_mape_std": "ZeroFill MAPE σ",
    "zerofill_err20": "ZeroFill ERR20(%)", "zerofill_err20_std": "ZeroFill ERR20 σ",
    "classprior_mape": "ClassPrior MAPE(%)", "classprior_mape_std": "ClassPrior MAPE σ",
    "classprior_err20": "ClassPrior ERR20(%)", "classprior_err20_std": "ClassPrior ERR20 σ",
    "proposed_mape": "Proposed MAPE(%)", "proposed_mape_std": "Proposed MAPE σ",
    "proposed_err20": "Proposed ERR20(%)", "proposed_err20_std": "Proposed ERR20 σ",
}

THIN = Side(style="thin", color="D9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEADER_FILL = PatternFill("solid", fgColor="1F4E79")
HEADER_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
BEST_FILL = PatternFill("solid", fgColor="C6EFCE")
WARN_FILL = PatternFill("solid", fgColor="FFEB9C")


def style_sheet(ws, nrows: int, ncols: int, freeze: str = "A2") -> None:
    for c in range(1, ncols + 1):
        cell = ws.cell(row=1, column=c)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
        width = max(11, min(22, len(str(cell.value)) + 4))
        ws.column_dimensions[get_column_letter(c)].width = width
    ws.row_dimensions[1].height = 32
    ws.freeze_panes = freeze
    ws.auto_filter.ref = f"A1:{get_column_letter(ncols)}{nrows}"
    for row in ws.iter_rows(min_row=2, max_row=nrows, max_col=ncols):
        for cell in row:
            cell.border = BORDER
            cell.alignment = Alignment(horizontal="center", vertical="center")
            if isinstance(cell.value, float):
                cell.number_format = "0.00"


def main() -> None:
    df = pd.read_csv(SRC)
    n = len(df)

    with pd.ExcelWriter(OUT, engine="openpyxl") as xl:
        # Sheet 1: full raw-style table with bilingual headers and units
        full = df.copy()
        full.columns = [COL_GROUPS.get(c, c) for c in full.columns]
        full.to_excel(xl, sheet_name="All_15_scenarios", index=False)
        style_sheet(xl.sheets["All_15_scenarios"], n + 1, len(full.columns))

        # Sheet 2: proposed-focused view with mean +/- std strings
        view = pd.DataFrame({
            "Scenario": df["scenario"],
            "Horizon (min)": (df["horizon_s"] / 60).astype(int),
            "Demand (veh/h)": df["demand_vph"].astype(int),
            "Vehicles": df["vehicles"].astype(int),
            "Edges covered /610": df["observed_edges"].astype(int),
            "Sampling": df["with_replacement"].map({True: "with replacement", False: "without replacement"}),
            "ZeroFill MAPE (%)": df.apply(lambda r: f"{r.zerofill_mape:.2f} ± {r.zerofill_mape_std:.2f}", axis=1),
            "Proposed MAPE (%)": df.apply(lambda r: f"{r.proposed_mape:.2f} ± {r.proposed_mape_std:.2f}", axis=1),
            "Proposed ERR20 (%)": df.apply(lambda r: f"{r.proposed_err20:.2f} ± {r.proposed_err20_std:.2f}", axis=1),
        })
        view.to_excel(xl, sheet_name="Proposed_summary", index=False)
        style_sheet(xl.sheets["Proposed_summary"], n + 1, len(view.columns))
        ws2 = xl.sheets["Proposed_summary"]
        # Highlight best / worst proposed MAPE rows
        best_i = int(df["proposed_mape"].idxmin()) + 2
        worst_i = int(df["proposed_mape"].idxmax()) + 2
        for col in range(1, len(view.columns) + 1):
            ws2.cell(row=best_i, column=col).fill = BEST_FILL
            ws2.cell(row=worst_i, column=col).fill = WARN_FILL

        # Sheet 3: notes / provenance / caveats
        notes = pd.DataFrame({"Item": [
            "Experiment", "Observed OD pairs (m)", "Random seeds", "Ground truth",
            "ETA observation", "Sampling flag", "Best scenario", "Worst scenario",
            "Key caveat", "Reproduce",
            "interval_s = period_param / 10", "Data integrity",
        ], "Description": [
            "SUMO digital twin of Changbei University Town; 610 directed edges, 66 actuated signals.",
            "200 observed OD pairs per scenario (m = 200).",
            "10 random OD samplings; values are mean +/- standard deviation.",
            "Per-edge median travel time from real SUMO vehroute exitTimes (s).",
            "Emulated from ground truth with 2% path-level Gaussian noise (no commercial ETA logs).",
            "Scenarios with <200 vehicles use sampling with replacement (marked * in the paper table).",
            f"{df.loc[df.proposed_mape.idxmin(),'scenario']}: MAPE {df.proposed_mape.min():.2f}%, "
            f"ERR20 {df.loc[df.proposed_mape.idxmin(),'proposed_err20']:.2f}%.",
            f"{df.loc[df.proposed_mape.idxmax(),'scenario']}: MAPE {df.proposed_mape.max():.2f}%, "
            f"ERR20 {df.loc[df.proposed_mape.idxmax(),'proposed_err20']:.2f}%.",
            "In severely underdetermined regimes ZeroFill MAPE can be lower than Proposed; "
            "the priors mainly improve spatial coverage (ERR20) and dense-sampling accuracy.",
            "python batch_reconstruction_15.py --net data/net/nc_drivable_tls.net.xml "
            "--rou-dir data/rou --vehroute-dir data/result/202611/vehroute "
            "--out-dir output/reconstruction_15 --sumo <path-to-sumo>",
            "p20 = 2 s/veh = 1800 veh/h; p300 = 30 s/veh = 120 veh/h.",
            "Original fig1 was hard-coded schematic; all numbers here come from real experiments. "
            "See data_integrity_report.md.",
        ]})
        notes.to_excel(xl, sheet_name="Notes", index=False)
        style_sheet(xl.sheets["Notes"], len(notes) + 1, 2)
        ws3 = xl.sheets["Notes"]
        ws3.column_dimensions["A"].width = 30
        ws3.column_dimensions["B"].width = 110
        for r in range(2, len(notes) + 2):
            ws3.cell(row=r, column=1).alignment = Alignment(horizontal="left", vertical="center")
            ws3.cell(row=r, column=2).alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
            ws3.row_dimensions[r].height = 30

    print(f"Wrote {OUT}")
    print(f"Sheets: All_15_scenarios ({n} rows x {len(df.columns)} cols), "
          f"Proposed_summary ({n} rows), Notes")


if __name__ == "__main__":
    main()
