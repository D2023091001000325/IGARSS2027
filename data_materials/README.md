# 数据材料导航（IGARSS 2027）

本文件夹把投稿所需的数据材料集中说明。为避免 GitHub 仓库重复存储，**原始大数据保留在 `data/`，核心结果复制到 `data_materials/results/`**。整个仓库可直接 clone 或下载 ZIP 使用。

## 目录

```text
data_materials/
├── README.md                 # 本说明
├── MANIFEST.csv              # 全部数据材料的文件清单（路径/大小/用途）
└── results/                  # 论文最常用的结果文件（小体积，直接取用）
    ├── scenario_summary_m200.csv     # 15 场景 m=200 三方法完整统计
    ├── m200_results.xlsx              # 15 场景格式化 Excel（3 个工作表）
    ├── m200_table_standalone.pdf      # 15 场景汇总表独立 PDF
    ├── m200_heatmap.pdf               # MAPE / ERR20 热力图
    ├── reconstruction_curve.csv       # 主场景 m 扫描曲线
    ├── reconstruction_accuracy.pdf    # 主场景重建精度图
    ├── ground_truth_edges.csv         # 逐边真值/自由流/道路等级
    ├── scenario_summary.csv           # 15 场景需求-响应指标
    ├── correlations.csv               # 分层相关性分析
    └── demand_response_fit.csv        # 需求-响应拟合结果
```

## 原始数据（位于仓库根目录 `data/`，共 44 MB）

| 目录 | 内容 | 体积 | 用途 |
|---|---|---:|---|
| `data/net/` | 4 个 SUMO 路网（原始 OSM 导入网、精简孪生、带信号机孪生） | 15 MB | 路网结构与数字孪生 |
| `data/raw/` | OSM 源数据 `nc_changbei_20261031.osm.gz` | 308 KB | 复现路网构建 |
| `data/rou/` | 15 场景路线 `.rou.xml` 与 `_raw.trips.xml` | 24 MB | 复现 SUMO 仿真 |
| `data/result/202611/` | 15 组 tripinfo CSV、24 个 sumocfg、summary.csv | 2.4 MB | 行程/等待/时间损失分析 |
| `data/result/202611/vehroute/` | 15 场景逐车逐边退出时间 | 2.4 MB | 重建实验的逐边真值 |

## 使用方式

**只想看结果**：直接打开 `results/` 中的 PDF、Excel、CSV。

**想完整复现**：clone 仓库后按根目录 `README.md` 的命令运行。Python 依赖与 SUMO 路径在 `README.md` 的 Reproduction 一节。

**只想下载数据**：在 GitHub 仓库页面点击 Code → Download ZIP，或使用：

```bash
git clone https://github.com/D2023091001000325/IGARSS2027.git
cd IGARSS2027
# 数据在 data/，结果在 data_materials/results/ 与 output/
```

## 数据真实性红线

- 所有结果均来自真实 SUMO 仿真，不是手绘/硬编码示意曲线。
- 主场景 m=200：Proposed MAPE 28.16%、ERR20 49.21%；m=400：MAPE 25.80%、ERR20 54.34%。
- 15 场景 Proposed MAPE 范围 27.25%–41.70%；ZeroFill 在 12/15 场景 MAPE 更低，论文已据实限定适用范围。
- 详细说明见仓库根目录 `data_integrity_report.md`。
