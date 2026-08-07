"""Phase 6 eval harness. Three tiers, in order of cost:

1. Deterministic checks over all 10 fixtures against evals/expected/*.json:
   zero LLM calls, exact assertions, safe to run on every change to the
   auditor or the reference data.
2. Single-agent baseline comparison: one live Groq call per fixture, no
   isolation, compared against the auditor's findings for the same fixture.
3. Full-run cost and latency: runs the real graph (extract through mediate,
   stopping at the sign-off interrupt) once per fixture with an in-memory
   checkpointer, the same nodes and agents a live consult uses.

Tiers 2 and 3 make real API calls. Set GROQ_CACHE_DIR and VOYAGE_CACHE_DIR to
avoid re-spending on repeat runs; see api/agents/groq.py and
api/retrieval/search.py.

Run: uv run python -m evals.run_eval
"""

import asyncio
import json
import os
import time
from datetime import UTC, datetime
from pathlib import Path

from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import MemorySaver

from api.agents.baseline_reviewer import baseline_review
from api.audit.coverage_floor import check_coverage_floor
from api.audit.run import run_audit
from api.graph.graph import build_graph
from api.graph.state import ConsultId, ConsultState, DrugRef
from fixtures.patient_a import patient_a
from fixtures.patient_b import patient_b
from fixtures.patient_c import patient_c
from fixtures.patient_d import patient_d
from fixtures.patient_e import patient_e
from fixtures.patient_f import patient_f
from fixtures.patient_g import patient_g
from fixtures.patient_h import patient_h
from fixtures.patient_i import patient_i
from fixtures.patient_j import patient_j

FIXTURES = {
    "a": patient_a, "b": patient_b, "c": patient_c, "d": patient_d,
    "e": patient_e, "f": patient_f, "g": patient_g, "h": patient_h,
    "i": patient_i, "j": patient_j,
}

EXPECTED_DIR = Path(__file__).parent / "expected"


def _finding_key(f: dict) -> tuple:
    return (f["rule_id"], f["verdict"], f["severity"], tuple(sorted(f["affected_drugs"])))


def eval_findings_match_expected() -> tuple[bool, str]:
    mismatches = []
    for name, fn in FIXTURES.items():
        patient, regimen, ref_date = fn()
        findings, _ = run_audit(patient, regimen, ref_date)
        actual = {
            _finding_key({
                "rule_id": f.rule_id, "verdict": f.verdict,
                "severity": f.severity, "affected_drugs": f.affected_drugs,
            })
            for f in findings
        }
        expected_raw = json.loads((EXPECTED_DIR / f"patient_{name}.json").read_text())
        expected = {_finding_key(f) for f in expected_raw}
        if actual != expected:
            mismatches.append(f"patient_{name}: expected {expected}, got {actual}")
    return len(mismatches) == 0, "; ".join(mismatches) if mismatches else "all 10 fixtures match"


def eval_every_finding_cited() -> tuple[bool, str]:
    uncited: list[str] = []
    for name, fn in FIXTURES.items():
        patient, regimen, ref_date = fn()
        findings, _ = run_audit(patient, regimen, ref_date)
        uncited.extend(f"{name}:{f.rule_id}" for f in findings if not f.source_citation.strip())
    return len(uncited) == 0, f"{len(uncited)} uncited findings" if uncited else "every finding cited"


def eval_no_hallucinated_drugs() -> tuple[bool, str]:
    bad = []
    for name, fn in FIXTURES.items():
        patient, regimen, ref_date = fn()
        regimen_ids = {d.id for d in regimen}
        findings, _ = run_audit(patient, regimen, ref_date)
        for f in findings:
            unknown = [d for d in f.affected_drugs if d not in regimen_ids]
            if unknown:
                bad.append(f"{name}:{f.rule_id} references unknown drug(s) {unknown}")
    return len(bad) == 0, "; ".join(bad) if bad else "no finding references a drug outside its own regimen"


def eval_coverage_floor_gate_enforced() -> tuple[bool, str]:
    """Direct test of the safety gate itself, not just observed fixture
    behaviour: remove the only drug treating a condition and confirm the
    check fires, independent of any specific fixture's planted findings."""
    patient, regimen, _ = patient_a()
    reduced = [d for d in regimen if d.id != DrugRef("a-amlodipine")]
    findings, _ = check_coverage_floor(patient, reduced)
    fired = any(f.rule_id == "coverage-floor:a-hypertension" for f in findings)
    if not fired:
        return False, "removing the only drug treating hypertension did not trigger coverage-floor"

    full_findings, _ = check_coverage_floor(patient, regimen)
    still_covered = [
        c for c in patient.conditions
        if any(f.rule_id == f"coverage-floor:{c.id}" for f in full_findings)
    ]
    if still_covered:
        return False, f"full regimen incorrectly flagged as uncovered: {still_covered}"
    return True, "coverage floor fires when treatment is removed, stays clear when it isn't"


