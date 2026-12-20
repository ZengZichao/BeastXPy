# 容器

[English](../en/container.md) | [中文](container.md)

源码里附带两份定义：`deploy/Dockerfile` 与 `deploy/apptainer.def`。无需打开仓库即可打印：

```
beastxpy container --print docker
beastxpy container --print apptainer
```

该命令原样打印文件，不构建任何东西。定义文件位于**源码检出**中 `beastxpy` 包的旁边；普通 wheel 安装不带 `deploy/` 目录，此时 `container --print` 以退出码 2 结束并提示改用源码树（或从源码树复制这两个文件）。

## 镜像内容

Python 3.10、JDK 17、来自 `beastxpy/tools/jars/` 的两个 BEAST jar、从源码编译的原生 BEAGLE 3.1.2 与 4.0.1，以及 BeastXPy 0.1.3。以非特权用户 `beastxpy`（uid 10001）运行，入口点为 `beastxpy`。基础镜像按 digest 固定；无论在线下载还是离线提供的 BEAGLE 源码包都必须匹配固定的 SHA-256，digest 为空或不匹配时构建失败。

之所以构建两个库，是为了让同一个镜像能运行两种发行版：BEAST X 10.5.0 需要 4.0.x 的 ABI，BEAST 1.10.4 需要 3.1.x 的 ABI。两者上游使用的构建系统不同——4.0.1 提供 CMake，3.1.2 只有 autotools——因此配方按解包后归档里实际存在的构建文件分支。CLI 从不构建这些定义——`container --print` 只负责打印。

## 构建与运行

```
docker build -f deploy/Dockerfile -t beastxpy:0.1.3 .
docker run --rm beastxpy:0.1.3 --version
docker run --rm -v "$PWD:/work" beastxpy:0.1.3     generate --config /work/config.yaml --beast-validate
```

离线构建时，先把 `beagle-lib.tar.gz` 放进 `deploy/beagle/`。镜像源、BEAGLE 版本配对与许可立场见 `deploy/README.md`。

## 已验证内容

只要 `deploy/` 有改动，`.github/workflows/container.yml` 就会重建镜像并运行下列检查，也可手动触发。它只把镜像加载进 runner，从不推送。

```
docker build -f deploy/Dockerfile -t beastxpy:ci .
docker run --rm beastxpy:ci --version
docker run --rm beastxpy:ci capabilities
docker run --rm --entrypoint id beastxpy:ci
docker run --rm beastxpy:ci check-environment
```

这些也正是维护者手工执行的检查。该工作流是配方的唯一自动化证据，因此在它最新一次运行变绿之前请把镜像视为未验证：`--version` 报告声明的版本、进程以 `uid=10001` 运行、`check-environment` 解析出 JDK 17 与两个 jar、`capabilities` 退出码为 0，以及两个原生 BEAGLE 构建都在磁盘上（`/opt/beagle/3.1.2/lib` 与 `/opt/beagle/4.0.1/lib`）。

**未验证：** Apptainer 构建——托管 runner 在不额外配置 user namespace 的情况下无法执行 `apptainer build`，因此 `deploy/apptainer.def` 仍为手工检查；以及镜像内的原生 MCMC。库虽然存在，但两种发行版都没有记录过似然运行，因此不声称镜像内的原生运行可用。
