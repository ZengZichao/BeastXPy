#!/usr/bin/env python3
"""Rebuild ``beastxpy/data/xml_attributes.json`` from the packaged BEAST jars.

The file records, for every parser element of BEAST 1.10.4 and BEAST X 10.5.0,
which XML attributes the parser declares, their type, whether they are required
and - when BEAST declares an allowed-value list - the accepted values.  Gate 1
uses it to reject documents BEAST rejects: an unknown attribute, a value that
is not an integer/float/boolean, or a value outside BEAST's own enumeration.

The data comes from the *official* jars shipped in ``beastxpy/tools/jars`` via
``tools/java/BxpAttributeRules.java``; nothing is hand-written and no document
is invented.  The probe only constructs the parser store, it never runs a
chain.

Only attributes that a parser declares in a syntax rule are recorded.  Some
BEAST parsers read an attribute without declaring a rule (for example
``mean``/``stdev`` on ``logNormalPrior``), so ``validate`` treats an attribute
that is unknown for one element but known for another as legal; a completely
unknown name (``foo="bar"``) is still rejected.  That keeps Gate 1 free of
false positives on valid BEAST documents.

Usage::

    python tools/patch_xml_attributes.py            # rebuild in place
    python tools/patch_xml_attributes.py --check    # CI drift guard
    python tools/patch_xml_attributes.py --jar-dir DIR

Requires a JDK (``java`` and ``javac``).  Without one the command exits 2
instead of writing a partial file.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Tuple

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = PROJECT_ROOT / "beastxpy" / "data" / "xml_attributes.json"
PROBE_SOURCE = PROJECT_ROOT / "tools" / "java" / "BxpAttributeRules.java"
JAR_DIR = PROJECT_ROOT / "beastxpy" / "tools" / "jars"
SCHEMA = "beastxpy-xml-attributes"
SCHEMA_VERSION = 1
VERSIONS = ("1.10.4", "10.5.0")

#: Java class name -> short type name used by the validator.  A type outside
#: this table is recorded verbatim and never checked, so a new BEAST type can
#: not turn into a false positive.
TYPE_NAMES = {
    "java.lang.Integer": "int",
    "java.lang.Long": "long",
    "java.lang.Double": "float",
    "java.lang.Boolean": "boolean",
    "java.lang.String": "string",
    "[Ljava.lang.Double;": "float-array",
    "[Ljava.lang.Integer;": "int-array",
    "[Ljava.lang.String;": "string-array",
}


def _find_executable(name: str) -> Optional[str]:
    candidates: List[Optional[str]] = []
    home = os.environ.get("JAVA_HOME")
    if home:
        candidates.append(str(Path(home) / "bin" / name))
    candidates.append(os.environ.get("BEASTX_JAVA" if name == "java" else "BEASTX_JAVAC"))
    candidates.append(shutil.which(name))
    for candidate in candidates:
        if candidate and Path(candidate).is_file() and os.access(candidate, os.X_OK):
            return candidate
    return None


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _run(command: Sequence[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        list(command),
        cwd=str(cwd),
        capture_output=True,
        text=True,
        timeout=300,
    )


def probe_jar(jar: Path, javac: str, java: str, workdir: Path) -> Dict[str, Any]:
    """Compile and run the probe against one jar; returns parsed attributes."""
    classes = workdir / "classes"
    classes.mkdir(parents=True, exist_ok=True)
    compile_proc = _run(
        [
            javac,
            "-encoding",
            "UTF-8",
            "-source",
            "8",
            "-target",
            "8",
            "-cp",
            str(jar),
            "-d",
            str(classes),
            str(PROBE_SOURCE),
        ],
        workdir,
    )
    if compile_proc.returncode != 0:
        raise RuntimeError(
            f"could not compile {PROBE_SOURCE.name}: {compile_proc.stderr.strip()[:400]}"
        )
    classpath = os.pathsep.join([str(jar), str(classes)])
    run_proc = _run([java, "-Dfile.encoding=UTF-8", "-cp", classpath, "BxpAttributeRules"], workdir)
    if run_proc.returncode != 0:
        raise RuntimeError(
            f"BxpAttributeRules failed for {jar.name}: {run_proc.stderr.strip()[:400]}"
        )
    attributes: Dict[str, Dict[str, Dict[str, Any]]] = {}
    beast_version = ""
    lines = 0
    for line in run_proc.stdout.splitlines():
        fields = line.split("\t")
        if fields[0] == "BEAST_VERSION" and len(fields) >= 2:
            beast_version = fields[1].strip()
            continue
        if fields[0] != "ATTR" or len(fields) < 6:
            continue
        _, element, name, java_type, optional, values = fields[:6]
        if not element or not name:
            continue
        entry: Dict[str, Any] = {
            "type": TYPE_NAMES.get(java_type, java_type or "unknown"),
            "optional": optional == "OPTIONAL",
        }
        allowed = [value for value in values.split("|") if value]
        # A value equal to the attribute name means BEAST built the allowed
        # list from (name, description) pairs; that extraction is unusable, so
        # no enumeration is recorded and no value is rejected.
        if allowed and name not in allowed:
            entry["values"] = sorted(set(allowed))
        attributes.setdefault(element, {})[name] = entry
        lines += 1
    ordered = {
        element: dict(sorted(attrs.items())) for element, attrs in sorted(attributes.items())
    }
    return {
        "beast_version": beast_version,
        "attributes": ordered,
        "count": lines,
    }


def build_spec(jar_dir: Path = JAR_DIR) -> Dict[str, Any]:
    javac = _find_executable("javac")
    java = _find_executable("java")
    if javac is None or java is None:
        raise RuntimeError(
            "java/javac not found; set JAVA_HOME (the attribute table must be "
            "generated from the official jars, not hand-written)"
        )
    temp_root = Path(tempfile.mkdtemp(prefix="bxp-attrs-"))
    per_version: Dict[str, Any] = {}
    provenance: Dict[str, Any] = {}
    try:
        for version in VERSIONS:
            jar = jar_dir / f"beast-{version}.jar"
            if not jar.is_file():
                raise RuntimeError(f"missing official jar: {jar}")
            result = probe_jar(jar, javac, java, temp_root / version.replace(".", "_"))
            per_version[version] = result["attributes"]
            provenance[version] = {
                "jar": jar.name,
                "jar_sha256": _sha256(jar),
                "beast_version": result["beast_version"] or version,
                "parsers_with_attributes": len(result["attributes"]),
                "attribute_rules": result["count"],
            }
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)
    return {
        "schema": SCHEMA,
        "version": SCHEMA_VERSION,
        "provenance": {
            "generator": "tools/patch_xml_attributes.py",
            "policy": (
                "attribute names, types, required flags and allowed values are "
                "read from the official BEAST parser rules (AttributeRule / "
                "StringAttributeRule); nothing is hand-written"
            ),
            "jars": provenance,
        },
        "attributes": per_version,
    }


def render(spec: Dict[str, Any]) -> str:
    return json.dumps(spec, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument("--jar-dir", default=str(JAR_DIR), help="directory holding beast-<ver>.jar")
    parser.add_argument("--out", default=str(OUTPUT_PATH), help="output JSON path")
    parser.add_argument("--check", action="store_true", help="verify the committed file is current")
    args = parser.parse_args(argv)

    try:
        spec = build_spec(Path(args.jar_dir))
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    rendered = render(spec)
    out = Path(args.out)
    if args.check:
        current = out.read_text(encoding="utf-8") if out.exists() else ""
        if current == rendered:
            counts = spec["provenance"]["jars"]
            summary = ", ".join(
                f"{version}: {counts[version]['parsers_with_attributes']} elements"
                for version in VERSIONS
            )
            print(f"xml_attributes.json is in sync ({summary})")
            return 0
        print(
            "xml_attributes.json is OUT OF SYNC; regenerate with "
            "`python tools/patch_xml_attributes.py`",
            file=sys.stderr,
        )
        return 1
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(rendered, encoding="utf-8")
    counts = spec["provenance"]["jars"]
    print(
        f"wrote {out} "
        + ", ".join(
            f"({version}: {counts[version]['parsers_with_attributes']} elements, "
            f"{counts[version]['attribute_rules']} attributes)"
            for version in VERSIONS
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
