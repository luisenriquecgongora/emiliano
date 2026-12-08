---
id: citation-grounding-audit
name: citation-grounding-audit
title: "Zero-Hallucination Citation & DOI Grounding Audit"
description: "Verifies every \\cite{} key and claim against BibTeX, Zotero, OpenAlex, or arXiv records and flags ungrounded or retracted sources."
category: workflow
status: active
version: 1.0.0
triggers:
  - "audit citations"
  - "verify bibtex"
  - "check doi"
---
# Citation & DOI Grounding Audit (OpenScholar / PaperQA2 Loop)

1. Extract every citation key (`\cite{...}`, `\parencite{...}`, `\textcite{...}`) from the draft or `.tex` files and cross-reference against `references.bib`.
2. For each cited entry, verify author list, publication year, venue, and DOI/arXiv ID via OpenAlex/arXiv/Zotero MCP or local source files.
3. Flag any citation that is missing from `references.bib`, has mismatched metadata, lacks a verifiable DOI/URL, or appears retracted.
4. Output a concise verification table (`Key | Status | Verified DOI | Action Required`) and offer exact `.bib` patches.
