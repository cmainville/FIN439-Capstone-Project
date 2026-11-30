"""One shared Phase 02 AI interface; contains no network call or generated output."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AIRequest:
    role: str  # strategist / equity_research / synthesis
    question: str
    evidence_ids: tuple[str, ...]
    deterministic_result_id: str

    def __post_init__(self) -> None:
        if self.role not in {"strategist", "equity_research", "synthesis"}:
            raise ValueError("Unknown AI role.")
        if not self.question.strip() or not self.deterministic_result_id.strip() or not self.evidence_ids:
            raise ValueError("AI request needs a question, evidence IDs, and calculated-result ID.")


@dataclass(frozen=True)
class AIFinding:
    claim: str
    evidence_ids: tuple[str, ...]
    status: str = "pending"  # pending / accepted / unsupported after human review

    def __post_init__(self) -> None:
        if not self.claim.strip() or self.status not in {"pending", "accepted", "unsupported"}:
            raise ValueError("AI finding needs a claim and valid review status.")
