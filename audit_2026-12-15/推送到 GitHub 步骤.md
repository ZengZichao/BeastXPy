# 推送到 GitHub 步骤

本目录提供两种**等价**的交付方式，任选其一即可；两者都不包含 `audit_2026-12-15/`（审计报告、证据、补丁文件本身），可直接进仓库。

| 交付物 | 文件 | 大小 | SHA-256 | 内容 |
|---|---|---|---|---|
| git bundle（推荐） | `beastxpy-fix-e83861a.bundle` | 118,042 字节（115.3 KiB） | `6ac8ec5af6824a0978cea861f9c8fe1b968acc4c2ae1bf3124e4dc17fae6687d` | 提交 `e83861a`，含引用 `refs/heads/fix/beastxpy-audit-2026-12-15`，依赖基线 `abdb9d6` |
| unified diff（备选） | `BeastXPy_fixes_2026-12-15.patch` | 716,338 字节（699.5 KiB） | `9e62a9802cd060fa1226390e46b028af9c52f07ab47b7825465e8a7b0f004d82` | 85 个文件的 diff（相对 `abdb9d6`） |

两者的目标提交都是 **`e83861a`**「修复审计发现的问题：诊断、校验、运行与易用性（两轮）」，其父提交为 `abdb9d6`（当前 `origin/main`，即 Release 0.1.2）。已核对：用补丁重建出的 git 树与分支树完全一致（`ac3a7b15ca2592b9c7ce84e49434ab75dabab292`）。

---

## 0. 前置检查

bundle 只包含 `abdb9d6..e83861a` 这一段，**要求本地已有 `abdb9d6`**。先确认：

```bash
cd BeastXPy                 # 已有仓库时
git fetch origin
git rev-parse --short origin/main     # 应为 abdb9d6
```

如果不是 `abdb9d6`（远端 main 已前进），bundle 仍可用，只要该提交对象存在：

```bash
git cat-file -e abdb9d6^{commit} && echo "基线存在"
```

若基线对象不存在，请改用下面的「方式 C：使用补丁」。

---

## 1. 方式 A：已有本地仓库（推荐）

```bash
# 1) 校验 bundle（会打印包含/依赖的引用；输出 "可以" 即通过）
git bundle verify /path/to/beastxpy-fix-e83861a.bundle

# 2) 从 bundle 导入分支（不会改动 main，也不会触碰工作区）
git fetch /path/to/beastxpy-fix-e83861a.bundle \
  fix/beastxpy-audit-2026-12-15:fix/beastxpy-audit-2026-12-15

# 3) 确认提交与内容
git log --oneline -2 fix/beastxpy-audit-2026-12-15
#   e83861a 修复审计发现的问题：诊断、校验、运行与易用性（两轮）
#   abdb9d6 Release 0.1.2: correctness fixes, evidence package and reproducible case study
git diff --stat main...fix/beastxpy-audit-2026-12-15 | tail -1   # 85 files changed

# 4) 推送到 GitHub
git push -u origin fix/beastxpy-audit-2026-12-15
```

## 2. 方式 B：没有本地仓库

```bash
git clone https://github.com/ZengZichao/BeastXPy.git
cd BeastXPy
git switch main && git rev-parse --short HEAD      # 期望 abdb9d6

git bundle verify /path/to/beastxpy-fix-e83861a.bundle
git fetch /path/to/beastxpy-fix-e83861a.bundle \
  fix/beastxpy-audit-2026-12-15:fix/beastxpy-audit-2026-12-15
git push -u origin fix/beastxpy-audit-2026-12-15
```

## 3. 方式 C：使用补丁（bundle 不可用时）

```bash
git fetch origin
git switch -c fix/beastxpy-audit-2026-12-15 abdb9d6

git apply --check /path/to/BeastXPy_fixes_2026-12-15.patch   # 先干跑
git apply --whitespace=nowarn /path/to/BeastXPy_fixes_2026-12-15.patch
git add -A

# 自检：树哈希应与 bundle 中的提交一致
git write-tree        # 期望 ac3a7b15ca2592b9c7ce84e49434ab75dabab292
```

