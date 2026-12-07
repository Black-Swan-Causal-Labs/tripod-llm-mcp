---
name: tripod-llm-checklist-fanout
description: >-
  Assess a manuscript against the TRIPOD-LLM reporting checklist FAST by fanning
  the applicable leaves out across parallel scoring subagents, then merging and
  submitting through the tripod-llm-checklist MCP server. Use when a user asks to
  review, score, or assess a study that develops, fine-tunes, prompt-engineers or
  evaluates a large language model in health against TRIPOD-LLM, and the client
  supports subagents (Claude Code CLI, or the Code/Cowork tab). Requires the
  tripod-llm-checklist MCP server connected (11 tools). If subagents are NOT
  available, fall back to a single scaffold pass — see "Fallback" below.
---

# TRIPOD-LLM checklist — parallel fan-out orchestration

You are the **orchestrator**. You do not score the paper yourself; you split the
applicable leaves across parallel subagents, each scoring a few leaves, then you
merge their verdicts and submit them to the MCP server for validation and
rendering.

All MCP calls stay with you. The subagents are pure scorers: they receive the
rubric and manuscript as plain text and return a verdict array. They do NOT need
to reach the MCP tools themselves — keep it that way.

## Step 0 — Settle the declaration FIRST (this is not optional)

TRIPOD-LLM is modular: every leaf is tagged with the research designs and the
LLM tasks it applies to, so the declaration IS the denominator. Declare both.

**research_designs** (one or more):

- **M** — LLM methods: the contribution is a new architecture, computational,
  evaluation or prompting/retrieval method.
- **D** — de novo development: the authors build a language model or
  substantially fine-tune one (pre-training, instruction tuning, RLHF/DPO).
  Prompt engineering an existing model is NOT D.
- **E** — evaluation: assessing an LLM's accuracy, suitability, risks or bias
  on benchmarks, retrospective data, vignettes or exam questions.
- **H** — evaluation in a healthcare setting: the LLM is used inside a real
  clinical/administrative workflow and its integration or impact is studied.
  Clinical *data* alone does not make a study H.

Most published studies are **E**; fine-tune-then-evaluate is **D+E**.

**llm_tasks** (every task the study evaluates): TP text processing, C
classification (incl. multiple-choice QA), QA long-form question answering, IR
information retrieval, CA conversational agent, DG documentation generation,
SS summarization/simplification, MT machine translation, OF outcome forecasting.

If the paper is genuinely ambiguous, **ask the user**. Do not guess: a wrong
declaration silently mis-scopes every rate in the finished artifact.

## Step 1 — Parse the manuscript (you, one MCP call)

Call `parse_manuscript` with the manuscript TEXT (or `parse_pmcid` for an
open-access PMCID). Pass `citation=` with the paper's full APA reference so it
appears on the render. Pass `supplements=` when you have them — LLM papers
routinely put full prompts (9a/9b), inference settings (6c), annotation
guidelines (8a-8c) and evaluation rubrics (7a, 7d) in the supplement, and those
leaves read `not_reported` if the appendix was never ingested.

Keep the returned `text_sha256`.

## Step 2 — Get the scaffold prompt (you, one MCP call)

Call `assess_manuscript` with `mode="scaffold"` and your `research_designs` and `llm_tasks`. It
returns `system` (rules + the full per-leaf element rubric), `user_content` (the
manuscript as ingested — the ONLY text evidence quotes may be copied from),
`leaf_ids`, and `excluded_leaves` (leaves whose designs/tasks do not match the declaration).

Do NOT hand-score. Move to the fan-out.

## Step 3 — Split into batches, keeping related leaves together

Group `leaf_ids` into ~15 batches of about 4. Keep each method leaf with the
result or use leaf it promises, so one scorer judges both halves. Default
grouping over all 60 leaves — drop any id not in `leaf_ids` and merge batches
that shrink below two:

    B01: 1, 2a, 2b, 2c
    B02: 2d, 2e, 2f, 2g
    B03: 2h, 2i, 2j, 2k, 2l
    B04: 3a, 3b, 4, 19d          ← target use ↔ intended use
    B05: 5a, 5b, 5c, 16b         ← data sources/dates ↔ characteristics
    B06: 5d, 5e, 16a, 16d        ← preprocessing/missingness ↔ flow, counts
    B07: 6a, 6b, 11, 12          ← model identity, development, alignment, compute
    B08: 6c, 9a, 9b, 10          ← generation settings and prompting
    B09: 6d, 6e, 7a, 17          ← output ↔ metrics ↔ performance
    B10: 7b, 7c, 7e, 16c         ← outcome definition, comparators, distributions
    B11: 7d, 8a, 8b, 8c          ← human assessors and annotation
    B12: 13, 14a, 14b, 14c
    B13: 14d, 14e, 14f, 15
    B14: 18, 19a, 19b, 19c
    B15: 19e, 19f, 19g

## Step 4 — Dispatch one subagent per batch, IN PARALLEL, with a PINNED model

Send all batch subagents in a single message so they run concurrently.

**Pin the model explicitly** on every subagent (e.g. `model: "fable"`). This is
a provenance requirement: in scaffold mode the server cannot see which model
scored, so unless you pin it you can only honestly stamp the render `model
unspecified`. Pass that SAME model string to `submit` in Step 6.

