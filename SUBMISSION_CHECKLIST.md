# IGARSS 2027 Submission Checklist

Deadline: **2027-01-11 23:59 AoE**. Conference: 11--16 July 2027, Reykjav{\'i}k, Iceland.
Two ready-to-submit drafts live in `latex/`. This checklist records the final
state on 2026-12-02 and the **manual steps that remain before you click submit**.

## 1. Which draft to submit

| Goal | File | Authors | Pages | Status |
|---|---|---|---|---|
| IEEE Xplore + Student Paper Competition | `latex/full_paper.{tex,pdf}` | >=3 students, first author Fanjun Ding, supervisor **not** listed | 3 (limit 4) | Compiles clean |
| Abstract-only fallback (no team found) | `latex/abstract_only.{tex,pdf}` | Fanjun Ding (student) + Xiaohui Huang (supervisor) | 2 | Compiles clean |

**Important:** Abstract-only is published in the proceedings but is **not** a
full paper in IEEE Xplore and cannot be upgraded after submission. If the
student prize or Xplore indexing is the target, submit the full paper.

## 2. Manual actions required (do NOT skip)

- [ ] **Replace author placeholders.** `full_paper.tex` line 48 still reads
      `Fanjun Ding, Second Student, Third Student`. Put the real student names
      in `\IEEEauthorblockN`; the supervisor must **not** appear for the SPC.
      Add a 4th/5th student to the same block if applicable.
- [ ] **Confirm all student co-authors are eligible** and that Fanjun Ding
      registers, attends and presents the paper in person (SPC rule).
- [ ] **AI-use disclosure** in the submission system: state that AI tooling was
      used for language editing and code generation, with all reported numbers
      produced by the scripts in this repository.
- [ ] **Select the "Student Paper Competition" track** during submission if
      entering the contest.
- [ ] **Budget**: at least one author must pay registration and travel.

## 3. Verified automatically (2026-12-02)

- [x] `xelatex full_paper.tex` -> 3 pages, no Overfull boxes, no `Missing $` errors.
- [x] `xelatex abstract_only.tex` -> 2 pages, no errors.
- [x] Fonts: Times New Roman embedded and verified via `pdffonts`.
- [x] Abstract word count: 500 words (IGARSS limit 400--600).
- [x] Table II scenario IDs render with underscores (`dur1800\_p20`), fixed in
      `make_m200_table.py` so regeneration stays correct.
- [x] Cross-scenario discussion (141 words) included as Section IV-B together
      with Table II; three findings and all key numbers retained.
- [x] IEEEtran.cls and cite.sty are vendored in `latex/` for offline builds.

## 4. Data-integrity red line

The original schematic figure (`E:/Sumo/paper/code/fig1_reconstruction_accuracy.py`)
hard-coded MAPE 25.4%->20.3% and ERR20 63%. All submission drafts use the real
experiment instead (`reconstruct_field.py`, 10 seeds):

- m=200 (dur3600_p20): Proposed MAPE 28.16%, ERR20 49.21%; ZeroFill 29.09% / 42.79%.
- m=400: Proposed MAPE 25.80%, ERR20 54.34%.
- 15-scenario grid: Proposed MAPE 27.25%--41.70%; ZeroFill wins MAPE in 12/15
  scenarios, so the paper explicitly limits the accuracy claim to adequately
  sampled, moderately-to-heavily loaded networks.

**Never restore the schematic numbers.** See `data_integrity_report.md`.

## 5. Reproduction commands

```bash
# Analysis and figures
python analyze_experiments.py --data-dir data/result/202611
python plot_figures.py --data-dir data/result/202611

# Real reconstruction (main scenario, m-sweep)
python reconstruct_field.py \
  --net data/net/nc_drivable_tls.net.xml \
  --vehroute data/result/202611/vehroute/vehroute_dur3600_p20.xml \
  --out-dir output/reconstruction

# 15-scenario batch and deliverables
python batch_reconstruction_15.py --net data/net/nc_drivable_tls.net.xml \
  --rou-dir data/rou --vehroute-dir data/result/202611/vehroute \
  --out-dir output/reconstruction_15 --sumo <path-to-sumo>
python make_m200_table.py
python plot_m200_heatmap.py
python export_m200_excel.py

# Build the papers (XeLaTeX, run twice for cross-references)
cd latex && xelatex full_paper.tex && xelatex full_paper.tex
cd latex && xelatex abstract_only.tex && xelatex abstract_only.tex
```

Repository: https://github.com/D2023091001000325/IGARSS2027
