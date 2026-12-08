---
id: latex-thesis-architect
name: latex-thesis-architect
title: "LaTeX Thesis Architect & BibTeX Sync"
description: "Scaffolds modular LaTeX thesis chapters, equations, tables, figures, and synchronized references.bib with clean compilation checks."
category: workflow
status: active
version: 1.0.0
triggers:
  - "latex section"
  - "draft chapter"
  - "bibtex sync"
---
# LaTeX Thesis Architect

1. Inspect existing `.tex`, `.cls`, `.sty`, and `.bib` files before creating or editing chapters so macros, packages (`biblatex`/`natbib`, `booktabs`, `amsmath`), and label prefixes (`sec:`, `fig:`, `tab:`, `eq:`) match the university template.
2. Write modular `.tex` chapter files using semantic labels, booktabs tables, and verified `\cite{}` keys only.
3. Never overwrite existing chapters with `write_file`; apply surgical `edit_file` updates.
4. After edits, offer to verify compilation (`latexmk` / `pdflatex` + `bibtex` / `biber`) with explicit user approval.