提交信息（与 bundle 内提交一致，可直接复用）：

```bash
git commit -F - <<'MSG'
修复审计发现的问题：诊断、校验、运行与易用性（两轮）

配置与校验
- 统一 --burnin 语义（条数 / 比例 / auto），修正小数比例被当作条数传给 Java 的问题
- 新增 XML 属性校验：类型、枚举取值与未知属性（ATTRIBUTE_TYPE / ATTRIBUTE_ENUM / UNKNOWN_ATTRIBUTE）
- 分区层校验不再与配置层重复报同一条错误
- custom_fragment 不得绕过配置检查重新引入被拒的构造，错误文案改为普通用语

运行与诊断
- run 在缺少 native BEAGLE 时于创建目录前拒绝（退出码 2），并提供 --allow-no-beagle 显式开关
- 按 BEAST 版本传递 -beagle_thread_count（1.10.4）/ -beagle_threads（10.5.0）
- assess / report 兼容 1/、seed_1/、chain_1/ 以及 raw|chains|runs|results 一层容器布局
- report 增加评估作用域校验，不再引用不属于该工作目录的评估结论

易用性
- CLI 关闭前缀缩写歧义，统一 --out / --outdir / --workdir 别名
- 顶层 --help 增加上手路径；新增 python -m beastxpy 入口
- 缺文件错误不再暴露 Python 异常名，并给出下一步提示
- container 帮助与文档中的退出码与实际行为一致
- compare 拒绝时不再留下空工作目录

文档
- README、docs、CONTRACT、CONTRIBUTING 去除 Gate/Tier 等内部说法，统一为配置检查 / XML 结构检查 / 模型检查 / Java 校验
- 修正 FAQ 中 CI 覆盖的 Python 版本，补充安装与首次使用说明

测试与验证
- 新增 43 个回归用例（tests/test_audit_regressions.py），并为 compare 拒绝路径补充断言
- 全量 1158 passed / 2 skipped（含 JDK 17 的 java 用例）；无 JDK 子集 1099 passed / 58 deselected
- 覆盖率 80.27%；black --check、flake8、mypy 全部通过

未验证：native BEAGLE 相关行为（beagle 模式、真实 MCMC、边际似然）、容器构建、Windows/macOS、Snakemake/Nextflow 实跑。
MSG

git push -u origin fix/beastxpy-audit-2026-12-15
```

---

## 4. 在 GitHub 上开 PR 并合并

### 4.1 网页操作

1. 打开 `https://github.com/ZengZichao/BeastXPy`，页面顶部会出现 **Compare & pull request** 提示（或点 **Pull requests → New pull request**）。
2. `base: main` ← `compare: fix/beastxpy-audit-2026-12-15`。
3. 标题与说明建议：

   **标题**：修复审计发现的问题：诊断、校验、运行与易用性（两轮）

   **说明**（可直接粘贴）：

   ```markdown
   ## 修复内容
   - 配置与校验：统一 `--burnin` 语义（条数/比例/auto）；新增 XML 属性类型、枚举与未知属性校验；分区层不再重复报错；custom_fragment 不得绕过配置检查。
   - 运行与诊断：`run` 在缺少 native BEAGLE 时提前拒绝（退出码 2）并提供 `--allow-no-beagle`；按 BEAST 版本传递 `-beagle_thread_count` / `-beagle_threads`；`assess`/`report` 兼容 `1/`、`seed_1/`、`chain_1/` 与 `raw|chains|runs|results` 布局；`report` 增加评估作用域校验。
   - 易用性：CLI 关闭前缀缩写歧义并统一 `--out/--outdir/--workdir` 别名；顶层 `--help` 增加上手路径；新增 `python -m beastxpy`；缺文件错误不再暴露 Python 异常名；`container` 退出码文档与实际一致；`compare` 拒绝时不留空目录。
   - 文档：README/docs/CONTRACT/CONTRIBUTING 去除 Gate/Tier 内部说法，统一为配置检查 / XML 结构检查 / 模型检查 / Java 校验；修正 FAQ 中 CI 覆盖的 Python 版本。

   ## 验证结果
   - 全量 `pytest`：1158 passed, 2 skipped（含 JDK 17 的 java 用例）；无 JDK 子集 1099 passed, 58 deselected
   - 覆盖率 80.27%（门槛 70%）；`black --check`、`flake8`、`mypy` 全部通过
   - 在由 `abdb9d6` + 补丁重建的干净工作树上复跑通过，且逐文件哈希与本地一致

   ## 未验证的限制
   - native BEAGLE 相关行为（`beagle` 模式校验、真实 MCMC、`compare` 边际似然）——环境无 BEAGLE 库
   - `deploy/` 的 Docker / Apptainer 构建（无 docker/apptainer，仅核对了上游 tarball SHA-256）
   - Windows / macOS；Snakemake / Nextflow 实跑（依赖未安装，相关用例按设计跳过）
   ```

