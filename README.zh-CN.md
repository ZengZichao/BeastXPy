# BeastXPy

[![CI](https://github.com/ZengZichao/BeastXPy/actions/workflows/ci.yml/badge.svg)](https://github.com/ZengZichao/BeastXPy/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/beastxpy)](https://pypi.org/project/beastxpy/)
[![Python](https://img.shields.io/pypi/pyversions/beastxpy)](https://pypi.org/project/beastxpy/)
[![License](https://img.shields.io/badge/license-MIT_%2B_LGPL--2.1-blue)](./LICENSE)
[![ORCID](https://img.shields.io/badge/ORCID-0000--0001--6553--970X-a6ce39?logo=orcid&logoColor=white)](https://orcid.org/0000-0001-6553-970X)

BeastXPy 用于生成、校验并诊断 **BEAST 1** 分歧时间分析。它把一份严格的 YAML 描述转成 BEAST XML，用随包分发的官方 BEAST 1.10.4 与 BEAST X 10.5.0 jar 校验该文档（Java 校验；各模式分别证明了什么见[“验证”](#验证)），运行种子矩阵，并如实报告 MCMC 输出呈现出的样子。

版本 0.1.3。需要 Python 3.10+。

## 安装

```bash
python -m pip install beastxpy
beastxpy --version
```

两个 BEAST jar 随包提供，因此 Java 校验无需另外安装 BEAST。校验与运行需要 JDK（`JAVA_HOME`）；真实似然需要原生 BEAGLE（`BEASTX_BEAGLE_1_10_4_LIB`、`BEASTX_BEAGLE_10_5_0_LIB`）。若从源码检出工作，改在该目录运行 `python -m pip install .`。分步安装说明见 [docs/zh/installation.md](docs/zh/installation.md)。

## 六命令工作流

```bash
beastxpy generate --config examples/config_subst_jc69.yaml --output out.xml --beast-validate
beastxpy check-data --config examples/config_subst_jc69.yaml
beastxpy run --config examples/config_subst_jc69.yaml --workdir runs/demo --seeds 1,2
beastxpy assess runs/demo --json runs/demo/assessment.json
beastxpy report runs/demo --output runs/demo/report.html --lang zh
beastxpy lock --config examples/config_subst_jc69.yaml --workdir runs/demo --output beastxpy.lock
```

这六个是日常工作流；`beastxpy --help` 列出全部 21 个命令（`quick`、`validate`、`trace`、`tree-annotate`、`logcombine`、`compare`、`pipeline`、`reproduce` 等）。`beastxpy capabilities` 打印权威的功能 × 版本矩阵，以及它覆盖的范围：BEAST 1.10.4 与 BEAST X 10.5.0 共有的模型子集，外加三项 BEAST X 独有功能（年龄统计量、氨基酸混合模型、树报告）。

## 它不做什么

BeastXPy 不宣称收敛、不做模型选择，也不判断模型是否适合你的数据。`assess` 是诊断工具；`compare` 计算边际似然，解释留给你。参见 [docs/zh/limitations.md](docs/zh/limitations.md)。

## 平台范围与同类工具

BeastXPy 面向 BEAST 1 谱系（1.10.4）及其仍在维护的延续版本 BEAST X 10.5.0，而不是 BEAST 2。BEAST 2 是另一个程序，XML 模式与扩展包生态都不同；既有 BEAST 1 分析和模型（EBSP、StarBEAST1、随机局部钟、经验密码子模型、MDS）需要该谱系。这里主张的新颖性是四道校验检查、随包官方 jar、诚实多链诊断与锁文件级可复现性的组合，而不是“YAML 转 XML”本身。与 BEAUti、babette（BEAST 2）、BEASTifier、RevBayes 和 BEASTling 的对比见 [docs/zh/index.md#定位](docs/zh/index.md#定位)；英文概览见 [README.md](README.md) 与 [docs/en/index.md](docs/en/index.md)。

## 文档

英文索引：[docs/en/index.md](docs/en/index.md) · 中文索引：[docs/zh/index.md](docs/zh/index.md) · [README.md](README.md)

| 分区 | 页面 |
|---|---|
| 入门 | [安装](docs/zh/installation.md) · [快速上手](docs/zh/quickstart.md) · [配置](docs/zh/configuration.md) · [原生 BEAGLE](docs/zh/native-beagle.md) |
| 参考 | [CLI](docs/zh/cli.md) · [校验](docs/zh/validation.md) · [评估](docs/zh/assessment.md) · [报告](docs/zh/reporting.md) · [模型比较](docs/zh/compare.md) · [可复现性](docs/zh/reproducibility.md) · [扩展](docs/zh/extensions.md) · [流水线](docs/zh/pipelines.md) |
| 运维 | [容器](docs/zh/container.md) · [故障排查](docs/zh/troubleshooting.md) · [FAQ](docs/zh/faq.md) · [能力边界](docs/zh/limitations.md) · [参考文献](docs/zh/references.md) |
| 项目 | [Python API](docs/zh/api.md) · [开发](docs/zh/development.md) · [发布](docs/zh/release.md) |

## 验证

仓库自带三项可复现检查：

```bash
python -m pytest -q
python tools/official_validate.py --matrix "examples/config_*.yaml" --mode java-core
python tools/validate_coverage.py
```

校验证据是分层的。本 README 与 `beastxpy capabilities` 中的结论，除非明确写出 `beagle`，否则一律是 `java-core` 证据：

| 模式 | 解析器 | 似然 | 能证明什么 |
|---|---|---|---|
| `parse` | 官方 BEAST 解析器 + BeastXPy 的 `TreeLikelihood` shim | 不计算 | XML 良构、模型图可以构建 |
| `instantiate` | 完整官方解析器集合 | 由 BEAST 自行选择的核心（JVM 能加载原生 hmsbeagle 时用它） | 模型图可构建且初始后验分数有限 |
| `java-core` | 官方 BEAST 解析器 + BeastXPy 的 `TreeLikelihood` shim | 经 shim 计算的旧版 Java 初始后验 | 模型图可构建、shim 能计算初始 Java 后验；不覆盖官方 `treeLikelihood` 解析器、原生 BEAGLE 似然与 `branchModel` 语义 |
| `beagle` | 完整官方解析器集合 | 真实原生 hmsbeagle 初始似然/后验 | 完整官方解析器集合 + **强制要求**的原生似然 |

只有 `beagle` 同时具备完整官方解析器集合与强制的原生似然；`java-core` 只能作为“对象图 + 旧版初始后验”证据引用，不能当作原生似然校验。在你准备声明的每个平台与每个 BEAST 版本上运行全示例矩阵，并报告该次运行的“平台 × BEAST 版本 × 示例数”：

```bash
python tools/official_validate.py --matrix "examples/config_*.yaml" \
    --mode beagle --versions 1.10.4 10.5.0
```

模式细节见 [docs/zh/validation.md](docs/zh/validation.md)，其中记录了实际的“平台 × 版本 × 示例数”矩阵（校验机上 BEAST 1.10.4 + BEAGLE 3.1.2 与 BEAST X 10.5.0 + BEAGLE 4.0.1 的 `beagle` 模式均为 16/16）。

没有 JDK 的机器上，`pytest -q` 会有意让 Java 校验用例失败（fail-not-skip 是一项被锁定的政策）。只跑不依赖 Java 的子集请用：

```bash
python -m pytest -q -m "not java"
```

CI 在 3 个操作系统 × 3 个 Python 版本（3.10、3.11、3.12）× 2 个 BEAST 版本上运行完整套件（含 JDK 与 BEAST），并额外运行从源码构建 BEAGLE 的 `beagle` 证据作业，以及对 `xml_spec.json` 与 `xml_attributes.json` 属性表的字节级漂移检查。另有独立工作流在 `deploy/` 变更时构建 `deploy/Dockerfile` 并冒烟测试镜像；它从不推送镜像。

## 数据可用性

`examples/` 下的比对是篇幅很短的已发表/参考序列，只用于跑通工作流，本仓库没有产生新的实证数据；它们并不以生物学推断为目的。已记录的校验结果与可重放的证据包见 [docs/zh/validation.md](docs/zh/validation.md)。端到端参考数据案例（配置、生成的 XML、锁文件、评估与报告）在 `examples/empirical/`；它使用同一份随包教程比对，并明确只是工作流演示，不是生物学结论。

## 引用

引用元数据见 [CITATION.cff](CITATION.cff)。如果你在研究中使用了 BeastXPy，请按该记录引用软件版本；发布存档后会补充 DOI。通过 BeastXPy 运行的 BEAST 软件请另行引用，文献列表见 [docs/zh/references.md](docs/zh/references.md)。

## 贡献

欢迎提交缺陷报告、文档改进与拉取请求。开发环境、测试命令与双语文档规则见 [CONTRIBUTING.zh-CN.md](CONTRIBUTING.zh-CN.md)，仓库结构见 [docs/zh/development.md](docs/zh/development.md)。

## 作者

BeastXPy 由 **曾子超（ZengZichao）** 开发与维护 —— zengzichao@sjtu.edu.cn · ORCID [0000-0001-6553-970X](https://orcid.org/0000-0001-6553-970X)。

## 许可

MIT AND LGPL-2.1-only。BEAST 本身是 LGPL-2.1-only，jar 内保留其 `META-INF/LICENSE.txt` 与 `META-INF/NOTICE.txt`。参见 `LICENSE` 与 `NOTICE`。
