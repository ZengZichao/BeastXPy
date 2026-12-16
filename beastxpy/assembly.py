"""The single document-assembly path shared by ``generate`` and ``run``.

Before this module existed, :mod:`beastxpy.api` and :mod:`beastxpy.runner` each
built the XML, validated it, and assembled the header comments on their own.
The two copies drifted: custom fragments were spliced by ``generate`` and
silently dropped by ``run``.  Assembly now lives here, so both entry points
produce byte-identical documents from the same configuration and the same
XML structure check findings.
"""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from .model import ModelAssembler
from .models import BEASTConfig
from .reproducibility import fingerprint_comment
from .validator import validate_xml_string
from .xml_writer import write_xml


class AssemblyError(Exception):
    """XML structure check rejected the assembled document.

    Callers translate this into their own error type (``GateError`` for the
    API, ``RunError`` for the runner) while keeping the findings.
    """

    def __init__(self, findings: Sequence[Any], message: str) -> None:
        super().__init__(message)
        self.findings = list(findings)
        self.message = message


def assemble_document(
    config: BEASTConfig,
    version: str,
    header_comments: Optional[Sequence[str]] = None,
) -> Tuple[str, Dict[str, Any], Dict[str, Any], List[Any]]:
    """Assemble and structurally validate one version-targeted document.

    Returns ``(xml_text, auto_priors, sidecar_files, gate1_findings)``.  The
    findings are returned rather than swallowed so a caller can surface
    warnings; an error-level finding raises :class:`AssemblyError` with the
    complete finding list attached.
    """
    assembler = ModelAssembler(config)
    root = assembler.assemble()
    auto_priors = dict(assembler.params.auto_priors)
    sidecars = dict(assembler.sidecar_files)
    comments = list(header_comments or [])
    if config.output.embed_fingerprint is not False:
        comments.append(fingerprint_comment(config))
    xml_str = write_xml(root, beast_version=version, header_comments=comments)
    findings = validate_xml_string(xml_str, beast_version=version, strict=config.control.strict)
    errors = [finding for finding in findings if finding.severity == "error"]
    if errors:
        raise AssemblyError(
            findings,
            "XML structure check failed: "
            + "; ".join(f"{finding.path}: {finding.message}" for finding in errors),
        )
    return xml_str, auto_priors, sidecars, findings
