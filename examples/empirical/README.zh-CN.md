# 参考数据案例

[English](README.md) | [中文](README.zh-CN.md)

本目录在随包的 `examples/primates.fasta` 比对（12 个分类单元、898 个比对位点）上运行完整的 BeastXPy 工作流。这些序列来自 BEAST 随发行版附带的 `examples/Data/Primates_two_partition.nex`（BEAST 1.10.4 / BEAST X 10.5.0，charset 1-449 与 450-898），转换为 FASTA 后十二个序列逐字符一致（含 gap）；没有生成新的实证数据，也没有下载任何数据。

两个标定（Catarrhini 25-30 Ma、Homininae 6-8 Ma）是为走通标定路径而设的演示区间；配置里把它们标为 `fossil`/`literature` 只是溯源元数据，它们**不是**经过审阅的古生物学约束集。不要把它们当作生物学定年约束复用。

**用途定位。** 这是一次工作流与可复现性演示。它不是关于灵长类分歧时间的生物学推断，也不是发表级分析。该比对是一份很短的教程比对，链长也是为可复现演示而选择的；记录的 `assess` 判定为 `pass`，但这只表示没有越过所配置的诊断阈值。

## 文件

| 文件 | 内容 |
|---|---|
| `config_primates_reference.yaml` | 两个分区（各为 HKY+G）、严格钟、Yule 树先验、两个演示标定 |
| `results/config.yaml` | 记录的那次运行所用的确切配置 |
| `results/generated.xml` | 由 `generate --beast-validate` 产出的 BEAST XML |
| `results/generated.fingerprint.json` | 该文档的 Gate-3 记录（`status=passed`、`mode=beagle`） |
| `results/generated_methods.tex` | 依据校验结果写出的 LaTeX 方法段落 |
| `results/beastxpy.lock` | 环境锁（jar、Java、BEAGLE、依赖） |
| `results/assessment.json` | `assess` 信封（ESS、PSRF、ASDSF、判定） |
| `results/report.html`、`results/report.json` | 自包含报告及其机器可读信封 |
| `results/case_study_summary.json` | 命令、退出码、耗时与运行后评估摘要 |
| `results/raw/seed_<n>/` | 每个种子的原始 trace、tree、run.log 与 run_meta.json（当前证据） |
| `results-0.1.0-historical/` | 被取代的 0.1.0 历史结果，保留用于对照 |

**路径说明。** `results/config.yaml` 是 `examples/empirical/config_primates_reference.yaml`（记录的那次运行所用配置）的逐字副本。比对路径按配置文件所在目录解析，其中的 `file: ../primates.fasta` 是为 `examples/empirical/` 位置写的。请直接调用 `examples/empirical/` 下的正式配置（`tools/run_reference_case.py` 就是这么做的），而不要调用 `results/` 下的副本：从那里解析，`../primates.fasta` 会指向不存在的 `examples/empirical/primates.fasta`。

`results/` 由以下命令产出：

```
export JAVA_HOME=/path/to/jdk-17
export BEASTX_BEAGLE_1_10_4_LIB=/path/to/beagle-3.1.x/lib
python tools/run_reference_case.py \
    --workdir validation_runs/primates_reference \
    --results examples/empirical/results
```

该脚本拒绝编造诊断：若某个统计量无法计算，运行后评估 JSON 会记录 `not_computable` 并给出原因，摘要照抄该值。

## 记录结果（2026-12-21）

BeastXPy v0.1.3、BEAST X 10.5.0、BEAGLE 4.0.1、JDK 17.0.20.1、Python 3.11.0、Linux x86_64；四个种子并行，2,000,000 步，两个分区（各为 HKY+G）、严格钟、Yule 先验与两个演示标定。

| 指标 | 结果 |
|---|---|
| `assess` 判定 | `pass`（ESS 200、PSRF 1.01 阈值） |
| 抽样 / 烧入 | 每条链记录 2,001 个；烧入 200 个（10%）；保留 1,801 个 |
| 每条链最小 ESS | 645.4 / 611.2 / 431.4 / 730.9 |
| 最大经典 split R-hat | 1.00192（全部参数）；posterior 为 1.00033 |
| 最大秩归一化 split R-hat | 1.00196（全部参数）；posterior 为 1.00036 |
| ASDSF | 0.000130 |
| 根高（seed 1） | 中位数 49.90，95% HPD [41.58, 58.95] |
| Catarrhini tmrca（seed 1） | 中位数 26.10，95% HPD [25.25, 27.80] |
| Homininae tmrca（seed 1） | 中位数 7.56，95% HPD [7.20, 8.07] |
| MCMC 墙钟时间 / 总计 | 81.38 s / 91.0 s |

数字来自 `results/assessment.json` 与 `results/case_study_summary.json`；四条链使用种子 1--4，lock 从每个种子的 `run_meta.json` 读取并记录该种子集合。

这是参考数据上的工作流演示，不是生物学定年结果。

## 与 BEAUti 的后验对照

独立的 BEAUti 后验对照需要运行 BEAUti，而 BEAUti 是图形界面程序；本仓库的校验环境既没有显示器，也没有 BEAUti 自动化。这里改为检查 `tests/golden/beauti_reference/` 与 `tests/test_beauti_reference.py` 中 XML 惯例的结构等价性（逐元素、逐属性，每一个有意差异都已有记录）。后验摘要的对照仍未完成，已列入 `docs/zh/limitations.md`；此处不作宣称。