4. **Create pull request** → 等待检查（CI）通过 → **Merge pull request**（推荐 **Squash and merge**）→ 可选 **Delete branch**。

### 4.2 gh CLI

```bash
gh pr create --repo ZengZichao/BeastXPy \
  --base main --head fix/beastxpy-audit-2026-12-15 \
  --title "修复审计发现的问题：诊断、校验、运行与易用性（两轮）" \
  --body-file pr-body.md

gh pr view --repo ZengZichao/BeastXPy --json mergeable,mergeStateStatus
# 期望 mergeable: MERGEABLE；若为 CONFLICTING 先解决冲突再合并

gh pr merge --repo ZengZichao/BeastXPy --squash --delete-branch
```

合并方式按仓库习惯选择：`--squash`（单提交，推荐）或 `--merge`（保留两个提交）。本仓库历史为单提交风格，Squash 更贴近。

---

## 5. 如果确实要直接更新 main（不经过 PR）

> 仅在确认允许直接推送 main、且无需 PR 评审时使用；若启用了分支保护，此步骤会被拒绝，请勿绕过。

```bash
git switch main
git pull --ff-only

# 方式一：squash 成一次提交（与 PR 的 Squash and merge 等价）
git merge --squash fix/beastxpy-audit-2026-12-15
git commit -F <上面的提交信息>
git push origin main

# 方式二：保留提交历史
git merge --no-ff fix/beastxpy-audit-2026-12-15 -m "合并：BeastXPy 审计修复（两轮）"
git push origin main
```

合并后确认：

```bash
git log --oneline -3 origin/main
git ls-remote --heads origin main       # 或 gh api repos/ZengZichao/BeastXPy/commits/main --jq .sha
```

---

## 6. 回滚

```bash
# PR 合并后回滚（生成一个反向提交，不重写历史）
git switch main && git pull --ff-only
git revert -m 1 <merge-or-squash-commit-sha>
git push origin main
```

---

## 7. 交付物校验速查

```bash
sha256sum beastxpy-fix-e83861a.bundle BeastXPy_fixes_2026-12-15.patch
# 6ac8ec5af6824a0978cea861f9c8fe1b968acc4c2ae1bf3124e4dc17fae6687d  beastxpy-fix-e83861a.bundle
# 9e62a9802cd060fa1226390e46b028af9c52f07ab47b7825465e8a7b0f004d82  BeastXPy_fixes_2026-12-15.patch

git bundle list-heads beastxpy-fix-e83861a.bundle
# e83861a953a3b1d7a88ade8ef3e2e1bd799de950 refs/heads/fix/beastxpy-audit-2026-12-15
```

补丁与 bundle 均不含 `audit_2026-12-15/`（报告、证据、本文件与补丁自身），因此不会把审计材料带进仓库。
