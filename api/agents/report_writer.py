"""Produces the clinician-facing report after sign-off. Summarises the
approved proposal and its rationale; never a recommendation, a review
shortlist restated in prose. Copy rules from DESIGN.md apply: states the
criterion and what it means, never a second-person instruction.
"""

from api.agents.groq import STRONG_MODEL, complete_json
from api.graph.state import CostEntry, Finding, Proposal, TradeOff

SCHEMA = {
    "type": "object",
    "properties": {"report": {"type": "string"}},
    "required": ["report"],
    "additionalProperties": False,
}

SYSTEM = (
    "You write the closing summary of a medication review for a clinician. "
    "State what was found, what changed and why, and which specialty "
    "positions were overridden. Sentence case, no exclamation marks, no "
    "second person, never a recommendation, findings state the criterion "
    "and what it means. Plain factual prose, three to five short paragraphs."
)


def _build_prompt(findings: list[Finding], proposal: Proposal, ledger: list[TradeOff]) -> str:
    finding_lines = "\n".join(
        f"- [{f.verdict}/{f.severity}] {f.rule_id}: {f.human_message}" for f in findings
    ) or "none"
    change_lines = "\n".join(
        f"- {c.action} {c.drug_ref}: {c.reason}" for c in proposal.changes
    ) or "none"
    ledger_lines = "\n".join(
        f"- {t.change_ref} overrides {', '.join(t.overrides)}: {t.rationale}" for t in ledger
    ) or "none"
    return f"Findings:\n{finding_lines}\n\nApproved changes:\n{change_lines}\n\nLedger:\n{ledger_lines}"


async def write_report(
    findings: list[Finding], proposal: Proposal, ledger: list[TradeOff], api_key: str
) -> tuple[str, CostEntry]:
    result = await complete_json(
        system=SYSTEM,
        user=_build_prompt(findings, proposal, ledger),
        schema=SCHEMA,
        schema_name="report",
        api_key=api_key,
        model=STRONG_MODEL,
    )
    cost = CostEntry(
        node="report", prompt_tokens=result.prompt_tokens,
        completion_tokens=result.completion_tokens, cost_usd=result.cost_usd,
    )
    return result.content["report"], cost
