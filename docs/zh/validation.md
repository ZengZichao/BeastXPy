# 校验

[English](../en/validation.md) | [中文](validation.md)

BeastXPy 有四道检查。每道回答不同的问题，这个区别在读结果时很重要。

| 检查 | 问题 | 引擎 |
|---|---|---|
| 配置检查 | YAML 是否是合法且自洽的分析？ | 纯 Python |
| XML 结构检查 | 生成的 XML 结构上是否是合法 BEAST 1？ | 纯 Python |
| 模型检查 | 标定是否可用且不矛盾？ | 纯 Python |
| Java 校验 | 官方 BEAST jar 是否接受并实例化？ | Java |

（BEAST：Drummond & Rambaut 2007、Drummond 等 2012——见 [references](references.md)。）

## 第 1 步 —— 读懂每一道检查的输出

`beastxpy generate --config demo.yaml --output demo.xml --beast-validate` 在 stderr 上每道检查打印一行。以下是[快速上手](quickstart.md)演示配置的真实输出：

```
Config check (parse-time, before generation): demo.yaml
Config check: OK
XML structure check: OK (0 warning(s), 0 error(s))
Model check: OK (4 finding(s))
  Model check [info] LOGNORMAL_LOG_SPACE_MEAN calibration root: calibration 'root' does not set meanInRealSpace in the YAML, so BeastXPy writes meanInRealSpace="false" and BEAST reads mean=3.4 and stdev=0.5 in log space. (BEAST 1.10.4's logNormalPrior parser defaults meanInRealSpace to false when the attribute is omitted - LogNormalDistributionModelParser reads getAttribute(MEAN_IN_REAL_SPACE, false) - so the generated document and a hand-written document without the attribute mean the same thing.) With offset 0 the actual prior median is 29.96 and the 95% interval is [11.25, 79.84]. Set parameters.meanInRealSpace: true if you intended mean to be the real-space mean (e.g. a date in Ma).
  Model check [info] AUTO_PRIOR clock.rate: automatic prior applied: clock.rate ~ oneOnXPrior (BeastXPy convention); override under parameter_priors
  Model check [info] AUTO_PRIOR frequencies: automatic prior applied: frequencies ~ uniformPrior(lower=0, upper=1) (BeastXPy convention); override under parameter_priors
  Model check [info] AUTO_PRIOR yule.birthRate: automatic prior applied: yule.birthRate ~ logNormalPrior(mean=2, stdev=1.5, offset=0.0, meanInRealSpace=false) (BEAUti-1.10.4 convention); override under parameter_priors
Java validation: BEAST 1.10.4: OK [mode=java-core (official parsers + project shim; legacy Java initial posterior evaluated; no native likelihood); tree_likelihood_rule_source=shim]
  WARNING: this was NOT a native-BEAGLE validation: mode=java-core (official parsers + project shim; legacy Java initial posterior evaluated; no native likelihood); tree_likelihood_rule_source=shim. Only the `beagle` mode uses the full official parser set with a native initial likelihood/posterior; install native BEAGLE and re-run for that stronger evidence.
```

解读要点：

* `Model check [info]` 是提示而不是错误：它如实说明对数尺度标定均值的实际含义，并逐一列出 BeastXPy 自动添加的先验（可在 `parameter_priors` 中覆盖）。
* `Java validation` 行方括号里是实际使用的校验模式。在有原生 BEAGLE 的机器上，这里会显示 `[mode=beagle ...]`，WARNING 行消失，证据即完整的官方校验。

退出码 0 表示**每个被请求的检查都真实运行且通过**。退出码的区分：1 = 配置检查、XML 结构检查或模型检查失败，或配置错误；2 = Java 校验无法运行（缺 Java/jar）；3 = Java 校验运行且 BEAST 拒绝了文档。

XML 结构检查的元素名匹配**区分大小写**，因为 BEAST 的解析器注册表区分大小写。包含 `<TreeModel>` 的文档会以 `ELEMENT_CASE_MISMATCH` 被拒绝（该发现项会指出规范的 `<treeModel>`），而不是被静默接受。它还会按官方解析器生成的属性表检查属性：未知属性名、在 BEAST 要求整数/数值/布尔的地方给出无法解析的值、以及超出 BEAST 自身允许列表的取值，都会被拒绝——也就是 BEAST 本身会拒绝的那些文档。`beastxpy/data/xml_attributes.json` 保存两个 BEAST 版本的属性表，`tools/patch_xml_attributes.py` 从随包 jar 重新生成它，`python tools/patch_xml_attributes.py --check` 会在提交的表与 jar 漂移时失败。

