# BeastXPy 0.1.3 - reproducible BEAST 1 runtime image.
#
# Build from the repository root so the committed BEAST jars and the BeastXPy
# source are both in the build context:
#
#   docker build -f deploy/Dockerfile -t beastxpy:0.1.3 .
#
# The image contains Python, a JDK 17, the two official BEAST jars that ship
# with this repository, and a native BEAGLE library built from source.  It runs
# as an unprivileged user and its entrypoint is `beastxpy`.
#
# Native BEAGLE is built from an official release tarball.  To build without
# network access, drop `beagle-lib.tar.gz` into `deploy/beagle/` first; the
# build then uses that file and verifies nothing is downloaded.

# syntax=docker/dockerfile:1

FROM eclipse-temurin:17-jdk-jammy@sha256:73ed442231ec66cfe48cae0b263ce619a75ab96d162ab325f38fc0a269ee3aab

ARG DEBIAN_FRONTEND=noninteractive
# BEAST X 10.5.0 pairs with the BEAGLE 4.0.x ABI, BEAST 1.10.4 with 3.1.x.
# Both are built so the image can execute either distribution natively instead
# of shipping a BEAST-X-only runtime.
ARG BEAGLE_VERSION=4.0.1
ARG BEAGLE_URL=https://codeload.github.com/beagle-dev/beagle-lib/tar.gz/refs/tags/v4.0.1
# SHA-256 of the official v4.0.1 source archive.  Both the downloaded archive
# and a tarball supplied in deploy/beagle/ must match this digest; a missing or
# wrong digest aborts the build.
ARG BEAGLE_SHA256=9d258cd9bedd86d7c28b91587acd1132f4e01d4f095c657ad4dc93bd83d4f120
ARG BEAGLE_3_1_2_URL=https://codeload.github.com/beagle-dev/beagle-lib/tar.gz/refs/tags/v3.1.2
ARG BEAGLE_3_1_2_SHA256=dd872b484a3a9f0bce369465e60ccf4e4c0cd7bd5ce41499415366019f236275
ARG BEASTXPY_UID=10001
ARG BEASTXPY_GID=10001

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1 \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8 \
    JAVA_HOME=/opt/java/openjdk

