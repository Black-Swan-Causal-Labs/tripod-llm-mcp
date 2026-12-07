"""Spec layer: versioned, validated access to the encoded TRIPOD-LLM checklist."""

from __future__ import annotations

import functools
import re
from importlib import resources
from typing import Any

import yaml

EXPECTED_LEAF_COUNT = 60   # 48 main-checklist leaves + 12 abstract leaves (2a-2l)
EXPECTED_ITEM_COUNT = 19
DEFAULT_VERSION = "tripod-llm-0.1.0"

SECTIONS = ("title", "abstract", "introduction", "methods", "open_science",
            "ppi", "results", "discussion", "other")
VERDICTS = ("reported", "partial", "not_reported", "not_applicable")

# TRIPOD-LLM is MODULAR on two axes (Gallifant et al., Nat Med 2025, Table 1-3).
# Every leaf is tagged with the research designs and the LLM tasks it applies
# to; a study declares its own designs and tasks, and a leaf is in scope when
# it shares at least one design AND (it applies to all tasks OR shares a task).
# The declaration sets the denominator exactly as study_type does in TRIPOD+AI,
# so it is declared, never inferred.
DESIGNS = ("M", "D", "E", "H")
DESIGN_LABELS = {"M": "LLM methods", "D": "de novo LLM development",
                 "E": "LLM evaluation", "H": "LLM evaluation in healthcare settings"}
TASKS = ("TP", "C", "QA", "IR", "CA", "DG", "SS", "MT", "OF")
TASK_LABELS = {"TP": "text processing", "C": "classification",
               "QA": "long-form question answering", "IR": "information retrieval",
               "CA": "conversational agent", "DG": "documentation generation",
               "SS": "summarization and simplification", "MT": "machine translation",
               "OF": "outcome forecasting"}
# TP and CA carry no code in the paper's Table 2 (no item is restricted to
# them); the codes are ours.


def make_declaration(designs: list[str] | str, tasks: list[str] | str) -> str:
    """Canonical declaration string, e.g. 'designs=E,H; tasks=QA,SS'.

    It travels through assessment, stamp and render in the slot TRIPOD+AI uses
    for study_type, so one value fully determines the denominator.
    """
    def norm(v, allowed, name):
        if isinstance(v, str):
            v = [x for x in re.split(r"[,\s;+]+", v) if x]
        vs = {str(x).strip().upper() for x in v}
        bad = sorted(vs - set(allowed))
        if not vs or bad:
            raise SpecError(
                f"{name} must be a non-empty subset of {list(allowed)}"
                + (f"; unknown {bad}" if bad else ""))
        return sorted(vs, key=allowed.index)
    d = norm(designs, DESIGNS, "research_designs")
    t = norm(tasks, TASKS, "llm_tasks")
    return f"designs={','.join(d)}; tasks={','.join(t)}"


def parse_declaration(study_type: str) -> tuple[set[str], set[str]]:
    m = re.fullmatch(r"designs=([A-Z,]+); tasks=([A-Z,]+)", study_type.strip())
    if not m:
        raise SpecError(
            f"Unknown study declaration {study_type!r}. Declare research_designs "
            f"(subset of {list(DESIGNS)}) and llm_tasks (subset of {list(TASKS)}).")
    d, t = set(m.group(1).split(",")), set(m.group(2).split(","))
    if not d <= set(DESIGNS) or not t <= set(TASKS):
        raise SpecError(f"Bad declaration {study_type!r}")
    return d, t


def leaf_in_scope(leaf: dict[str, Any], designs: set[str], tasks: set[str]) -> bool:
    if not set(leaf["designs"]) & designs:
        return False
    return leaf["tasks"] == "all" or bool(set(leaf["tasks"]) & tasks)


ELEMENT_KINDS = ("core", "conditional")

# Two section vocabularies exist and must not be conflated. A leaf's `section`
# is its grouping in the PUBLISHED CHECKLIST, which the render reproduces -
# TRIPOD+AI groups items under headings like OPEN SCIENCE and PATIENT & PUBLIC
# INVOLVEMENT that are not manuscript headings at all. Where the EVIDENCE for
# such a leaf actually lives in a manuscript is a different question, answered
# by the ingester's canonical manuscript sections. This map translates one to
# the other, as a hint for the scorer; it is derived from `section`, so it is
# computed here rather than duplicated onto all 64 leaves.
EVIDENCE_SECTIONS = {
    "title":        ("front matter (before the abstract)",),
    "abstract":     ("abstract",),
    "introduction": ("introduction",),
    "methods":      ("methods",),
    # Funding, conflicts, protocol, registration, data and code availability are
    # printed as back matter by most journals, and land in `other` - though some
    # journals put availability statements inside methods or after the
    # discussion.
    "open_science": ("back matter / other", "methods", "discussion"),
    "ppi":          ("back matter / other", "methods"),
    "results":      ("results",),
    "discussion":   ("discussion",),
    "other":        ("other",),
}


def evidence_sections(leaf: dict[str, Any]) -> tuple[str, ...]:
    """Where a leaf's evidence plausibly lives in a manuscript."""
    return EVIDENCE_SECTIONS[leaf["section"]]
ELEMENTS_SOURCES = ("tripod_ai_adapted", "checklist_only")


def leaves_for_study_type(spec: dict[str, Any], study_type: str) -> list[str]:
    """Leaf ids in scope for a declaration (see make_declaration), spec order.

    Named for parity with tripod-ai-mcp; `study_type` here is the canonical
    declaration string 'designs=...; tasks=...'.
    """
    designs, tasks = parse_declaration(study_type)
    return [it["id"] for it in spec["items"] if leaf_in_scope(it, designs, tasks)]


