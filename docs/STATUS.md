# Status

Last updated 2026-12-07.

**tripod-llm-mcp 0.1.0 - preview.** Spec `tripod-llm-0.1.0`: 60 leaves (48 main
items + 12 abstract items), 148 required elements, modular scope by research
design (M/D/E/H) and LLM task. 115 tests pass
(`.venv/bin/python -m pytest -q`).

- **Test runs:** three published LLM studies scored end to end (see
  `DECISIONS.md`, 2026-12-07). Fully reported: 59% (JAMA Netw Open 2025, D+E),
  41% (Headache 2024, D+E), 19% (JAHA 2024 research letter, E). Renders are kept
  outside the repository (third-party articles).
- **Benchmark:** agrees with the TRIPOD-LLM authors' own completed checklist
  for NYUTron on 86% of items (lenient; 53% strict), stricter where it differs.
- **Not yet validated** on a multi-paper human-coded corpus - the next step
  before any corpus rate is quoted.
- **Release:** planned as part of the TRIPOD bundle (TRIPOD+AI, TRIPOD-LLM,
  TRIPOD-SRMA), "12 Days of Black Swan", December 2026.
