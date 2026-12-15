# 报告

[English](../en/reporting.md) | [中文](reporting.md)

`beastxpy report` 把一个运行目录变成单个 HTML 文件。

## 第 1 步 —— 完成（或跳过）评估

报告在能找到评估结果时会将其纳入。正常顺序：

```
beastxpy assess runs/demo --json runs/demo/assessment.json
```

这一步可以跳过：跳过后 `report` 就按下面的第一条诚实规则处理。工作目录既可以是 `beastxpy run` 写出的目录（其下为 `1/`、`seed_1/` 或 `chain_1/` 子目录），也可以是再往下一层、通过 `raw/`、`chains/`、`runs/` 或 `results/` 容器目录包含它的目录；`--workdir PATH` 是 `WORKDIR` 位置参数的别名。

## 第 2 步 —— 渲染

```
beastxpy report runs/demo --output runs/demo/report.html --lang zh --include-config
```

预期输出：

```
report: runs/demo/report.html
conclusion: completed
chains: 2
assessment: present (verdict fail)
```

（完整输出还会回显 `language: zh`；用 `--lang en` 时回显 `language: en`。）

文件不引用任何外部 CSS、JavaScript、字体或图片：在无网络的机器上直接以 `file://` 打开即可。图形以 `data:` URI 内联。树日志本身仍是标准 BEAST NEXUS 文件——需要交互式查看（旋转、定年、着色）时请用 FigTree 或 iTOL 打开；报告是静态、可分享的摘要，不是树查看器。

## 章节

结论、溯源与指纹、各道检查的状态（配置、XML 结构、模型、Java 校验）、自动先验（当生成 XML 含有 `BXP auto prior` 注释时）、诊断、运行元数据、trace 与评估摘要、带哈希的文件清单，以及能力边界。

自动先验一节列出参数、发出的分布与 XML 来源。内容从生成文档中提取，不是从 YAML 推断；工作目录没有生成 XML 时会明确说明。

## 诚实规则

* 没有运行 `assess` 时，报告明确写 **not assessed / 未评估**，并且不显示任何诊断数字，绝不估算或回填。
* 若找到了评估文件，但它记录的种子与工作目录里的链不匹配，报告会写 `assessment: found but not used (it does not describe this workdir)`，不引用其中的任何判定。
* 未运行的检查显示为 `not-run` 并附原因，绝不会显示成对勾。
* 所有用户提供的字符串在写入前都做 HTML 转义。

## 语言

`--lang en` 与 `--lang zh` 产出完整报告；不存在混排输出，中文报告中不会回退成英文。

## 机器可读输出

```
beastxpy report runs/demo --output report.html --json report.json
```

JSON 携带与 HTML 渲染结果相同的取值，信封标识为 `beastxpy.report/v1`。

## 选项

`--include-config` 嵌入运行目录中找到的配置；`--assessment PATH` 指定默认查找之外的评估文件；`--no-plot` 跳过 trace 图以减小文件；`--ess-threshold N` 改变判定 trace 参数偏低的 ESS 阈值（默认 200），不会重新运行评估。