def required_elements(leaf: dict[str, Any], kind: str | None = None) -> list[dict[str, Any]]:
    """A leaf's required elements, optionally filtered to core or conditional."""
    els = leaf.get("required_elements", [])
    return [e for e in els if kind is None or e["kind"] == kind]


class SpecError(ValueError):
    pass


def available_versions() -> list[str]:
    files = resources.files("tripod_llm_mcp.specs")
    return sorted(
        p.name.removesuffix(".yaml")
        for p in files.iterdir()
        if p.name.endswith(".yaml")
    )


@functools.lru_cache(maxsize=8)
def load_spec(version: str = DEFAULT_VERSION) -> dict[str, Any]:
    """Load and structurally validate a spec version."""
    ref = resources.files("tripod_llm_mcp.specs").joinpath(f"{version}.yaml")
    try:
        raw = ref.read_text(encoding="utf-8")
    except FileNotFoundError:
        raise SpecError(
            f"Unknown spec version {version!r}. Available: {available_versions()}"
        ) from None
    spec = yaml.safe_load(raw)
    _validate(spec)
    return spec


def _validate(spec: dict[str, Any]) -> None:
    items = spec.get("items", [])
    ids = [it["id"] for it in items]
    if len(ids) != len(set(ids)):
        raise SpecError("Duplicate leaf ids in spec")
    if len(items) != EXPECTED_LEAF_COUNT:
        raise SpecError(f"Expected {EXPECTED_LEAF_COUNT} leaves, found {len(items)}")
    item_nos = {it["item_no"] for it in items}
    if item_nos != set(range(1, EXPECTED_ITEM_COUNT + 1)):
        raise SpecError(f"Expected item_no 1..{EXPECTED_ITEM_COUNT}, found {sorted(item_nos)}")

    by_id = {it["id"]: it for it in items}
    for it in items:
        if it["section"] not in SECTIONS:
            raise SpecError(f"Leaf {it['id']}: bad section {it['section']!r}")
        for pid in it.get("paired_with", []):
            if pid not in by_id:
                raise SpecError(f"Leaf {it['id']}: pairs with unknown leaf {pid!r}")
            if it["id"] not in by_id[pid].get("paired_with", []):
                raise SpecError(f"Pairing not symmetric: {it['id']} -> {pid}")
        if it.get("applicability") == "conditional" and not it.get("applicability_rule"):
            raise SpecError(f"Leaf {it['id']}: conditional without applicability_rule")
        ds = it.get("designs")
        if not ds or not set(ds) <= set(DESIGNS):
            raise SpecError(f"Leaf {it['id']}: designs must be a non-empty subset "
                            f"of {list(DESIGNS)}, got {ds!r}")
        ts = it.get("tasks")
        if ts != "all" and (not ts or not set(ts) <= set(TASKS)):
            raise SpecError(f"Leaf {it['id']}: tasks must be 'all' or a subset "
                            f"of {list(TASKS)}, got {ts!r}")
        if it.get("elements_source") not in ELEMENTS_SOURCES:
            raise SpecError(
                f"Leaf {it['id']}: elements_source must be one of "
                f"{list(ELEMENTS_SOURCES)}, got {it.get('elements_source')!r}"
            )
        els = it.get("required_elements")
        if not els:
            raise SpecError(f"Leaf {it['id']}: no required_elements")
        el_ids = [e["id"] for e in els]
        if len(el_ids) != len(set(el_ids)):
            raise SpecError(f"Leaf {it['id']}: duplicate element ids")
        for e in els:
            if e["kind"] not in ELEMENT_KINDS:
                raise SpecError(
                    f"Element {e['id']}: kind must be one of {list(ELEMENT_KINDS)}"
                )
            # A conditional element is meaningless without the condition that
            # brings it into the required set.
            if e["kind"] == "conditional" and not e.get("trigger"):
                raise SpecError(f"Element {e['id']}: conditional without a trigger")
            if e["kind"] == "core" and e.get("trigger"):
                raise SpecError(
                    f"Element {e['id']}: core elements must not carry a trigger"
                )
            if not str(e.get("text", "")).strip():
                raise SpecError(f"Element {e['id']}: empty text")
        # A leaf with exactly one required element is BINARY: `partial` is
        # arithmetically unreachable for it. Its rubric must say so, or an
        # assessor will be told to look for a verdict the server will reject.
        # (This invariant was added after a real submission was rejected for
        # returning `partial` on a single-element leaf whose notes invited it.)
        if len(els) == 1 and "BINARY" not in it["assessor_notes"]:
            raise SpecError(
                f"Leaf {it['id']}: has one required element, so `partial` is "
                "unreachable, but its assessor_notes do not say so. Either "
                "split the element or document the leaf as BINARY."
            )
        # Every leaf needs at least one path to `reported`. A leaf of only
        # conditional elements can have an empty required set, which is the
        # not_applicable case, so it must be gated conditionally.
        if not any(e["kind"] == "core" for e in els) and it["applicability"] != "conditional":
            raise SpecError(
                f"Leaf {it['id']}: all elements conditional, so its required set "
                "can be empty, but applicability is not conditional"
            )


def get_leaf(leaf_id: str, version: str = DEFAULT_VERSION) -> dict[str, Any]:
    spec = load_spec(version)
    for it in spec["items"]:
        if it["id"] == leaf_id:
            return it
    raise SpecError(f"Unknown leaf id {leaf_id!r} in {version}")
