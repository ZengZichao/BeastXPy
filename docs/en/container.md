# Containers

[English](container.md) | [中文](../zh/container.md)

Two definitions ship with the source: `deploy/Dockerfile` and `deploy/apptainer.def`. Print them without opening the repository:

```
beastxpy container --print docker
beastxpy container --print apptainer
```

The command prints the file verbatim and builds nothing. The definitions live next to the `beastxpy` package in a **source checkout**; a plain wheel install carries no `deploy/` directory, so there `container --print` exits 2 and points you at the source tree (or copy the two files from it).

## What the image contains

Python 3.10, JDK 17, both BEAST jars from `beastxpy/tools/jars/`, native BEAGLE 3.1.2 and 4.0.1 compiled from source, and BeastXPy 0.1.3. It runs as the unprivileged user `beastxpy` (uid 10001) and its entrypoint is `beastxpy`. The base image is pinned by digest, and both the downloaded and the offline BEAGLE archive must match a pinned SHA-256; the build fails on an empty or wrong digest.

Building both libraries is what lets one image run either distribution: BEAST X 10.5.0 needs the 4.0.x ABI, BEAST 1.10.4 the 3.1.x one. They use different build systems upstream — 4.0.1 ships CMake, 3.1.2 only autotools — so the recipe branches on which build file the unpacked archive contains. The definitions are never built by the CLI: `container --print` only prints them.

## Build and run

```
docker build -f deploy/Dockerfile -t beastxpy:0.1.3 .
docker run --rm beastxpy:0.1.3 --version
docker run --rm -v "$PWD:/work" beastxpy:0.1.3     generate --config /work/config.yaml --beast-validate
```

For an offline build, put `beagle-lib.tar.gz` in `deploy/beagle/` first. See `deploy/README.md` for mirrors, the BEAGLE version pairing and the licensing position.

## What is verified

`.github/workflows/container.yml` rebuilds the image and runs the checks below whenever `deploy/` changes, and on demand. It loads the image into the runner and never pushes it.

```
docker build -f deploy/Dockerfile -t beastxpy:ci .
docker run --rm beastxpy:ci --version
docker run --rm beastxpy:ci capabilities
docker run --rm --entrypoint id beastxpy:ci
docker run --rm beastxpy:ci check-environment
```

The same checks are what a maintainer runs by hand. The workflow is the only automated evidence for the recipe, so treat the image as unverified until its latest run is green: `--version` reporting the declared version, the process running as `uid=10001`, `check-environment` resolving JDK 17 and both jars, `capabilities` exiting 0, and both native BEAGLE builds present on disk (`/opt/beagle/3.1.2/lib` and `/opt/beagle/4.0.1/lib`).

**Not verified:** an Apptainer build — hosted runners cannot run `apptainer build` without extra user-namespace setup, so `deploy/apptainer.def` remains a manual check — and a native MCMC inside the image. The libraries are present, but no likelihood run is recorded for either distribution, so no native run inside the image is claimed to work.
