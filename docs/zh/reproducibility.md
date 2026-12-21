# 可复现性

[English](../en/reproducibility.md) | [中文](reproducibility.md)

有两类产物让一次运行日后仍可核查：嵌在 XML 里的指纹，以及记录环境的锁文件。

## 指纹

```
beastxpy fingerprint --config demo.yaml
```

打印只含三个键的 JSON：`fingerprint`（`BXP-<hash12>-<tool version>`）、`data_digest` 与 `beastxpy_version`。同样的指纹会作为注释嵌入每份生成的 XML，因此文档可以追溯到产生它的配置。`generate` 的输出旁还会写伴生文件（`demo.fingerprint.json`）。

指纹负载刻意排除非科学元数据、日志文件名与溯源备注；包含 `control.seed` 与指纹嵌入开关，因为它们会改变分析本身。

### 指纹 schema 与迁移

规范化载荷带版本号：`fingerprint_schema`（当前为 **2**）与科学字段一起参与哈希，`generate` 会把它写入 `*.fingerprint.json`。schema 2 补上了 schema 1 未覆盖的字段——tip dates（值、方向、单位）、`analysis` 块、`custom_fragments` 以及 RLC 指示变量个数——因此旧 schema 产出的指纹与当前指纹 **不可比**，即使模型、数据和种子看起来没变。

迁移必须显式进行，不能默认等价：

* 没有 `fingerprint_schema` 字段的 sidecar 由 schema 1 生成，应视为历史产物；比较前用当前版本重新生成；
* `reproduce --check` 会比较记录的 `config.analysis_fingerprint` 与 `config.content_fingerprint`，因此用当前代码重算 schema-1 的 lock 会报告 **mismatch**，而不是静默宣称环境等价；
* 随仓库保留的 `examples/empirical/results-0.1.0-historical/` 存放 schema 2 之前的产物，仅用于对照，不作为当前证据。


`methods` 会生成一段 LaTeX 方法学段落，并为分析用到的每个模型（替换模型、分子钟、树先验、标定密度、MCMC 方案）嵌入 `\citep` 命令，末尾再以一条 LaTeX 注释列出每个引用键的完整文献——见 [references](references.md)。

## 锁

```
beastxpy lock --config demo.yaml --output beastxpy.lock --seeds 1,2
```

```
lock: beastxpy.lock
  BEAST 1.10.4 jar 0f6eb4fdf7832c51 (reference-install)
  Java 17.0.20 64-bit (JAVA_HOME)
  native BEAGLE 3.1.x (expected pairing) 7fcbc7d572bdcde0 threads=1
  dependencies: 6 recorded
  config demo.yaml sha256 8e831900a5682404
  seeds: [1, 2] (scope: explicit)
  the lock records basenames and digests only; no paths or credentials
```

锁记录：

* BeastXPy、Python 与平台
* Java 版本与架构
* BEAST jar 的 **SHA-256** 及其来源
* 原生 BEAGLE 的版本与 **SHA-256**
* 关键依赖的版本
* 配置的**内容哈希**
* 种子

只记录文件名与摘要，绝不记录绝对路径；写入前还会扫描形似凭据的值。文档用逐字段摘要封存，任何改动都可被发现。

## 验证（`--check`）

```
beastxpy reproduce --lock beastxpy.lock --check --config demo.yaml
```

```
reproduce: mode=check verdict=match
  25 field(s) match
```

`--check` 逐字段比对当前机器，任何不匹配都以非零码退出（2 = 字段不同，3 = 锁文件损坏或被编辑过）。如果环境真的变了，重新生成锁；不要手改。

不带 `--config` 时无法核验配置内容字段，因此判定为 `match_partial`（退出码 0），原因列表会逐项点出哪些字段未核验。只有每个记录在案的字段都比较过，才会打印 `match` 判定；不要把 `match_partial` 引用为“环境完全一致”。

## 重放（`--run`）

```
beastxpy reproduce --lock beastxpy.lock --run --config demo.yaml --workdir runs/replay
```

`--run` 走正常 runner 重新执行，因此重放与普通运行是同一条代码路径。它要求同时给出 `--config` 与 `--workdir`。

## 边界

锁能固定版本与文件身份，但固定不了操作系统的数学库、CPU 的浮点行为或 BEAST 自己的随机数实现。不承诺跨机器逐位一致；承诺的是*输入*可复现。

两个已知边界被显式记录：

* **Java**：只锚定启动器可执行文件的 SHA-256，以及报告的版本、供应商与架构；JRE 的其余部分（模块、共享库、随附的信任库）不参与哈希。一个保留启动器与版本字符串的重新打包 JRE 不会被发现。
* **BEAGLE**：同时记录期望版本与观测版本，以及 JNI 库的 SHA-256。`expected_version` 是与该 BEAST 版本配套的 **ABI 系列**（1.10.4 对应 `3.1.x`，10.5.0 对应 `4.0.x`），不是某个精确发行版：该系列内任意构建都能加载，`observed_version` 才是 BEAST 运行时打印的精确版本（已记录的校验证据使用 3.1.2 与 4.0.1）。`reproduce --check` 比较观测版本，因此未声明的 BEAGLE 升级即使库哈希未变也会报告为字段不匹配。期望配对按 ABI 系列比较，因此系列标签出现之前写下的锁（例如 `4.0.1`）仍与当前的 `4.0.x` 匹配；实际构建通过 `observed_version` 与库 SHA-256 校验。
