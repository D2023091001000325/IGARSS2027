# IGARSS 2027 投稿说明

> 本说明供团队内部使用；最终以 IGARSS 2027 官网与投稿系统要求为准。
> 官网：https://2027.ieeeigarss.org/papers.php

## 1. 论文基本信息

- **标题**：Sparse Crowdsourced ETA as Volunteered Geospatial Observations for Urban Traffic Field Reconstruction
- **研究区**：南昌昌北大学城
- **方法**：将商业地图 ETA 形式化为边行程时间场的稀疏线性观测，在开源路网数字孪生中用三个物理先验（OSM 自由流下界、图拉普拉斯平滑、道路等级延迟修正）重建全场
- **数据与代码**：https://github.com/D2023091001000325/IGARSS2027

## 2. 会议与关键日期

- **会议**：IGARSS 2027，2027-07-11 至 07-16，冰岛雷克雅未克
- **投稿截止**：2027-01-11 23:59 AoE（UTC-12）
- **录用通知**：2027-03-12
- **早鸟注册**：以官网后续通知为准

## 3. 投稿类型选择

| 目标 | 投稿类型 | 文件 | 说明 |
|---|---|---|---|
| 进 IEEE Xplore + 冲学生论文竞赛 | **Full paper** | `latex/full_paper.pdf` | 4 页上限（参考文献不计），必须至少一名作者注册并付费 |
| 未组到团队时的备选 | Abstract only | `latex/abstract_only.pdf` | 2 页上限，400–600 词；**不能转全文，不进 IEEE Xplore** |

**建议**：若能在 2026-12-22 前凑齐至少 3 名学生作者，直接走 Full paper + Student Paper Competition；否则走 Abstract only，不浪费团队时间。

## 4. 作者与格式要求

- 全文：至少 3 名学生作者，第一作者为学生，**导师不列入作者列表**（按团队约定冲学生奖）
- 摘要：2 人，学生 Fanjun Ding + 导师 Xiaohui Huang
- 英文、Times New Roman 10/11/12 pt、单倍行距
- 全文 ≤4 页（参考文献不计）；摘要 2 页、400–600 词、最多 2 图
- **提交前必须把 `full_paper.tex` 中的 `Second Student` / `Third Student` 替换为真实姓名**

## 5. 投稿系统操作步骤

1. 登录 IGARSS 2027 投稿系统，选择 **Full paper** 或 **Abstract only**。
2. 填写标题、作者、单位、邮箱；作者顺序与 PDF 完全一致。
3. 选择最匹配的主题：**A.6 Digital Twins**（首选）或 **D.3 Data and Society / VGI**（次选）。
4. 上传对应 PDF（不要上传 `.tex`；源码留在 GitHub）。
5. 如冲学生奖，选择 **Student Paper Competition**，并确认第一作者为学生、注册、到场、亲自报告。
6. 在系统 AI 披露栏粘贴 `ai_disclosure.txt` 中的英文文本；如投稿系统无此栏，按会议要求放入致谢。
7. 记录稿号，后续通过 Check Status 查看状态。

## 6. AI 使用披露

可复制的英文文本见 [`ai_disclosure.txt`](ai_disclosure.txt)。要点：

- 使用 WorkBuddy AI 进行语言润色和 Python 代码生成辅助；
- 所有数值由 SUMO 仿真与仓库脚本生成并由作者复核；
- 作者对全部内容负全责；
- AI 工具不作为作者列出。

IGARSS 2027 明确声明严格遵循 IEEE 会议投稿政策中的 AI 生成内容披露要求，请勿省略。

## 7. 数据与代码可用性

原始数据、逐车轨迹、路线、结果表与代码均已归档：

- [`data_materials/`](data_materials/)：数据材料导航与核心结果文件
- [`data/`](data/)：44 MB 原始 SUMO 数据（路网、OSM、路线、tripinfo、vehroute 真值）
- [`output/`](output/)：全部分析图表与统计结果

论文中所有数字均可由仓库脚本复现。**禁止将已被替换的示意曲线数字（MAPE 25.4%→20.3%、ERR20 63%）写回论文或宣传材料。**

## 8. 提交前最后检查

完整勾选清单见 [`SUBMISSION_CHECKLIST.md`](SUBMISSION_CHECKLIST.md)。重点：

- [ ] 替换全部作者占位符
- [ ] 确认投稿类型与页数
- [ ] 确认图表为真实数据版本
- [ ] 粘贴 AI 披露
- [ ] 至少一名作者完成注册
- [ ] 保存投稿回执与稿号