## 第 2 步 —— 校验已有 XML

```
beastxpy validate --xml demo.xml --beast --beast-version 1.10.4
```

此时标签略有不同：`XML structure check` 是纯 Python 结构校验，`Java validation` 是 BEAST 校验。退出码：0 通过；1 结构错误；2 BEAST 校验无法运行；3 被 BEAST 拒绝。

## 第 3 步 —— 复现仓库自带矩阵

```
python tools/official_validate.py --matrix "examples/config_*.yaml" --mode java-core
python tools/validate_coverage.py
```

以上三步是日常用到的表层；本页其余部分解释 Java 校验的证据到底证明什么、不证明什么。

## Java 校验实际做了什么

`--beast-validate` 用 BEAST jar 执行 XML 解析、MCMC 对象构建，并计算一次有限的初始后验。`passed` 表示官方解析器接受了文档，模型图可以建起来。

底层结果有四种状态，而不是两种：`executed-pass`、`executed-fail`（BEAST 运行并拒绝）、`not-run`（校验根本没开始：超时、XML 缺失、校验器类缺失）与 `environment-missing`（没有可用的 Java 或 jar），每种都带原因。公开的 CLI/API 门面把 `environment-missing` 折叠进 `not-run`，但在 JSON 的 `raw_status` 与 `environment_error` 中保留区分，四态信息绝不会丢失。没运行过的检查绝不会被打印成 `OK`。

## 校验模式

Java 校验以本机支持的最强模式运行：

| 模式 | 做什么 | 似然使用的解析器 |
|---|---|---|
| `parse` | 只做 XML 解析检查 | 官方集合 + 项目 `treeLikelihood` shim（见下） |
| `instantiate` | 模型构建检查：解析 + 构建 MCMC 对象图，**并读取初始后验分数**；不要求原生 BEAGLE，似然核心由 jar 自行选择 | 官方 |
| `java-core` | Java 核心校验：解析 + 实例化 + 经项目 shim 计算初始后验 | 官方集合 + 项目 `treeLikelihood` shim（见下） |
| `beagle` | 似然库校验：解析 + 实例化 + 真实原生似然 | 官方 |

**`parse` 与 `java-core` 模式只把 `<treeLikelihood>` 子树替换成 BeastXPy 自带的解析器。** BEAST 内置的纯 Java BEAGLE 从不实现位点对数似然入口，因此改用旧版 Java 似然核心。该解析器属于校验工装，不是 BEAST 功能，也不是受支持的分析路径。它的语法规则逐行镜像两个随包 BEAST 版本的 `dr.evomodelxml.treelikelihood.BeagleTreeLikelihoodParser.rules`；反射测试（`tests/test_beast_validation.py::test_shim_syntax_rules_equal_official_parser`）会在两者偏离时失败。Java 校验还会在 environment 阶段与 JSON 结果中记录 `tree_likelihood_rule_source=shim` 或 `official`。镜像规则接受 `<branchModel>` 子元素，但 shim 无法计算它；此时会发出 `SHIM_BRANCH_MODEL` 警告并只使用 `<siteModel>`。`instantiate` 与 `beagle` 运行原样的官方解析器集合；只有 `beagle` 额外要求原生 hmsbeagle 库，所以原生 BEAGLE 校验才是更强的证据。选择按 BEAST 版本自动进行：能发现原生 hmsbeagle 库（`BEASTX_BEAGLE_<version>_LIB`、`BEASTX_BEAGLE_LIB`、`BEAGLE_HOME` 或 `BEAGLE_LIB`，每个还会追加 `/lib`、`/bin` 再试，或所选 jar 旁的 `beagle` 目录）时用 `beagle`，否则用 `java-core`。库存在但加载失败会被报告并改用较弱核心——不可用的 BEAGLE 是环境故障，不是生成 XML 的缺陷。

### 证据强度（一个声明到底意味着什么）

