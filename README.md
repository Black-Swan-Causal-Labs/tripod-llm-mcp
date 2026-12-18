# TRIPOD-LLM Checklist MCP (preview)

<!-- mcp-name: com.blackswancausallabs/tripod-llm-mcp -->

[![DOI: 10.5281/zenodo.25368487](https://zenodo.org/badge/DOI/10.5281/zenodo.25368487.svg)](https://doi.org/10.5281/zenodo.25368487)

An MCP server that operationalizes the **TRIPOD-LLM** reporting guideline
(Gallifant et al., *Nature Medicine* 2025;31:60-69) as a provenanced instrument
for measuring how completely a study that develops, fine-tunes, prompt-engineers
or evaluates a **large language model in health** reports what the checklist
requires.

It answers one question, per item, with evidence: *did this paper report this?*
It does **not** judge whether the study was well done.

> **Preview.** This server shares its architecture with
> [tripod-ai-mcp](https://github.com/Black-Swan-Causal-Labs/tripod-ai-mcp),
> which has been validated against independent human coding. TRIPOD-LLM has
> been benchmarked against one paper so far: it agrees with the guideline
> authors' own completed checklist for NYUTron on 86% of items, and is stricter
> where it differs (`docs/DECISIONS.md`). Treat its output as a structured
> first pass, not a measurement.

## How it works

**Verdicts are derived, not asserted.** Each checklist item is decomposed into
required elements. The assessor marks every element `present` / `absent` /
`not_triggered`, and the server computes the verdict:

| element grid | verdict |
|---|---|
| every triggered element present | `reported` |
| some present, some absent | `partial` |
| every triggered element absent | `not_reported` |
| nothing triggered at all | `not_applicable` |

A verdict that contradicts its own grid is rejected. Evidence quotes must be
verbatim and are resolved to character spans; the finished checklist carries a
provenance stamp bound to the exact text, spec and prompt.

**Structure.** 19 published items become **60 scoreable leaves**: the 48 items
of the main checklist and the 12 items of *TRIPOD-LLM for Abstracts* (`2a`-`2l`).

**TRIPOD-LLM is modular, so the declaration sets the denominator.** Every leaf
carries the research designs and LLM tasks it applies to (Tables 2-3 of the
guideline). You declare both, and a leaf is in scope when it shares a design and
applies to all tasks or shares one:

- `research_designs`: `M` LLM methods · `D` de novo development (incl.
  substantial fine-tuning) · `E` evaluation · `H` evaluation inside a healthcare
  setting
- `llm_tasks`: `TP` text processing · `C` classification · `QA` long-form QA ·
  `IR` information retrieval · `CA` conversational agent · `DG` documentation
  generation · `SS` summarization/simplification · `MT` machine translation ·
  `OF` outcome forecasting

Declared, never inferred. Leaves outside the declaration render as **out of
scope**, distinct from `not_reported`.

**Existing LLMs.** Following the guideline's own note, when a study uses a model
it did not build, developer-only facts (training data and dates, architecture,
alignment, training compute) are satisfied by citing the developer's
documentation or stating that the information is not available. Silence is not.

## Where the elements come from

TRIPOD-LLM publishes a checklist but no item-level adherence tool. Where an LLM
item descends from a TRIPOD+AI item (ethics, open science, patient and public
involvement, participants, limitations, usability, next steps), its elements are
adapted from tripod-ai-mcp's validated spec, so the two instruments read
consistently. The rest are our decomposition of the checklist wording. Every
element is re-worded in our own words; this is **not a substitute for the
published checklist** ([tripod-statement.org](https://www.tripod-statement.org/),
[tripod-llm.vercel.app](https://tripod-llm.vercel.app/)).

## Review flow

```
parse_manuscript         → SectionMap with character-offset, source-tagged spans
assess_manuscript        → the rubric + prompt for YOU to run (scaffold mode)
submit_scaffold_verdicts → validates, resolves evidence, returns the STAMPED artifact
```

The stamped render returned in `report` is the **artifact of record**.

### The fan-out skill, served by the server

The server ships an orchestration skill that splits the leaves across parallel
scoring subagents, merges them with integrity checks, and submits once. It is
delivered over MCP via the
[Skills extension](https://modelcontextprotocol.io/seps/2640-skills-extension)
(SEP-2640) at `skill://tripod-llm-checklist-fanout/SKILL.md`; clients without the
extension see it as an ordinary resource.

## Install

```bash
pip install tripod-llm-mcp
```

```json
{
  "mcpServers": {
    "tripod-llm-checklist": {
      "command": "tripod-llm-mcp"
    }
  }
}
```

## Attribution

TRIPOD-LLM is the work of Gallifant, Afshar, Ameen and colleagues. This server is
an independent implementation and is not endorsed by the TRIPOD group.

Part of the Black Swan Causal Labs TRIPOD family: `tripod-ai-mcp` (TRIPOD+AI),
`tripod-llm-mcp` (TRIPOD-LLM), `tripod-srma-mcp` (TRIPOD-SRMA).

Apache-2.0.