# System packages: Python (for BeastXPy), a C/C++ toolchain and CMake (to build
# BEAGLE 4.0.1), the autotools (to build BEAGLE 3.1.2, which ships configure.ac
# rather than CMakeLists.txt), and curl/ca-certificates for the source download.
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        python3 \
        python3-pip \
        python3-dev \
        build-essential \
        cmake \
        autoconf \
        automake \
        libtool \
        pkg-config \
        curl \
        ca-certificates \
        git \
    && rm -rf /var/lib/apt/lists/*

# ---------------------------------------------------------------------------
# Native BEAGLE (JNI library used by BEAST for likelihood evaluation)
# ---------------------------------------------------------------------------
# `deploy/beagle/` is always present (it carries a README), so this COPY is
# valid whether or not a tarball was supplied.
COPY deploy/beagle/ /tmp/beagle-src/

# The two BEAGLE lines use different build systems upstream: 4.0.1 ships
# CMakeLists.txt, 3.1.2 ships configure.ac (autotools) and has no CMakeLists at
# all, so the builder branches on what the unpacked archive actually contains.
# The autotools flags mirror tools/run_beagle_evidence.py, the recipe the
# beagle-evidence CI job proves: autogen, configure with the JDK so the JNI
# wrapper is built, shared libraries, then make install.
RUN set -eux; \
    build_beagle() { \
        version="$1"; url="$2"; sha="$3"; \
        mkdir -p "/tmp/beagle-${version}"; \
        if [ -f "/tmp/beagle-src/beagle-lib-${version}.tar.gz" ]; then \
            echo "building BEAGLE ${version} from deploy/beagle/beagle-lib-${version}.tar.gz"; \
            cp "/tmp/beagle-src/beagle-lib-${version}.tar.gz" "/tmp/beagle-${version}.tar.gz"; \
        elif [ "${version}" = "4.0.1" ] && [ -f /tmp/beagle-src/beagle-lib.tar.gz ]; then \
            echo "building BEAGLE ${version} from deploy/beagle/beagle-lib.tar.gz"; \
            cp /tmp/beagle-src/beagle-lib.tar.gz "/tmp/beagle-${version}.tar.gz"; \
        else \
            echo "downloading BEAGLE ${version}"; \
            curl -fsSL "${url}" -o "/tmp/beagle-${version}.tar.gz"; \
        fi; \
        echo "${sha}  /tmp/beagle-${version}.tar.gz" | sha256sum -c -; \
        tar -xzf "/tmp/beagle-${version}.tar.gz" -C "/tmp/beagle-${version}" --strip-components=1; \
        if [ -f "/tmp/beagle-${version}/CMakeLists.txt" ]; then \
            echo "building BEAGLE ${version} with CMake"; \
            cmake -S "/tmp/beagle-${version}" -B "/tmp/beagle-${version}/build" \
                  -DCMAKE_BUILD_TYPE=Release -DBUILD_CUDA=OFF -DJAVA_HOME="${JAVA_HOME}"; \
            cmake --build "/tmp/beagle-${version}/build" --parallel "$(nproc)"; \
            cmake --install "/tmp/beagle-${version}/build" --prefix "/opt/beagle/${version}"; \
        else \
            echo "building BEAGLE ${version} with autotools"; \
            cd "/tmp/beagle-${version}"; \
            ./autogen.sh; \
            ./configure --prefix="/opt/beagle/${version}" \
                        --with-jdk="${JAVA_HOME}" \
                        --enable-shared; \
            make -j"$(nproc)"; \
            make install; \
            cd /; \
        fi; \
        rm -rf "/tmp/beagle-${version}" "/tmp/beagle-${version}.tar.gz"; \
        test -e "/opt/beagle/${version}/lib/libhmsbeagle.so"; \
    }; \
    build_beagle "3.1.2" "${BEAGLE_3_1_2_URL}" "${BEAGLE_3_1_2_SHA256}"; \
    build_beagle "${BEAGLE_VERSION}" "${BEAGLE_URL}" "${BEAGLE_SHA256}"; \
    rm -rf /tmp/beagle-src; \
    printf '%s\n' /opt/beagle/3.1.2/lib /opt/beagle/4.0.1/lib > /etc/ld.so.conf.d/beagle.conf; \
    ldconfig

# ---------------------------------------------------------------------------
# BeastXPy
# ---------------------------------------------------------------------------
WORKDIR /opt/beastxpy
COPY pyproject.toml README.md LICENSE NOTICE ./
COPY beastxpy ./beastxpy
COPY examples ./examples
COPY tools ./tools

RUN python3 -m pip install --upgrade pip \
    && python3 -m pip install . \
    && python3 -c "import beastxpy; print('beastxpy', beastxpy.__version__)"

# The BEAST jars are committed in beastxpy/tools/jars/, so they arrive with the
# package data and Gate 3 works offline.  Both native BEAGLE ABIs are built
# above, so `run` works for BEAST 1.10.4 (BEAGLE 3.1.2) and BEAST X 10.5.0
# (BEAGLE 4.0.1) without a mount.
ENV BEASTX_BEAGLE_1_10_4_LIB=/opt/beagle/3.1.2/lib \
    BEASTX_BEAGLE_10_5_0_LIB=/opt/beagle/4.0.1/lib

# ---------------------------------------------------------------------------
# Unprivileged runtime
# ---------------------------------------------------------------------------
RUN groupadd --gid "${BEASTXPY_GID}" beastxpy \
    && useradd --uid "${BEASTXPY_UID}" --gid beastxpy --create-home --shell /usr/sbin/nologin beastxpy \
    && mkdir -p /work \
    && chown -R beastxpy:beastxpy /work /opt/beastxpy

USER beastxpy
WORKDIR /work

ENTRYPOINT ["beastxpy"]
CMD ["--help"]

LABEL org.opencontainers.image.title="BeastXPy" \
      org.opencontainers.image.version="0.1.3" \
      org.opencontainers.image.description="Reproducible BEAST 1 divergence-time estimation" \
      org.opencontainers.image.licenses="MIT AND LGPL-2.1-only"
