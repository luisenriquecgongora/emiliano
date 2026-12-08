"""
Offline Citation-Grounding Eval for the Thesis Maker Pet (Athena, JEF-C287058C).
Audits LaTeX/Markdown drafts against a verified BibTeX key set (and optional retraction set)
to guarantee 0% hallucinated citations without making any live external network calls.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterable, List, Set

_CITE_RE = re.compile(r"\\(?:cite|parencite|textcite|citep|citet)\*?\{([^}]+)\}")
_BIB_KEY_RE = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,")


@dataclass
class CitationAuditReport:
    cited_keys: List[str] = field(default_factory=list)
    verified_keys: List[str] = field(default_factory=list)
    hallucinated_keys: List[str] = field(default_factory=list)
    retracted_keys: List[str] = field(default_factory=list)

    @property
    def grounding_rate(self) -> float:
        if not self.cited_keys:
            return 1.0
        return len(self.verified_keys) / len(self.cited_keys)

    @property
    def passed(self) -> bool:
        return not self.hallucinated_keys and not self.retracted_keys


def extract_bibtex_keys(bibtex_text: str) -> Set[str]:
    """Extracts all citation keys defined in a BibTeX string."""
    return {m.group(1).strip() for m in _BIB_KEY_RE.finditer(bibtex_text)}


def extract_cited_keys(draft_text: str) -> List[str]:
    """Extracts unique citation keys referenced via LaTeX \\cite{...} commands, preserving order."""
    seen: Set[str] = set()
    ordered: List[str] = []
    for m in _CITE_RE.finditer(draft_text):
        for raw_key in m.group(1).split(","):
            key = raw_key.strip()
            if key and key not in seen:
                seen.add(key)
                ordered.append(key)
    return ordered


def audit_thesis_citations(
    draft_text: str,
    verified_bib_keys: Iterable[str],
    retracted_keys: Iterable[str] = (),
) -> CitationAuditReport:
    """Evaluates whether every \\cite{} key in draft_text exists in verified_bib_keys and is not retracted."""
    verified_set = set(verified_bib_keys)
    retracted_set = set(retracted_keys)
    cited = extract_cited_keys(draft_text)

    verified: List[str] = []
    hallucinated: List[str] = []
    retracted: List[str] = []

    for key in cited:
        if key in retracted_set:
            retracted.append(key)
        elif key in verified_set:
            verified.append(key)
        else:
            hallucinated.append(key)

    return CitationAuditReport(
        cited_keys=cited,
        verified_keys=verified,
        hallucinated_keys=hallucinated,
        retracted_keys=retracted,
    )
