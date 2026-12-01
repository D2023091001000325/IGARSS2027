# IGARSS 2027 — Sparse Crowdsourced ETA for Urban Traffic Field Reconstruction

Submission package for **IGARSS 2027** (11–16 July 2027, Reykjavík, Iceland).
Deadline: **11 January 2027, 23:59 AoE**.

- **Title:** Sparse Crowdsourced ETA as Volunteered Geospatial Observations for Urban Traffic Field Reconstruction
- **Abstract-track authors:** Fanjun Ding (student) + Xiaohui Huang (supervisor) — 2 authors only
- **Full-paper authors:** >= 3 students, first author must be a student, supervisor **not** listed (Student Paper Competition rule)
- **Abstract-only submissions are NOT published in IEEE Xplore.** For Xplore / student prize, submit the 4-page full paper.

---

## Repository layout

```
.
├── abstract.md                     # 500-word English abstract (source of truth)
├── check_abstract.py               # word-count validator (400-600)
├── submission_guide.md             # verified IGARSS 2027 rules & constraints
├── submission_note.md              # Chinese submission walkthrough (team-facing)
├── ai_disclosure.txt               # copy-ready AI-use disclosure (English + Chinese notes)
├── manuscript_plan.md              # abstract-to-full-text sentence mapping
├── team_invitation_and_roles.md    # invitation messages + 3/4/5-person splits + timeline
├── data_integrity_report.md        # READ FIRST: data-authenticity findings
├── SUBMISSION_CHECKLIST.md         # final pre-submit checklist (manual + verified)
├── data/                           # RAW SUMO INPUTS (44 MB, self-contained)
│   ├── net/                        # 4 road networks (full OSM + 610-edge curated twin)
│   ├── raw/                        # source OSM extract (.osm.gz)
│   ├── rou/                        # 15 scenarios: .rou.xml + _raw.trips.xml
│   └── result/202611/              # 15 tripinfo CSVs + 24 sumocfg + 15 vehroute truths
├── data_materials/                 # data-material navigation + core paper results
│   ├── README.md                   # what is where; how to use each dataset
│   ├── MANIFEST.csv                # full file inventory (134 files, path/size/purpose)
│   └── results/                    # core CSVs, Excel, table/heatmap PDFs
├── batch_reconstruction_15.py      # batch reconstruction over all 15 scenarios
├── make_m200_table.py              # render the m=200 summary table (MD + LaTeX)
├── plot_m200_heatmap.py            # MAPE / ERR20 heatmaps over the 15-scenario grid
├── analyze_experiments.py          # 15-scenario SUMO tripinfo analysis + correlations
├── plot_figures.py                 # reproduce demand-response figures
├── reconstruct_field.py            # REAL reconstruction experiment (replaces schematic fig1)
├── latex/
│   ├── full_paper.tex / .pdf       # 4-page full paper (3 pages compiled; student prize)
│   ├── abstract_only.tex / .pdf    # 2-page abstract report (2 authors fallback)
│   ├── IEEEtran.cls, cite.sty      # IEEE template files (from CTAN)
│   └── figs/                       # figures used by both manuscripts
└── output/
    ├── scenario_summary.csv        # 15 scenarios: duration / waiting / timeLoss
    ├── correlations.csv            # Pearson & Spearman, horizon-stratified
    ├── demand_response_fit.csv     # piecewise-linear fit results
    ├── fig_*.png                   # demand-response figures
    ├── reconstruction/             # REAL per-edge reconstruction outputs (dur3600_p20)
    │   ├── reconstruction_curve.csv    # MAPE / ERR20 vs number of OD pairs
    │   ├── reconstruction_accuracy.{png,pdf}
    │   └── ground_truth_edges.csv      # per-edge tau_free / tau_true / class
    └── reconstruction_15/          # 15-scenario m=200 summary
        ├── scenario_summary_m200.csv   # full table, all methods + std
        ├── m200_results.xlsx           # FORMATTED Excel: all 15 scenarios, 3 sheets
        ├── m200_table.{md,tex}         # ready-to-paste summary table (IEEEtran)
        ├── m200_table_standalone.{tex,pdf}  # table exported as a standalone 1-page PDF
        └── m200_heatmap.{png,pdf}      # MAPE / ERR20 heatmaps
```

`discussion_paragraph.tex` is a paste-ready LaTeX discussion of the three
cross-scenario findings; it is already included in `latex/full_paper.tex`
(Section IV, "Cross-Scenario Behavior") together with `latex/m200_table.tex`.
Regenerate the workbook with `python export_m200_excel.py`.