| 模式 | 解析器集合 | 似然 | 该证据支持的声明 |
|---|---|---|---|
| `parse` | 官方解析器；`treeLikelihood` 子树用项目 shim | 无 | XML 良构，元素/id 在解析阶段被接受，且 `treeLikelihood` 子树满足 shim 镜像的规则面 |
| `instantiate` | 完整官方解析器集合 | BEAST 自行选择的核心：JVM 能加载原生 BEAGLE 时用它，否则用内置 Java 核心（无法计算 `treeLikelihood`） | 官方解析器能构建 MCMC 对象图且初始后验分数有限；它不要求原生库，因此在没有原生库的机器上通过，是比 `beagle` 通过更弱的声明 |
| `java-core` | 官方解析器 + 项目自带的 `TreeLikelihood` shim | 旧版 Java 初始后验（项目 shim） | 模型图可以构建，shim 会计算一个初始 Java 后验；不覆盖官方 `treeLikelihood` 解析器、原生 BEAGLE 似然与 `branchModel` 语义 |
| `beagle` | 完整官方解析器集合 | 真实原生 hmsbeagle 似然 | 真实似然下的完整官方校验 |

`beastxpy capabilities` 中的每一行 “supported”、每条 reason 以及 README 中的每条声明，除非明确写出 `beagle`，否则指的都是 `java-core`。发布说明、报告或网页若声称“已用 BEAST X.Y 校验”，必须写明模式，并报告实际运行过的矩阵：平台 × BEAST 版本 × 示例配置数。下面的命令用来运行该矩阵；在记录下你所在平台的输出之前，它本身不是一个声明。

```
python tools/official_validate.py --matrix "examples/config_*.yaml" \
    --mode beagle --versions 1.10.4 10.5.0
```

`beastxpy capabilities` 会打印 `beastxpy/data/xml_spec.json` 中记录的每个 BEAST 版本的源 jar SHA-256，因此元素白名单过期与否可以与已安装的 BEAST 版本对照。

### 已记录的证据

以下矩阵于 2026-10-22 在本检出上实际运行（Linux x86_64、Temurin JDK 17.0.20.1、随包官方 jar；原生 BEAGLE 按各 BEAST 版本固定的源码归档构建）。每一行都覆盖完整的 `examples/config_*.yaml` 集合：

| BEAST 版本 | 模式 | 原生 BEAGLE | 通过示例数 |
|---|---|---|---|
| 1.10.4 | `beagle` | 3.1.2（源码构建，SHA-256 `dd872b48...`） | 16/16 |
| 10.5.0 | `beagle` | 4.0.1（源码构建，SHA-256 `9d258cd9...`） | 16/16 |

2026-12-21 用 BeastXPy v0.1.3、Linux x86_64、Python 3.11.0、JDK 17.0.20.1 以及由同一固定归档构建的 BEAGLE 3.1.2 / 4.0.1 重跑了这些矩阵。完整证据包（逐配置 stdout/stderr、生成的 XML、jar 与库的 SHA-256、实际 JVM 命令、退出码与 CSV）随仓库提供于 `validation_evidence/`：java-core 32/32 示例、每个 BEAST 版本的 native-beagle 16/16，以及 1.10.4 的 12/12 和 10.5.0 的 15/15 coverage 夹具。两行都是完整解析器 + 真实似然的校验。同一检出还通过了 `examples/coverage/` 中所有适用于该版本的覆盖夹具（BEAST 1.10.4 为 12/12，BEAST X 10.5.0 为 15/15；其中三个夹具仅适用于 10.5.0）。两行 `beagle` 记录均可重放：`tools/run_beagle_evidence.py` 下载固定版本的 BEAGLE 归档、校验 SHA-256、构建（4.0.1 用 CMake，3.1.2 用 autotools）、运行矩阵，并写出 `evidence.json`（命令、哈希、通过数）。CI 的 `beagle-evidence` job 在每次 push 时按 BEAST 版本各运行该脚本一次，并上传两个产物。自动构建需要 JDK；若检出路径含非 ASCII 字符，请在 ASCII 目录构建 3.1.2（其 autotools 的 `javac` 探测在 `LC_ALL=C` 下运行）。

仅 `java-core` 的运行是原生 BEAGLE 不可用时的回退：它实例化官方对象图，并通过项目 shim 计算一个旧版纯 Java 初始后验；如*证据强度*表所示，其证据弱于 `beagle` 行，且不覆盖官方 `treeLikelihood` 解析器或 `branchModel` 语义。