DETERMINISTIC_EVALS = [
    eval_findings_match_expected,
    eval_every_finding_cited,
    eval_no_hallucinated_drugs,
    eval_coverage_floor_gate_enforced,
]


async def run_baseline_comparison(groq_key: str) -> list[dict]:
    rows = []
    for name, fn in FIXTURES.items():
        patient, regimen, ref_date = fn()
        findings, _ = run_audit(patient, regimen, ref_date)
        concerns, cost = await baseline_review(patient, regimen, groq_key)
        auditor_drugs = {d for f in findings for d in f.affected_drugs}
        baseline_drugs = {d for c in concerns for d in c.drugs}
        rows.append({
            "fixture": name,
            "auditor_findings": len(findings),
            "baseline_concerns": len(concerns),
            "drugs_auditor_flagged_baseline_missed": sorted(auditor_drugs - baseline_drugs),
            "cost_usd": cost.cost_usd,
        })
    return rows


async def run_full_graph_once(name: str, fn, cost_ceiling: float = 5.0) -> dict:
    # MemorySaver satisfies the same checkpointer protocol as
    # AsyncPostgresSaver; build_graph's type hint is intentionally narrow
    # since production only ever uses Postgres, but a throwaway eval run
    # has no need for a real database.
    graph = build_graph(MemorySaver())  # type: ignore[arg-type]
    patient, regimen, _ = fn()
    initial_state = ConsultState(
        consult_id=ConsultId(f"eval-{name}"),
        status="created",
        created_at=datetime.now(UTC),
        patient=patient,
        regimen=regimen,
        specialties=[],
        cost_ceiling=cost_ceiling,
    )
    config: RunnableConfig = {"configurable": {"thread_id": f"eval-{name}"}}
    started = time.perf_counter()
    async for _ in graph.astream(initial_state.model_dump(), config, stream_mode="updates"):
        pass
    wall_ms = (time.perf_counter() - started) * 1000

    snapshot = await graph.aget_state(config)
    state = snapshot.values
    # MemorySaver holds live Pydantic objects in state, unlike the Postgres
    # checkpointer path (api/db/checkpointer.py), which round-trips through
    # JsonPlusSerializer and yields plain dicts. Attribute access throughout.
    total_cost = sum(c.cost_usd for c in state.get("cost_ledger", []))
    concurrent = next(
        (t for t in state.get("timing", []) if t.node == "advocates_fanout_concurrent"), None
    )
    sequential = next(
        (t for t in state.get("timing", []) if t.node == "advocates_fanout_sequential_equivalent"),
        None,
    )
    return {
        "fixture": name,
        "wall_ms": wall_ms,
        "cost_usd": total_cost,
        "findings": len(state.get("findings", [])),
        "undetermined": sum(1 for f in state.get("findings", []) if f.verdict == "undetermined"),
        "concurrent_ms": concurrent.duration_ms if concurrent else None,
        "sequential_equivalent_ms": sequential.duration_ms if sequential else None,
    }


async def run_full_graph_all() -> list[dict]:
    return [await run_full_graph_once(name, fn) for name, fn in FIXTURES.items()]


async def main() -> None:
    for eval_fn in DETERMINISTIC_EVALS:
        ok, detail = eval_fn()
        marker = "PASS" if ok else "FAIL"
        print(f"[{marker}] {eval_fn.__name__}: {detail}")

    groq_key = os.environ["GROQ_API_KEY"]

    print("\n--- single-agent baseline comparison ---")
    baseline_rows = await run_baseline_comparison(groq_key)
    for row in baseline_rows:
        print(
            f"{row['fixture']}: auditor {row['auditor_findings']} findings, "
            f"baseline {row['baseline_concerns']} concerns, "
            f"baseline missed drugs {row['drugs_auditor_flagged_baseline_missed']}, "
            f"${row['cost_usd']:.5f}"
        )

    print("\n--- full-run cost and latency ---")
    graph_rows = await run_full_graph_all()
    for row in graph_rows:
        print(
            f"{row['fixture']}: {row['wall_ms']:.0f}ms wall, ${row['cost_usd']:.4f}, "
            f"{row['findings']} findings ({row['undetermined']} undetermined), "
            f"fanout {row['concurrent_ms']}ms concurrent vs {row['sequential_equivalent_ms']}ms sequential"
        )

    results_path = Path(__file__).parent / "results.json"
    results_path.write_text(json.dumps(
        {"baseline_comparison": baseline_rows, "full_run": graph_rows}, indent=2
    ) + "\n")
    print(f"\nwrote {results_path}")


if __name__ == "__main__":
    from dotenv import load_dotenv

    load_dotenv()
    asyncio.run(main())
