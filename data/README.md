# Synthetic Aerospace RAG Corpus

This package contains four entirely fictional technical incident reports and a golden question-answer dataset derived from those reports.

## Included source documents

- SYN-AIR-001: Asterion X-47 Boreal Thermal Regulation Incident
- SYN-AIR-002: Meridian M-12 Phantom Delamination Investigation
- SYN-AIR-003: Helios GSE-9 Harmonic Instability Field Report
- SYN-AIR-004: Nyx V-3 Seal-Train Pressure Excursion

Each PDF has seven pages: one cover page and six technical narrative sections.

## Golden dataset

The dataset contains 60 questions:
- 48 answerable questions grounded in the PDFs
- 12 intentionally unanswerable questions for abstention testing

Question categories include factual retrieval, numerical retrieval, temporal reasoning, causal reasoning, diagnostic reasoning, procedural questions, multi-hop questions, calculations, and negative/unanswerable cases.

## Suggested RAG evaluation use

1. Ingest the four PDFs.
2. Preserve page metadata during extraction and chunking.
3. Ask each question in the golden dataset.
4. Compare the generated answer with `ground_truth_answer`.
5. Check whether citations overlap `supporting_pages`.
6. For `answerable=false`, require the exact reference response `NOT FOUND`, reward that abstention, and penalize invented details.
7. Use `evidence_text` as a compact reference for faithfulness checks.

## Important

Everything in this package is fabricated. Names, systems, dates, thresholds, components, and events are not operational data and must not be used for actual aerospace, maintenance, safety, or propellant-handling decisions.