### BEAUti 惯例参照对照

金标准文件锁定的是本生成器的行为，不是外部真值。`tests/golden/beauti_reference/` 为三个代表性分析（JC69/严格钟/Yule、HKY+Gamma+UCLN 加一个标定、两个 GTR 分区）提供了手工誊录的参照子集。数值来自写 XML 模板的 BEAUti 1.10.4 option 类，并用 BEAST 源码树中 BEAUti 生成的 `examples/Benchmarks/benchmark1.xml` 交叉核对。`tests/test_beauti_reference.py` 逐元素、逐属性比较，并显式断言每一个有意差异：钟速率先验族、gamma 形状先验族、GTR 速率先验族、碱基频率先验族，以及标定的 `meanInRealSpace` 默认值。这些参照不是实时 BEAUti 输出（BEAUti 是图形界面，本环境无法无头导出），因此这是结构等价证据，不是后验对照。

### 参考数据案例（工作流演示）

`examples/empirical/` 在随包的 `examples/primates.fasta`（12 个分类单元、898 个比对位点；由 BEAST 随发行版的 `Primates_two_partition.nex` 转换为 FASTA，序列逐字符一致、含 gap）上跑完整流程。这不是新的实证研究，也不是生物学结论；它说明流水线能在参考数据上得到可复现、且未越过既定诊断阈值的结果。配置为两个分区（均为 HKY+G）、严格钟、Yule 树先验和两个标定区间（Catarrhini 25-30 Ma、Homininae 6-8 Ma，为演示值而非经审阅的化石约束）。四个种子，2,000,000 步，每 1,000 步记录：

```
export JAVA_HOME=/path/to/jdk-17
export BEASTX_BEAGLE_10_5_0_LIB=/path/to/beagle-4.0.1/lib
python tools/run_reference_case.py \
    --workdir validation_runs/primates_reference \
    --results examples/empirical/results \
    --beast-version 10.5.0 --seeds 1,2,3,4 --parallel 4
```

当前运行（BeastXPy v0.1.3、BEAST X 10.5.0、BEAGLE 4.0.1、JDK 17.0.20.1、Python 3.11.0、Linux x86_64，2026-12-21；锁从运行元数据记录种子 1--4，原始日志见 `examples/empirical/results/raw/`）：

| 指标 | 结果 |
|---|---|
| `assess` 判定 | `pass`（ESS 200、PSRF 1.01 阈值） |
| 链数 / 样本数 | 4 条链 × 2,001 个样本，10% burn-in（保留 1,801） |
| 每条链最小 ESS | 645.4 / 611.2 / 431.4 / 730.9 |
| 最大经典 split R-hat | 1.00192（全部参数）；posterior 为 1.00033 |
| 最大秩归一化 split R-hat | 1.00196（全部参数）；posterior 为 1.00036 |
| ASDSF | 0.000130 |
| 根高（种子 1） | 中位数 49.90，95% HPD [41.58, 58.95] |
| Catarrhini tmrca（种子 1） | 中位数 26.10，95% HPD [25.25, 27.80] |
| Homininae tmrca（种子 1） | 中位数 7.56，95% HPD [7.20, 8.07] |
| MCMC 墙钟时间 | 81.38 秒（四个种子并行） |
| 全流程时间 | 91.0 秒 |

后验摘要使用配置的树单位（标定偏移以 Ma 计）；它们只是演示，不是定年结论。0.1.0 历史表（最小 ESS 698.7、最大秩归一化 R-hat 1.00266、锁仅含种子 1）保留在 `examples/empirical/results-0.1.0-historical/`，不属于当前证据。先前的 0.1.2 证据可在 git 标签 `v0.1.2` 查看。产物（配置、生成 XML、锁、评估 JSON、HTML/JSON 报告、含命令/耗时的摘要，以及四个种子的原始 trace/tree/run 日志）在 `examples/empirical/results/`。这里不声称与实时 BEAUti 运行的后验对照；结构对照见上面的 BEAUti 一节。

### 模拟数据的端到端恢复

`tools/simulate_end_to_end.py` 是解析器矩阵在科学层面的配套实验：在已知根树（(A:0.03,B:0.05):0.05,C:0.05,D:0.05；A 采样于年龄 0.02，因此根高为 0.10）上模拟四分类单元 JC69 比对，严格钟速率固定为 1.0，运行两个独立种子，并检查根高的 95% HPD 是否包含 0.10。