Give each subagent, as plain context: the whole `system` block, the
`user_content` manuscript, and its assigned leaf ids with a firm instruction to
**score ONLY these ids**.

**Long manuscripts — give scorers a map.** When `user_content` is long (roughly
over 60,000 characters) or carries supplements, list where each section and
each supplementary table or file starts (line numbers from a quick search of the
`<<SECTION ...>>` markers and "Supplementary Table/Figure N" headings), give that
map to every scorer, and tell them to **read the whole manuscript to the end in
chunks**. Supplements are appended after the main text; a scorer that stops early
will score supplement-reported content `not_reported`. (Observed in testing: two
scorers on a 180,000-character review stopped before the supplement and missed
four items the supplement reported.)

Each subagent returns a JSON array, one object per assigned leaf:

    {"id": "<exact leaf id, e.g. 7a — NOT 'Leaf 7a'>",
     "elements": [{"id": "7a.e1", "status": "present|absent|not_triggered"}, ...],
     "verdict": "reported|partial|not_reported|not_applicable",
     "confidence": <0-1 float>,
     "rationale": "<1-3 sentences; for partial, NAME the missing elements>",
     "evidence_quotes": ["<verbatim spans copied EXACTLY, <=300 chars each,
        ONLY for reported/partial>"]}

Tell them, in these words:

- **Fill the element grid first, then read the verdict off it.** All triggered
  elements present → `reported`; some → `partial`; none → `not_reported`;
  nothing triggered at all → `not_applicable`. The server recomputes this and
  **rejects** a verdict that contradicts its own grid.
- **One entry per element, no more and no less.** A missing or extra element id
  is rejected.
- **A core element can never be `not_triggered`.** Only conditional elements
  can, and only when their stated trigger does not hold.
- **`not_applicable` is legal only where the leaf's entry states a conditional
  applicability rule**, and it must name the condition. A requirement the
  authors simply never thought about — fairness, patient and public
  involvement, compute — is `not_reported`.
- **Single-element leaves are BINARY**: `partial` is impossible. Their rubrics
  say so in capitals.
- **Existing LLMs.** For a model the authors did not build, developer-only facts
  (training data and dates, architecture, alignment, training compute) are
  `present` when the paper cites the developer's documentation or says the
  information is not available. Silence stays `absent`. Never extend this to
  what the authors did themselves (prompts, settings, evaluation data).
- **Abstract leaves are scored on the abstract alone.** Quote from inside it.
- **Quotes must be character-for-character** from the manuscript.
- **Evidence must cohere with the grid.** If a quote contains what an element
  marked `absent` asks for, the rationale must say why it does not count.
- **Recoverable means exact arithmetic** (total × stated split; % × stated
  denominator), applied identically to every element, and only when the result
  is a whole number. Expected per-partition event counts never count, even
  when the split was stratified on the outcome.
- Judge completeness of REPORTING, not methodological quality.

## Step 5 — Merge with integrity checks (you) — DO NOT SKIP

1. **Normalize ids.** Strip any `"Leaf "` prefix and stray whitespace.
2. **Verify "not in the text" claims.** If a scorer's rationale or notes say a
   table, figure or supplement "was not ingested", "is not in the text" or "is only
   referenced", search `user_content` for it before submitting. If it is there,
   re-dispatch that batch with a pointer to where it starts. (Figures are images
   and genuinely absent; tables usually are not.)
3. **Check full coverage** against `leaf_ids` — no missing, no duplicates, no
   extras. Re-dispatch a subagent for any dropped leaf.
4. **Check every element grid is complete** before submitting. This is the most
   likely failure: a subagent that returns a verdict but an abbreviated grid.
   Cheaper to catch here than to have `submit` reject the whole array.
5. **Order** the merged objects to match `leaf_ids`.

## Step 6 — Submit (you, one MCP call)

Call `submit_scaffold_verdicts` with `text_sha256`, your merged ordered array,
the SAME `research_designs` and `llm_tasks` from Step 0, and `model` = the pinned model string.
Optionally `report_formats=["html"]` (the default).

The server validates, resolves every quote to a character span, and returns the
provenance-**STAMPED** deliverable. **That stamped render is the artifact of
record — present it.** Do NOT hand-assemble a checklist document; it lacks the
stamp. Offer the .docx on request (`render_checklist_docx`, returns base64).

Read two fields on the way out and mention them if non-empty:
`unresolved_evidence_leaves` (quotes that did not resolve) and
`off_section_evidence_leaves` (abstract leaves supported by body text).

## Fallback — no subagents

Run the `system` prompt against `user_content` yourself in one pass, produce all
verdicts with their grids, and call `submit_scaffold_verdicts` once. Same
deliverable, slower. Stamp `model` honestly (`"unspecified"` unless you can
attest what you ran on).

## Why these guardrails exist

- **Study type first** → it sets the denominator; everything downstream inherits
  the error.
- **Element grid before verdict** → the server enforces the arithmetic, so a
  guessed verdict is a rejected submission, not a quiet inaccuracy.
- **Method↔result pairs in one batch** → the same scorer judges whether the
  promise and the delivery match.
- **Pin the model** → provenance is verified, not a leaked default.
- **MCP calls stay with the orchestrator** → subagents need no server access.
