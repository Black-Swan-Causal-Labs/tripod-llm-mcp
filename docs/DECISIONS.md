# Decisions log - tripod-llm-mcp

Newest first. The engine (ingestion, element-grid scoring, stamped renders,
Skills over MCP) is shared with
[tripod-ai-mcp](https://github.com/Black-Swan-Causal-Labs/tripod-ai-mcp); its
decisions log holds the engine's history. This log covers what is specific to
TRIPOD-LLM.

## 2026-12-07 · Benchmark: the guideline authors' own completed checklist (NYUTron)

The TRIPOD-LLM paper's Supplementary Table 1 is a checklist the guideline
authors completed for NYUTron (Jiang et al., *Nature* 2023;619:357-362),
declared D+E+H with classification and outcome-forecasting tasks. We scored
the same 25-page PDF blind (fan-out, claude-sonnet-5-5) under the same
declaration and compared item by item. Their table gives a page, "N/A" or
"None" per item (49 rows; the abstract is one row, compared with our 12
abstract leaves as a group).

| Comparison | Agreement |
|---|---|
| Lenient - our `partial` counts as reported (their page-reference format) | **42/49 (86%)** |
| Strict - only our `reported` counts | 26/49 (53%) |

The lenient-strict gap is 16 items they cite and we score `partial`: the item
is addressed, but not every required element (for example, 13 names the IRB
but not consent; the title names neither population nor outcome). Of the 7
lenient disagreements:

- 3 follow the guideline's own scope tags where the authors' table does not:
  7a is restricted to generative tasks (NYUTron is classification) yet carries
  a page; 14c/14d apply to H studies (NYUTron includes a prospective
  deployment) yet are marked N/A. We score 7a out of scope and 14c/14d
  `not_reported`.
- 1 is an ingestion limit: 16c cites Extended Data tables that PDF text
  extraction did not recover.
- 3 are stricter calls: 7b, 19b and 19e, where the authors cite a page and our
  scorers found only general statements.

Ingestion note: Nature's layout (no Abstract heading, unheaded introduction,
Methods after Discussion) put ~4.5k characters of introduction in the
detected abstract. "Abstract" and "Introduction" headings were inserted at the
true boundaries before scoring (no other change to the text). Making the
sectioner handle this layout is follow-up work.

## 2026-12-07 · First test runs on three published LLM studies

Scored end to end with the fan-out skill (claude-sonnet-5-5, pinned), through
the real tool surface. All three were accepted by the server's grid
validation; every evidence quote resolved.

| Paper | Declaration | Leaves |
|---|---|---|
| Rosenzveig et al., *J Am Heart Assoc* 2024 (PMC11935728) - LLM answers to pulmonary-embolism patient questions | E · QA | 51 |
| Song et al., *JAMA Netw Open* 2025 (PMC12541540) - on-site LLM assistant for ED discharge notes | D+E · DG | 54 |
| Chiang et al., *Headache* 2024 (PMC12128507) - fine-tuned models extracting headache frequency | D+E · TP, C | 54 |

Declaration calls worth recording: the ED study further pre-trained and
instruction-tuned Llama 3 (D) and had physicians edit its drafts for 50 past
cases - a simulated workflow, so E, not H (H needs real use inside care).

The runs found five defects in the shared ingestion and runner code, fixed in
both repositories with regression tests:

1. JAMA papers carry several `<abstract>`s; the key-points box was ingested and
   the real structured abstract dropped.
2. JAMA's Article Information (funding, role of funder, conflicts, data
   sharing) lives in `<author-notes>` and was dropped; the correspondence block
   is now explicitly excluded (contact details never enter the scored text).
3. A 5.5k-character research letter with no headings was gated as
   abstract-only (11 of 51 leaves scored).
4. `corpus_run` never passed the declaration to the judge (every real batch
   run would fail).
5. Grid-completeness: one scorer omitted a conditional element and another
   wrote a verdict contradicting its own grid. The server rejected both, as
   designed; the orchestrator now pre-checks every grid before submitting.

## 2026-11-30 · Spec tripod-llm-0.1.0 (preview)

**Source.** Gallifant et al., Nat Med 2025;31:60-69 (PMC12104976): Table 2
(48 sub-items of 19 items), Table 3 (12 abstract items), Table 1 (designs and
tasks). TRIPOD-LLM publishes no item-level adherence tool, so each leaf's
required elements are our decomposition of the checklist wording. 47 of 60
leaves adapt elements from the validated tripod-ai-0.2.1 spec
(`tripod_ai_analogue` names the source leaf); 13 are `checklist_only`.

**Modular scope.** Each leaf carries `designs` (M/D/E/H) and `tasks` copied
from Tables 2-3. A study declares `research_designs` and `llm_tasks`; a leaf is
in scope when it shares a design and applies to all tasks or shares one.
Typical denominators: E with one task 51; E+H 56; D+E 54; all 60. TP (text
processing) and CA (conversational agent) carry no code in the paper; the
codes are ours.

**Existing-LLM rule** (Table 2 note). For a model the authors did not build,
developer-only facts (training data and dates, architecture, alignment,
training compute) are satisfied by citing the developer's documentation or
stating that the information is unavailable. Silence is not. It never covers
what the authors did themselves (prompts, inference settings, evaluation data,
inference compute). Encoded as prompt rule 14 and in the notes of the affected
leaves.

**Strict calls, deliberately literal** (reviewers may disagree; recorded so the
choice is visible):

- A citation attached only to a model's name ("GPT-4 [ref]") does not satisfy
  the training-data elements; the reference must be offered for those details.
- 5e: handling of data imbalance is a core element even for generative tasks;
  an explicit "not rebalanced" statement satisfies it.
- 1 / 2a (title, abstract): five core elements (action, LLM, task, population,
  outcome or task target), so `partial` will be common.
- 12 (compute): training compute is owed only when the authors trained or
  tuned; inference compute always.
- 16b: "for each data source / split" elements are conditional on there being
  more than one source / a split.
- 19g: a qualifying next step names a population or setting, a study design,
  or a readiness judgement; trying other or newer LLMs, prompts or tasks does
  not qualify (adapted from TRIPOD+AI 27c, spec 0.2.1).

**Status: preview.** No independent human coding exists to validate against;
every render and the README say so.