**Submission quick links:** [`submission_note.md`](submission_note.md) (Chinese
walkthrough), [`ai_disclosure.txt`](ai_disclosure.txt) (copy-ready English AI
disclosure), [`SUBMISSION_CHECKLIST.md`](SUBMISSION_CHECKLIST.md) (pre-submit
checks), and [`data_materials/`](data_materials/) (data inventory + core results).

---

## ⚠️ Read before submitting — data authenticity

The original `fig1_reconstruction_accuracy.py` in the local SUMO project contained
**hard-coded schematic curves** (comment: "模拟数据（基于你论文的真实趋势）"),
claiming MAPE 25.4% -> 20.3% and ERR20 63%. Those numbers were **not** from any
experiment and must never be submitted.

This repository replaces them with a reproducible real experiment:

| m (observed OD pairs) | ZeroFill MAPE | Proposed MAPE | Proposed ERR20 |
|---|---|---|---|
| 20 | 29.1% | 32.4% | 37.9% |
| 200 | 29.1% | **28.2%** | **49.2%** |
| 400 | 29.1% | **25.8%** | **54.3%** |

Ground truth: per-edge median travel time from real SUMO `vehroute` exit times
(1799 vehicles, 527/610 edges observed). ETA observations are **emulated** from
that truth with 2% path-level Gaussian noise, because commercial-map ETA logs
are not available. This is stated explicitly in the manuscript. See
`data_integrity_report.md` for full details.

The same experiment was repeated across all 15 scenarios (`output/reconstruction_15/`).
Proposed MAPE ranges from **27.25% (120 min, 1800 veh/h)** to **41.70% (30 min, 120 veh/h)**,
and ERR20 from **50.21%** to **25.43%**. Accuracy improves with both demand and
simulation horizon because more vehicles cover more edges (up to 536/610). Five
low-demand scenarios have fewer than 200 vehicles; OD pairs there are sampled
with replacement and flagged with `*` in the table.

**Do not revert the numbers to the schematic curve.**

---

## Reproduction

### Python environment

Verified interpreter: `E:/python3146/python.exe` (pandas 3.x, numpy 2.5, scipy 1.18, matplotlib 3.11).
The system Python lacks pandas; Python 3.12 has a numpy/scipy binary conflict.

All raw SUMO inputs are included in `data/`, so a fresh clone is self-contained
(no dependency on the original author's `E:/Sumo` tree). Paths below are relative
to the repository root.

```bash
# 15-scenario analysis and figures
python analyze_experiments.py --data-dir data/result/202611
python plot_figures.py --data-dir data/result/202611

# Real reconstruction experiment (uses the committed vehroute ground truth)
python reconstruct_field.py \
  --net data/net/nc_drivable_tls.net.xml \
  --vehroute data/result/202611/vehroute/vehroute_dur3600_p20.xml \
  --out-dir output/reconstruction

# Abstract word count
python check_abstract.py
```

To regenerate the vehroute ground truth yourself (SUMO 1.28; installed at
`C:/Program Files (x86)/SUMO/bin/sumo` on the author's machine):

```bash
sumo --net-file data/net/nc_drivable_tls.net.xml \
     --route-files data/rou/nc_changbei_dur3600_p20.rou.xml \
     --begin 0 --end 4600 \
     --vehroute-output vehroute_dur3600_p20.xml \
     --vehroute-output.exit-times true
```

To regenerate a route file from raw trips (duarouter):

```bash
duarouter --net-file data/net/nc_changbei-20261104194137.net.xml \
          --route-files data/rou/nc_changbei_dur3600_p20_raw.trips.xml \
          --output-file nc_changbei_dur3600_p20.rou.xml
```

### LaTeX

Build with **XeLaTeX** (not pdflatex) because system Times New Roman is loaded via `fontspec`:

```bash
xelatex full_paper.tex && xelatex full_paper.tex
xelatex abstract_only.tex && xelatex abstract_only.tex
```

---

## Key data conventions

- In `summary.csv`, `interval` is a naming parameter: **real departure interval = interval / 10**
  (p20 = 2 s/veh = 1800 veh/h). Axes in the original figures were mislabeled.
- The 15 scenarios are 3 horizons (1800/3600/7200 s) x 5 intervals (2/5/10/15/30 s/veh).
- Mixed-horizon correlation is weak (Spearman -0.51/-0.34/-0.43); report stratified by horizon.
- Network: 610 directed edges, 129.2 km, 66 actuated signal controllers (curated twin);
  2442 edges / 299.7 km for the full OSM network validation.
