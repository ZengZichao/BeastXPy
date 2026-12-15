# 命令行参考

[English](../en/cli.md) | [中文](cli.md)

每个命令都由 `beastxpy.main` 注册。下文的 flag、metavar 名称、默认值与必选性都来自响应 `--help` 的同一个参数解析器：必选参数不带方括号，可重复的参数写成 `PATH ...`，`--print` 保留解析器自己的 `{docker,apptainer}` 顺序。synopsis 是 `--help` 的阅读形式而非逐字拷贝，因此省略 `[-h]`，并按稳定的阅读顺序排列单个取值不带重复的 flag。`tests/test_docs.py` 会针对真实解析器检查这一对应关系。

全局选项：

```
beastxpy --help
beastxpy --version
```

默认退出码：0 成功，1 配置或用法错误，2 环境不可用，3 校验或判定失败。

本页目录：[assess](#beastxpy-assess) · [capabilities](#beastxpy-capabilities) · [check-data](#beastxpy-check-data) · [check-environment](#beastxpy-check-environment) · [compare](#beastxpy-compare) · [container](#beastxpy-container) · [diagnose](#beastxpy-diagnose) · [fingerprint](#beastxpy-fingerprint) · [generate](#beastxpy-generate) · [list-models](#beastxpy-list-models) · [lock](#beastxpy-lock) · [logcombine](#beastxpy-logcombine) · [methods](#beastxpy-methods) · [pipeline](#beastxpy-pipeline) · [quick](#beastxpy-quick) · [report](#beastxpy-report) · [reproduce](#beastxpy-reproduce) · [run](#beastxpy-run) · [trace](#beastxpy-trace) · [tree-annotate](#beastxpy-tree-annotate) · [validate](#beastxpy-validate) · [JSON 模式](#json-模式)

## 命令

### `beastxpy assess`

诊断 MCMC 输出：ESS/ACT/HPD、PSRF 与 ASDSF、算子、树摘要。仅作诊断。

**用法**

```
beastxpy assess [WORKDIR] [--workdir DIR] [--trace PATH ...] [--trees PATH ...] [--burnin FRACTION|SAMPLES|auto] [--ess MIN] [--psrf MAX] [--html PATH] [--strict] [--json PATH] [-q]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `WORKDIR` | `--` | 否（未给 `--trace` 时必填） |
| `--workdir` | `DIR` | 否（等同于 `WORKDIR` 位置参数） |
| `--trace` | `PATH` | 否（评估多条链时重复使用） |
| `--trees` | `PATH` | 否（与 `--trace` 同序、一一对应） |
| `--burnin` | `FRACTION`、`SAMPLES` 或 `auto` | 否 |
| `--ess` | `MIN` | 否 |
| `--psrf` | `MAX` | 否 |
| `--html` | `PATH` | 否 |
| `--strict` | `flag` | 否 |
| `--json` | `PATH` | 否 |
| `-q, --quiet` | `flag` | 否 |

**示例**

请先运行 `beastxpy run --config examples/config_basic.yaml --seeds 1,2 --workdir runs/demo`；PSRF 至少需要两个种子。

```
beastxpy assess runs/demo --json runs/demo/assessment.json
```

也可直接评估 BeastXPy 工作目录之外的 BEAST 日志：每个 `--trace` 是一条链（按 1..N 标号），`--trees` 提供对应的树日志用于 ASDSF：

```
beastxpy assess --trace seed_1.log --trace seed_2.log \
    --trees seed_1.trees --trees seed_2.trees --burnin auto
```

`WORKDIR` 既可以是 `beastxpy run` 写出的工作目录（其下为 `1/`、`seed_1/` 或 `chain_1/` 子目录），也可以是再往下一层、通过 `raw/`、`chains/`、`runs/` 或 `results/` 容器目录包含它的目录。因此 `examples/empirical/results` 与 `examples/empirical/results/raw` 完全等价。

`--burnin` 在所有命令中含义相同：整数表示每条链开头丢弃的样本数，`0.1` 这样的分数表示每条链丢弃 10%，`auto` 表示使用 Geweke 自动 burn-in。每条链的摘要行会回显解析结果（`burnin=20`），JSON 同时记录 `burnin_fraction` 与 `burnin_samples`。

**输出**

摘要输出到 stdout；--json 与 --html 写文件。仅作诊断。

**退出码**

0 通过或警告，1 --strict 下的警告，2 输入不可读，3 判定失败。

### `beastxpy capabilities`

打印功能 × BEAST 版本的支持矩阵，以及它覆盖的范围：BEAST 1.10.4 与 BEAST X 10.5.0 共有的模型子集，外加三项 BEAST X 独有功能（年龄统计量、氨基酸混合模型、树报告）。

**用法**

```
beastxpy capabilities [--beast-version {1.10.4,10.5.0,both}] [--json PATH] [-q]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--beast-version` | `{1.10.4,10.5.0,both}` | 否 |
| `--json` | `PATH` | 否 |
| `-q, --quiet` | `flag` | 否 |

**示例**

```
beastxpy capabilities
```

**输出**

对齐表格输出到 stdout，最后一行是清单里的 `scope:` 摘要；--json 写出信封，其中带有同样的 `scope` 块。

**退出码**

0 正常，2 清单缺失或无法解析。

### `beastxpy check-data`

对配置指向的数据与标定做预检。

**用法**

```
beastxpy check-data --config PATH [--ambiguity-threshold FRACTION] [--json PATH] [-q]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--config` | `PATH` | 是 |
| `--ambiguity-threshold` | `FRACTION` | 否 |
| `--json` | `PATH` | 否 |
| `-q, --quiet` | `flag` | 否 |

**示例**

```
beastxpy check-data --config examples/config_basic.yaml
```

**输出**

带位置与修复建议的发现项输出到 stdout；--json 写出信封。

**退出码**

0 通过，1 仅警告，2 发现错误。错误绝不降级。

### `beastxpy check-environment`

探测 Python、Java 与 BEAST jar。

**用法**

```
beastxpy check-environment
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|

**示例**

```
beastxpy check-environment
```

**输出**

解析到的 Java、jar 与 Python 输出到 stdout。

**退出码**

0 成功，1 配置或用法错误，2 环境不可用，3 校验或判定失败。

### `beastxpy compare`

用真实 PS/SS 运行按边际似然比较模型；缺少 BEAGLE 时失败关闭。

`--path-steps` 默认 8——这是快速估计并会打印一次性警告；发表级结果请至少用 50。每个模型的 `--timeout` 默认 86400 秒（24 小时）。

**用法**

```
beastxpy compare --configs PATH [PATH ...] --method {stepping-stone,path-sampling} --workdir DIR [--seeds 1,2] [--parallel N] [--chain-length N] [--path-steps N] [--path-scheme {linear,oneSidedBeta,beta,betaQuantile,sigmoid}] [--log-every N] [--beast-version {1.10.4,10.5.0}] [--beagle-dir DIR] [--beagle-threads N] [--timeout SECONDS] [--csv PATH] [--html PATH] [--json PATH] [-q]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--configs` | `PATH` | 是 |
| `--method` | `{stepping-stone,path-sampling}` | 是 |
| `--workdir` | `DIR` | 是 |
| `--seeds` | `1,2` | 否 |
| `--parallel` | `N` | 否（每个模型的种子并发执行） |
| `--chain-length` | `N` | 否 |
| `--path-steps` | `N` | 否 |
| `--path-scheme` | `{linear,oneSidedBeta,beta,betaQuantile,sigmoid}` | 否 |
| `--log-every` | `N` | 否 |
| `--beast-version` | `{1.10.4,10.5.0}` | 否 |
| `--beagle-dir` | `DIR` | 否 |
| `--beagle-threads` | `N` | 否 |
| `--timeout` | `SECONDS` | 否 |
| `--csv` | `PATH` | 否 |
| `--html` | `PATH` | 否 |
| `--json` | `PATH` | 否 |
| `-q, --quiet` | `flag` | 否 |

**示例**

需要原生 BEAGLE；运行本身需要数分钟。

```
beastxpy compare --configs examples/config_subst_jc69.yaml examples/config_subst_gtr.yaml --method stepping-stone --workdir compare_runs
```

**输出**

表格输出到 stdout；--json/--csv/--html 写文件。

**退出码**

0 已比较，1 参数错误，2 环境不可用，3 不可比或 BEAST 失败。

### `beastxpy container`

逐字节原样打印随附的 Docker 或 Apptainer 定义。

**用法**

```
beastxpy container --print {docker,apptainer}
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--print` | `{docker,apptainer}` | 是 |

**示例**

```
beastxpy container --print docker
```

**输出**

定义文件的原始字节输出到 stdout；不执行构建。

**退出码**

0 已打印，1 缺少 --print，2 定义不可用。

### `beastxpy diagnose`

标定诊断（模型检查细节），可选敏感性扫描。

**用法**

```
beastxpy diagnose --config CONFIG [--output-dir OUTPUT_DIR] [--report REPORT] [--sensitivity] [--no-visualize]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--config` | `CONFIG` | 是 |
| `--output-dir` | `OUTPUT_DIR` | 否 |
| `--report` | `REPORT` | 否 |
| `--sensitivity` | `flag` | 否 |
| `--no-visualize` | `flag` | 否 |

**示例**

```
beastxpy diagnose --config examples/config_advanced.yaml --output-dir diagnostics
```

**输出**

标定发现项输出到 stdout，可选生成图文件。

**退出码**

0 成功，1 配置或用法错误，2 环境不可用，3 校验或判定失败。

### `beastxpy fingerprint`

打印分析指纹、内容指纹与数据摘要。

**用法**

```
beastxpy fingerprint --config CONFIG [--output OUTPUT]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--config` | `CONFIG` | 是 |
| `--output`、`--out` | `OUTPUT` | 否 |

**示例**

```
beastxpy fingerprint --config examples/config_basic.yaml
```

**输出**

指纹输出到 stdout，可选 JSON 文件。

**退出码**

0 成功，1 配置或用法错误，2 环境不可用，3 校验或判定失败。

### `beastxpy generate`

从 YAML 配置生成 BEAST 1 XML；加 `--beast-validate` 才运行 Java 校验。

**用法**

```
beastxpy generate --config CONFIG [--output OUTPUT] [--beast-validate] [--allow-unvalidated] [--no-data-check] [--allow-custom-fragments] [--beast-version {1.10.4,10.5.0,both}] [--force]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--config` | `CONFIG` | 是 |
| `--output`、`--out` | `OUTPUT` | 否 |
| `--beast-validate` | `flag` | 否 |
| `--allow-unvalidated` | `flag` | 否 |
| `--no-data-check` | `flag` | 否 |
| `--allow-custom-fragments` | `flag` | 否 |
| `--beast-version` | `{1.10.4,10.5.0,both}` | 否 |
| `--force` | `flag` | 否 |

**示例**

```
beastxpy generate --config examples/config_basic.yaml --output out.xml --beast-validate
```

**输出**

未给 --output（或其别名 --out）时 XML 写到 stdout；检查进度写到 stderr。

**退出码**

0 成功，1 配置或用法错误，2 环境不可用，3 校验或判定失败。

### `beastxpy list-models`

列出已注册的模型、分子钟、树先验与分布。

**用法**

```
beastxpy list-models
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|

**示例**

```
beastxpy list-models
```

**输出**

表格输出到 stdout。

**退出码**

0 成功，1 配置或用法错误，2 环境不可用，3 校验或判定失败。

### `beastxpy lock`

写出环境锁：摘要、配置哈希与种子。未给 `--seeds` 时从 `--workdir/<seed>/run_meta.json` 读取真实种子；两者都没有时锁记录 `seed_scope: unverified` 且不写种子，不虚构 seed 1。

**用法**

```
beastxpy lock --config PATH --output PATH [--beast-version {1.10.4,10.5.0}] [--seeds 1,2,3] [--workdir DIR] [--beagle-lib DIR] [--beagle-threads N] [--json PATH] [-q]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--config` | `PATH` | 是 |
| `--output`、`--out` | `PATH` | 是 |
| `--beast-version` | `{1.10.4,10.5.0}` | 否 |
| `--seeds` | `1,2,3` | 否 |
| `--workdir` | `DIR` | 否 |
| `--beagle-lib` | `DIR` | 否 |
| `--beagle-threads` | `N` | 否 |
| `--json` | `PATH` | 否 |
| `-q, --quiet` | `flag` | 否 |

**示例**

```
# after `run --seeds 1,2 --workdir runs/demo`, let the lock read the real seeds:
beastxpy lock --config examples/config_basic.yaml --output beastxpy.lock --workdir runs/demo
```

**输出**

在 --output 写出封存的 JSON 锁；不含路径或凭据。

**退出码**

0 锁已写出，1 参数错误或配置不可读，2 写入失败。

### `beastxpy logcombine`

合并多个种子的 trace 日志或树日志。`--burnin` 与其他命令含义相同：整数表示从每份输入日志开头丢弃的行数，`0.1` 这样的分数表示每份输入日志的 10%，`auto` 在合并日志时不可用（它需要针对单条链做探测）。

**用法**

```
beastxpy logcombine --logs LOGS [LOGS ...] --output OUTPUT [--burnin SAMPLES|FRACTION] [--resample RESAMPLE] [--strip] [--beast-version {1.10.4,10.5.0}]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--logs` | `LOGS` | 是 |
| `--output`、`--out` | `OUTPUT` | 是 |
| `--burnin` | `SAMPLES`、`FRACTION` | 否 |
| `--resample` | `RESAMPLE` | 否 |
| `--strip` | `flag` | 否 |
| `--beast-version` | `{1.10.4,10.5.0}` | 否 |

**示例**

请先运行 `beastxpy run --config examples/config_basic.yaml --seeds 1,2 --workdir runs/demo`。

```
beastxpy logcombine --logs runs/demo/1/seed_1_trace.log runs/demo/2/seed_2_trace.log --output combined.log
```

**输出**

在 --output 写出合并日志。命令会回显解析后的 burn-in（`burn-in: 50 rows per input log`）；若给的是分数，还会多一行算式（`burn-in source: 10% of the shortest input log (501 rows) = 50 rows per file`）。

**退出码**

0 成功，1 配置或用法错误，2 环境不可用，3 校验或判定失败。

### `beastxpy methods`

生成 LaTeX 方法段落。

**用法**

```
beastxpy methods --config CONFIG [--output OUTPUT]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--config` | `CONFIG` | 是 |
| `--output`、`--out` | `OUTPUT` | 否 |

**示例**

```
beastxpy methods --config examples/config_basic.yaml
```

**输出**

LaTeX 段落输出到 stdout。

**退出码**

0 成功，1 配置或用法错误，2 环境不可用，3 校验或判定失败。

### `beastxpy pipeline`

写出 Snakemake 或 Nextflow 流水线。

**用法**

```
beastxpy pipeline --config CONFIG [--type {snakemake,nextflow}] [--output-dir OUTPUT_DIR]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--config` | `CONFIG` | 是 |
| `--type` | `{snakemake,nextflow}` | 否 |
| `--output-dir`、`--outdir`、`--out` | `OUTPUT_DIR` | 否 |

**示例**

```
beastxpy pipeline --config examples/config_basic.yaml --type snakemake --output-dir pipeline
```

**输出**

在 `--output-dir`（不存在时自动创建）下写出流水线文件：`--type snakemake` 写出 `Snakefile`，`--type nextflow` 写出 `main.nf`；YAML 配置同时复制到该目录，使其自包含。若把它指向一个 `.smk` / `.nf` 文件，则只写出该文件，不复制配置。CLI 只为流水线文件打印 `wrote <path>`。

**退出码**

0 成功，1 配置或用法错误，2 环境不可用，3 校验或判定失败。

### `beastxpy quick`

无需先写 YAML 的单分区生成。链长默认 1,000,000，并不是一个生产级长链默认值。

**用法**

```
beastxpy quick --alignment ALIGNMENT [--tree-prior TREE_PRIOR] [--subst-model SUBST_MODEL] [--clock-model CLOCK_MODEL] [--calibration-yaml CALIBRATION_YAML] [--chain-length CHAIN_LENGTH] [--name NAME] [--output OUTPUT] [--beast-version {1.10.4,10.5.0}] [--beast-validate] [--allow-unvalidated] [--force]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--alignment` | `ALIGNMENT` | 是 |
| `--tree-prior` | `TREE_PRIOR` | 否 |
| `--subst-model` | `SUBST_MODEL` | 否 |
| `--clock-model` | `CLOCK_MODEL` | 否 |
| `--calibration-yaml` | `CALIBRATION_YAML` | 否 |
| `--chain-length` | `CHAIN_LENGTH` | 否 |
| `--name` | `NAME` | 否 |
| `--output`、`--out` | `OUTPUT` | 否 |
| `--beast-version` | `{1.10.4,10.5.0}` | 否 |
| `--beast-validate` | `flag` | 否 |
| `--allow-unvalidated` | `flag` | 否 |
| `--force` | `flag` | 否 |

**示例**

```
beastxpy quick --alignment examples/primates.fasta --subst-model hky --output quick.xml
```

**输出**

与 generate 相同，配置由命令行参数构成。

**退出码**

0 成功，1 配置或用法错误，2 环境不可用，3 校验或判定失败。

### `beastxpy report`

为运行目录渲染单个离线 HTML 报告。

**用法**

```
beastxpy report WORKDIR --output PATH [--workdir WORKDIR] [--lang {en,zh}] [--include-config] [--assessment PATH] [--ess-threshold N] [--no-plot] [--json PATH] [-q]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `WORKDIR` | `--` | 是 |
| `--workdir` | `WORKDIR` | 否（等同于 `WORKDIR` 位置参数） |
| `--output`、`--out` | `PATH` | 是 |
| `--lang` | `{en,zh}` | 否 |
| `--include-config` | `flag` | 否 |
| `--assessment` | `PATH` | 否 |
| `--ess-threshold` | `N` | 否 |
| `--no-plot` | `flag` | 否 |
| `--json` | `PATH` | 否 |
| `-q, --quiet` | `flag` | 否 |

**示例**

请先运行 `beastxpy run --config examples/config_basic.yaml --workdir runs/demo`。

```
beastxpy report runs/demo --output runs/demo/report.html --lang zh
```

`WORKDIR` 接受与 `assess` 相同的布局：`beastxpy run` 写出的目录（其下为 `1/`、`seed_1/` 或 `chain_1/` 子目录），或再往下一层、通过 `raw/`、`chains/`、`runs/` 或 `results/` 容器目录包含它的目录。评估 JSON 在你传入的那个目录里查找（`assessment.json`、`assess.json` 或 `beastxpy.assessment.json`），`--assessment PATH` 可以覆盖。若某份评估记录的种子与找到的链不匹配，报告会说明文件找到了但未使用（`assessment: found but not used (it does not describe this workdir)`），而不是引用它的判定。

**输出**

单个自包含 HTML 文件；--json 写出同样的数据。

**退出码**

0 已写出，1 参数或写入失败，2 工作目录不可用。

### `beastxpy reproduce`

逐字段验证锁（`--check`）或重放（`--run`）。`--run` 时每个种子的 `--timeout` 默认 86400 秒（24 小时）。

**用法**

```
beastxpy reproduce --lock PATH (--check | --run) [--config PATH] [--workdir DIR] [--beagle-lib DIR] [--beagle-threads N] [--timeout SECONDS] [--json PATH] [-q]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--lock` | `PATH` | 是 |
| `--check` | `flag` | 是，`--check`/`--run` 二选一 |
| `--run` | `flag` | 是，`--check`/`--run` 二选一 |
| `--config` | `PATH` | 否 |
| `--workdir` | `DIR` | 否 |
| `--beagle-lib` | `DIR` | 否 |
| `--beagle-threads` | `N` | 否 |
| `--timeout` | `SECONDS` | 否 |
| `--json` | `PATH` | 否 |
| `-q, --quiet` | `flag` | 否 |

**示例**

请先运行 `beastxpy lock --config examples/config_basic.yaml --output beastxpy.lock`。

```
beastxpy reproduce --lock beastxpy.lock --check --config examples/config_basic.yaml
```

**输出**

逐字段比对输出到 stdout；--run 重新执行 BEAST。

**退出码**

0 匹配或已运行，1 参数错误，2 不一致，3 锁损坏或被篡改。

### `beastxpy run`

在种子矩阵上运行 BEAST；需要原生 BEAGLE。若探测不到原生 BEAGLE 库，运行会在创建任何种子目录之前被拒绝：退出码 2，并打印一行给出修复方法（`BEASTX_BEAGLE_<tag>_LIB` 与 `beastxpy check-environment`）；`--allow-no-beagle` 是显式的逃生开关，用于 JVM 通过其他途径找到该库的情形。每个种子的 `--timeout` 默认 86400 秒（24 小时）；长时间分歧时间分析可调高或放到后台运行。探测到的 BEAGLE 目录会自动暴露给 BEAST 进程（`-Djava.library.path` 加动态链接器路径）。`--java-only` 对应 BEAST 的 `-java` 开关；因为 BEAST 自带的纯 Java BEAGLE 从未实现位点对数似然入口，所以对任何含 `<treeLikelihood>` 的文档（也就是 BeastXPy 产出的全部文档），`--java-only` 都会在启动前被拒绝，退出码 1。

**用法**

```
beastxpy run --config CONFIG [--workdir WORKDIR] [--outdir DIR] [--seeds SEEDS] [--parallel N] [--beast-version {1.10.4,10.5.0}] [--timeout TIMEOUT] [--resume] [--rerun-successful] [--checkpoint-every CHECKPOINT_EVERY] [--java-only] [--beagle-threads N] [--allow-no-beagle] [--no-data-check] [--allow-custom-fragments] [--force]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--config` | `CONFIG` | 是 |
| `--workdir`、`--outdir` | `WORKDIR` | 否 |
| `--seeds` | `SEEDS` | 否 |
| `--parallel` | `N` | 否（默认 1；按种子并发执行） |
| `--beast-version` | `{1.10.4,10.5.0}` | 否 |
| `--timeout` | `TIMEOUT` | 否 |
| `--resume` | `flag` | 否 |
| `--rerun-successful` | `flag` | 否 |
| `--checkpoint-every` | `CHECKPOINT_EVERY` | 否 |
| `--java-only` | `flag` | 否 |
| `--beagle-threads` | `N` | 否（交给 BEAST 的 BEAGLE 线程数，记录在 `run_meta.json` 中） |
| `--allow-no-beagle` | `flag` | 否（即使探测不到原生 BEAGLE 库也启动 BEAST） |
| `--no-data-check` | `flag` | 否 |
| `--allow-custom-fragments` | `flag` | 否（把 `custom_fragments` 拼进实际执行的 XML） |
| `--force` | `flag` | 否 |

**示例**

```
beastxpy run --config examples/config_basic.yaml --workdir runs/demo --seeds 1,2
```

**输出**

每个种子在工作目录下生成一个子目录。

**退出码**

0 全部种子成功；1 预检失败（含 `--java-only` 拒绝）或任一种子失败；2 没有可用的 Java、jar 或原生 BEAGLE 库，因此根本没有开始运行。

### `beastxpy trace`

纯 Python 的 trace 文件统计：ESS、ACT、HPD。

**用法**

```
beastxpy trace --log LOG [--burnin SAMPLES|FRACTION|auto] [--ess-threshold ESS_THRESHOLD] [--plot PLOT] [--json]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--log` | `LOG` | 是 |
| `--burnin` | `SAMPLES`、`FRACTION`、`auto` | 否 |
| `--ess-threshold` | `ESS_THRESHOLD` | 否 |
| `--plot` | `PLOT` | 否 |
| `--json` | `flag` | 否 |

**示例**

请先运行 `beastxpy run --config examples/config_basic.yaml --workdir runs/demo`。

```
beastxpy trace --log runs/demo/1/seed_1_trace.log --burnin 0.1
```

**输出**

统计表输出到 stdout，可选图与 JSON。第一行会回显解析后的 burn-in 以及对应的请求：`burnin: 50 samples (removed inside every chain; clamped to keep 2 samples) [requested 10% of each chain]`。

**退出码**

0 成功，1 配置或用法错误，2 环境不可用，3 校验或判定失败。

### `beastxpy tree-annotate`

为树日志标注 clade 支持度。`--burnin` 与其他命令含义相同，以树为单位：整数表示从日志开头丢弃的树数，`0.1` 这样的分数表示每个树集丢弃 10%，`auto` 不可用（树注释没有 Geweke 探测）。注意：`--heights ca`（共同祖先高度）需要 Java TreeAnnotator；在 `--python-only` 或找不到可用 jar 时会被拒绝。

**用法**

```
beastxpy tree-annotate --trees TREES --output OUTPUT [--heights {keep,median,mean,ca}] [--burnin TREES|FRACTION] [--limit LIMIT] [--python-only] [--tip-dates FILE] [--heterochronous] [--beast-version {1.10.4,10.5.0}]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--trees` | `TREES` | 是 |
| `--output`、`--out` | `OUTPUT` | 是 |
| `--heights` | `{keep,median,mean,ca}` | 否 |
| `--burnin` | `TREES`、`FRACTION` | 否 |
| `--limit` | `LIMIT` | 否 |
| `--python-only` | `flag` | 否 |
| `--tip-dates` | `FILE` | 否 |
| `--heterochronous` | `flag` | 否 |
| `--beast-version` | `{1.10.4,10.5.0}` | 否 |

**示例**

请先运行 `beastxpy run --config examples/config_basic.yaml --workdir runs/demo`。

```
beastxpy tree-annotate --trees runs/demo/1/seed_1_tree.log --output tree.tre
```

**输出**

在 --output 写出标注后的树文件。命令会回显 `burn-in: 50 trees`；若给的是分数，还会多一行 `burn-in source:` 说明算式（`10% of 501 trees = 50 trees`）。

**退出码**

0 成功，1 配置或用法错误，2 环境不可用，3 校验或判定失败。

### `beastxpy validate`

校验已有 XML；`--beast` 追加 Java 校验。

**用法**

```
beastxpy validate --xml XML [--beast] [--beast-version {1.10.4,10.5.0,both}] [--allow-unvalidated]
```

**参数**

| 参数 | 取值 | 必填 |
|---|---|---|
| `--xml` | `XML` | 是 |
| `--beast` | `flag` | 否 |
| `--beast-version` | `{1.10.4,10.5.0,both}` | 否 |
| `--allow-unvalidated` | `flag` | 否 |

**示例**

请先运行 `beastxpy generate --config examples/config_basic.yaml --output out.xml`。

```
beastxpy validate --xml out.xml --beast
```

**输出**

发现项输出到 stdout；不修改 XML。

**退出码**

0 成功，1 配置或用法错误，2 环境不可用，3 校验或判定失败。

## JSON 模式

| 命令 | `schema_version` |
|---|---|
| `assess` | `beastxpy.assessment/v1` |
| `check-data` | `beastxpy.datacheck/v1` |
| `report` | `beastxpy.report/v1` |
| `compare` | `beastxpy.compare/v1` |
| `lock` | `beastxpy.lock/v1` |
| `reproduce` | `beastxpy.reproduce/v1` |
| `capabilities` | `beastxpy.capabilities/v1` |

权威映射位于 `beastxpy/_contracts.py`。
