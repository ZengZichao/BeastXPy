# BeastXPy 容器

[English](README.md) | [中文](README.zh-CN.md)

两份定义，一个镜像：

| 文件 | 构建工具 |
|---|---|
| `Dockerfile` | Docker / Podman |
| `apptainer.def` | Apptainer / Singularity |

`beastxpy container --print docker` 与 `--print apptainer` 会原样打印这两个文件，
所以你在本文读到的就是你实际构建的。

## 镜像内容

- Python 3.10（Ubuntu 22.04，来自 Temurin 基础镜像）
- JDK 17（`eclipse-temurin:17-jdk-jammy`）
- BEAST 1.10.4 与 BEAST X 10.5.0 —— 仓库内提交在 `beastxpy/tools/jars/`
  下的 jar 作为包数据安装，
  因此 Gate 3 在运行时无需网络访问
- 原生 BEAGLE 3.1.2 与 4.0.1，二者都在构建期间从源码编译（3.1.2 用 autotools，
  因为上游只提供 `configure.ac` 而没有 `CMakeLists.txt`；4.0.1 用 CMake），
  安装到 `/opt/beagle/<version>/lib`，并分别导出为
  `BEASTX_BEAGLE_1_10_4_LIB` 与 `BEASTX_BEAGLE_10_5_0_LIB`
- BeastXPy 0.1.3，入口点 `beastxpy`
- 一个非特权用户 `beastxpy`（uid/gid 10001）；`/work`
  是它的可写工作目录

## 构建

在仓库根目录执行（构建上下文必须包含 `beastxpy/`）：

```
docker build -f deploy/Dockerfile -t beastxpy:0.1.3 .
```

构建会编译 BEAGLE，所以它需要 C/C++ 工具链；
镜像在一个早期层里就安装了该工具链。基础镜像按 digest 固定（`eclipse-temurin:17-jdk-jammy@sha256:73ed4422...`），
BEAGLE 源码归档会对照其 SHA-256 校验；
digest 为空或不正确时构建会中止，而不是给出警告。

### 无网络访问时构建

默认构建会下载 BEAGLE 源码归档。要完全避免这一点，
先把该归档放进 `deploy/beagle/`：

```
cp /path/to/beagle-lib-4.0.1.tar.gz deploy/beagle/beagle-lib.tar.gz
docker build -f deploy/Dockerfile -t beastxpy:0.1.3 .
rm deploy/beagle/beagle-lib.tar.gz    # never commit the tarball
```

该 tar 包必须是官方 v4.0.1 源码归档，并且必须匹配固定的 SHA-256
`9d258cd9bedd86d7c28b91587acd1132f4e01d4f095c657ad4dc93bd83d4f120`；
Dockerfile 与 `apptainer.def` 会对下载得到的和本地提供的两种归档做校验。
它必须解压出单个顶层目录，
也就是上游的布局。

### 镜像源

若 `registry-1.docker.io` 不可达，就从镜像源拉取基础镜像并重新打标，
让定义文件仍可原样使用：

```
docker pull docker.m.daocloud.io/eclipse-temurin:17-jdk-jammy
docker tag  docker.m.daocloud.io/eclipse-temurin:17-jdk-jammy eclipse-temurin:17-jdk-jammy
```

随后运行正常的 `docker build` 命令。定义文件保留规范镜像名；
镜像源是机器的属性，不是交付物的属性。

## 运行

```
docker run --rm beastxpy:0.1.3 --help
docker run --rm beastxpy:0.1.3 --version

# work on files in the current directory
docker run --rm -v "$PWD:/work" beastxpy:0.1.3 \
    generate --config /work/config.yaml --output /work/out.xml --beast-validate

docker run --rm -v "$PWD:/work" beastxpy:0.1.3 \
    check-data --config /work/config.yaml
```

Apptainer：

```
apptainer build beastxpy_0.1.3.sif deploy/apptainer.def
apptainer run beastxpy_0.1.3.sif --help
apptainer exec --bind "$PWD:/work" beastxpy_0.1.3.sif \
    beastxpy generate --config /work/config.yaml --help
```

## BEAGLE 版本配对

BEAST 的 JNI ABI 随版本而变：

| BEAST | BEAGLE | 此处打包 |
|---|---|---|
| BEAST X 10.5.0 | 4.0.x | 是，4.0.1 |
| BEAST 1.10.4 | 3.1.x | 是，3.1.2 |

两个库在同一个镜像里构建，因此 `run` 对两种发行版都能原生工作：镜像设置
`BEASTX_BEAGLE_1_10_4_LIB=/opt/beagle/3.1.2/lib` 与
`BEASTX_BEAGLE_10_5_0_LIB=/opt/beagle/4.0.1/lib`。Gate 3 校验完全不需要
BEAGLE；只有真实的 MCMC 似然才需要。

`compare` 需要原生 BEAGLE，缺少时失败关闭（退出码 2，不给出任何数字）。
这是有意为之。

## 许可

BeastXPy 采用 MIT AND LGPL-2.1-only。BEAST 是 LGPL-2.1-only；
jar 带有自己的 `META-INF/LICENSE.txt` 与 `META-INF/NOTICE.txt`，
它们在打包后的 jar 内被保留下来。BEAGLE 是 LGPL-3.0。
本仓库的 `LICENSE` 与 `NOTICE` 适用于 BeastXPy 自己的代码。
若你重新分发该镜像，请保留这些声明，并按这些许可证的要求提供相应源码。

## 验证状态

镜像首次由人工构建并运行于 2026-10-21，环境是 Windows 上的 Docker Desktop
29.8.0（linux/amd64），并使用本地的 BEAGLE 4.0.1 源码归档，因此那次构建没有
执行任何下载。该记录早于第二个 BEAGLE 的加入，属于历史记录，不代表当前配方。

`.github/workflows/container.yml` 会在 `deploy/` 下每次改动时、以及手动触发时
从零重建镜像并运行以下检查：

```
docker build -f deploy/Dockerfile -t beastxpy:ci .
docker run --rm beastxpy:ci --version                  -> beastxpy 0.1.3
docker run --rm beastxpy:ci --help
docker run --rm beastxpy:ci capabilities
docker run --rm --entrypoint id beastxpy:ci            -> uid=10001(beastxpy)
docker run --rm beastxpy:ci check-environment          -> JDK 17, both jars resolved
docker run --rm --entrypoint sh beastxpy:ci -c \
    'test -e /opt/beagle/3.1.2/lib/libhmsbeagle.so && test -e /opt/beagle/4.0.1/lib/libhmsbeagle.so'
```

该工作流只把镜像加载进 runner 的守护进程，从不推送，因此绿色运行只说明配方
能构建、能启动，不表示已发布任何 tag。在它最新一次运行变绿之前，请把镜像视为
未验证，而不要假定它能构建。

**未验证：** Apptainer 构建。开发机上没有安装 Apptainer，而 GitHub 托管 runner
在不额外配置 user namespace 的情况下无法执行 `apptainer build`，因此
`apptainer.def` 仍为手工检查。镜像内的原生 BEAST 1.10.4 MCMC 同样未验证：
3.1.2 库存在，但没有记录过使用它的似然运行。