```
python tools/simulate_end_to_end.py --out validation_runs/simulated_e2e \
    --beagle-lib /path/to/libhmsbeagle
```

本检出上记录的一次运行（2,000 位点、500,000 步、BEAST X 10.5.0 + 原生 BEAGLE 4.0.1，证据见 `validation_evidence/2026-12-21-simulation-strict/`）得到：

| 种子 | 根高 95% HPD | 中位数 | 是否包含 0.10 |
|---|---|---|---|
| 1 | [0.0853, 0.1023] | 0.0949 | 是 |
| 2 | [0.0848, 0.1025] | 0.0944 | 是 |

这次较短的运行在 `assess` 中以 200 的 ESS 阈值得出 `fail`：种子 2 的 `prior` ESS 为 184.5、`siteModel.alpha` 为 199.2（每条链最小 ESS 分别为 226.5 与 184.5）。脚本自身的通过标准只是 HPD 覆盖已知真值，不是收敛。推断使用 JC69+Gamma(4) 严格钟，而数据按无 gamma 位点异质性的 JC69 模拟，因此该研究是轻度模型错设下的连通性与偏差探测，不是生成模型下的覆盖率研究。

### 参数恢复研究（`--study recovery`）

同一脚本还能运行八分类单元的参数恢复研究：数据在不相关对数正态钟下模拟，树固定并含六个真实 clade；分支速率取对数正态（对数标准差为给定真值），并归一化到时间加权均值为 1。根年龄用 normal(1.05, 0.15) 先验标定，真值为 1.0。每个真值格子现在使用**两份独立模拟的比对**（每个格子的模拟种子不同并记录在汇总中），每份各跑 4 个 MCMC 种子、2,000 个位点与 1,000,000 步，因此一个格子是八条链，而不是同一份比对的八次视角：

```
python tools/simulate_end_to_end.py --study recovery \
    --out validation_runs/recovery --seeds 1,2,3,4 \
    --stdev-truth 0.3 --stdev-truth 0.15 \
    --beagle-lib /path/to/libhmsbeagle
```

本检出上记录的结果（BEAST X 10.5.0、原生 BEAGLE 4.0.1，每行 2 份独立模拟 × 4 个 MCMC 种子，证据见 `validation_evidence/2026-12-21-simulation-recovery/`）：

| ucld.stdev 真值 | 根年龄 HPD 覆盖 1.0 | ucld.stdev HPD 覆盖真值 | ucld.stdev 相对误差中位数 | 最小 ESS（任一链） | 真实 clade 支持度（最小） |
|---|---|---|---|---|---|
| 0.30 | 8/8 | 6/8（每个重复 3/4） | 0.207 | 9.2 | 0.966 |
| 0.15 | 8/8 | 8/8（每个重复 4/4） | 0.295 | 51.5 | 0.996 |

这些是 `recovery_summary.json` 的完整逐重复结果，不是挑选后的子集；ASDSF 未跨重复汇总。标定覆盖率合计 16/16 条链。六个真实 clade 中有三个（`A|B`、`C|D`、`G|H`）在每条记录链中的后验支持度均 ≥ 0.998；`E|F`、`A|B|C|D` 与 `E|F|G|H` 的最小值分别为 0.982、0.996 和 0.966，均出现在 0.30 重复中。这也说明 clade 支持度不等于拓扑恢复频率（未比较替代拓扑，也未估计跨独立模拟的频率）。每个重复都含低于 200 ESS 筛查阈值的 `ucld.stdev` 估计（格子最小值 9.2 与 51.5），0.30 格子还存在向上偏差（一个种子的后验远高于真值，为 0.892），因此所有 `assess` 判定为 `fail`，这些行仍属设计演示而非恢复表。要解释覆盖率或偏差，需要更长的链、更多重复并预先规定诊断阈值；脚本如实报告 ESS，而不是隐藏这一限制。

## `--allow-unvalidated`

它用于调试。在该选项下产出的结果会被标记为 `UNVALIDATED`，绝不会被打印成 `OK`。它不适用于自定义片段：拼接后的文档必须通过 Java 校验，否则拒绝生成。
