"""MeVILAS research prototype engine.

Medical Evidence, Vision and Intelligent Learning Assessment System.
Simulated research prototype only. Not for clinical diagnosis or treatment.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
import math
from typing import Any

DISCLAIMER = (
    "Research prototype with simulated logic only. Not a medical device, "
    "not for diagnosis or treatment. Doctor review is required."
)

CLUE_WEIGHTS = {
    "blood_biomarker_shift": 0.22,
    "imaging_abnormality": 0.24,
    "symptom_burden": 0.14,
    "family_history": 0.10,
    "age_risk": 0.08,
    "vital_instability": 0.12,
    "longitudinal_worsening": 0.10,
}

PROTECTIVE_WEIGHTS = {
    "protective_lifestyle": 0.06,
    "normal_repeat_test": 0.10,
}


def _clamp01(value: float) -> float:
    return max(0.0, min(1.0, float(value)))


def _sigmoid(x: float) -> float:
    return 1.0 / (1.0 + math.exp(-x))


@dataclass
class CandidateAction:
    name: str
    expected_reward: float
    risk: float
    uncertainty: float
    safety_veto: bool
    rationale: str


def assess_patient(payload: dict[str, Any]) -> dict[str, Any]:
    """Assess simulated weak clues and elect a safe next action.

    Input values are normalised 0..1 clue strengths. Missing clues are
    treated as unknown and increase uncertainty instead of being assumed
    normal.
    """
    clues = payload.get("clues", {}) or {}
    protective = payload.get("protective", {}) or {}

    evidence = []
    weighted_signal = 0.0
    known_weight = 0.0
    for clue, weight in CLUE_WEIGHTS.items():
        if clue in clues and clues[clue] is not None:
            strength = _clamp01(clues[clue])
            contribution = weight * strength
            weighted_signal += contribution
            known_weight += weight
            evidence.append({
                "clue": clue,
                "strength": round(strength, 3),
                "contribution": round(contribution, 4),
                "direction": "increases_risk",
            })

    protective_signal = 0.0
    for clue, weight in PROTECTIVE_WEIGHTS.items():
        if clue in protective and protective[clue] is not None:
            strength = _clamp01(protective[clue])
            contribution = weight * strength
            protective_signal += contribution
            evidence.append({
                "clue": clue,
                "strength": round(strength, 3),
                "contribution": round(-contribution, 4),
                "direction": "decreases_risk",
            })

    completeness = known_weight / sum(CLUE_WEIGHTS.values())
    uncertainty = round(_clamp01(1.0 - completeness * 0.85), 3)
    raw_score = weighted_signal - protective_signal
    risk_probability = round(_sigmoid((raw_score - 0.28) * 7.0), 3)

    if risk_probability >= 0.75:
        risk_band = "high"
    elif risk_probability >= 0.45:
        risk_band = "moderate"
    elif risk_probability >= 0.22:
        risk_band = "low_moderate"
    else:
        risk_band = "low"

    # Council votes: each mind scores urgency from its own evidence view.
    imaging = _clamp01(clues.get("imaging_abnormality", 0) or 0)
    biomarker = _clamp01(clues.get("blood_biomarker_shift", 0) or 0)
    vitals = _clamp01(clues.get("vital_instability", 0) or 0)
    council = [
        {"mind": "Biomarker Mind", "vote": "escalate" if biomarker >= 0.65 else "monitor", "confidence": round(0.55 + biomarker * 0.4, 3), "weight": 1.15},
        {"mind": "Vision Mind", "vote": "escalate" if imaging >= 0.65 else "monitor", "confidence": round(0.55 + imaging * 0.4, 3), "weight": 1.20},
        {"mind": "Memory/History Mind", "vote": "escalate" if risk_probability >= 0.55 else "monitor", "confidence": round(0.60 + completeness * 0.3, 3), "weight": 1.00},
        {"mind": "Safety Mind", "vote": "escalate" if vitals >= 0.75 or risk_probability >= 0.8 else "monitor", "confidence": 0.92, "weight": 1.50},
        {"mind": "Reasoning Mind", "vote": "escalate" if risk_probability >= 0.45 else "monitor", "confidence": round(0.58 + risk_probability * 0.35, 3), "weight": 1.10},
    ]
    escalate_score = sum(v["weight"] * v["confidence"] for v in council if v["vote"] == "escalate")
    monitor_score = sum(v["weight"] * v["confidence"] for v in council if v["vote"] == "monitor")

    # Multi-outcome RL candidate actions.
    candidates = [
        CandidateAction(
            name="urgent_specialist_escalation",
            expected_reward=round(0.95 * risk_probability + 0.35 * vitals - 0.18 * uncertainty, 3),
            risk=round(0.12 + 0.10 * uncertainty, 3),
            uncertainty=uncertainty,
            safety_veto=False,
            rationale="Highest benefit when risk or vital instability is high.",
        ),
        CandidateAction(
            name="confirmatory_test",
            expected_reward=round(0.72 * risk_probability + 0.42 * uncertainty + 0.18, 3),
            risk=round(0.06 + 0.05 * uncertainty, 3),
            uncertainty=uncertainty,
            safety_veto=False,
            rationale="Best information gain when weak clues need confirmation.",
        ),
        CandidateAction(
            name="repeat_test_and_monitor",
            expected_reward=round(0.55 * (1 - risk_probability) + 0.25 * uncertainty, 3),
            risk=round(0.10 + 0.35 * risk_probability, 3),
            uncertainty=uncertainty,
            safety_veto=risk_probability >= 0.75 or vitals >= 0.8,
            rationale="Reasonable only when risk is not high.",
        ),
        CandidateAction(
            name="watchful_waiting",
            expected_reward=round(0.45 * (1 - risk_probability) - 0.20 * uncertainty, 3),
            risk=round(0.16 + 0.55 * risk_probability, 3),
            uncertainty=uncertainty,
            safety_veto=risk_probability >= 0.45 or vitals >= 0.65,
            rationale="Unsafe when moderate/high risk clues are present.",
        ),
    ]

    eligible = [c for c in candidates if not c.safety_veto]
    elected = max(eligible, key=lambda c: c.expected_reward - 0.35 * c.risk)

    explanation = {
        "summary": (
            f"Risk band is {risk_band} with probability {risk_probability:.3f} "
            f"and uncertainty {uncertainty:.3f}. Elected action: {elected.name}."
        ),
        "why_this_action": elected.rationale,
        "rejected_actions": [
            {"name": c.name, "reason": "safety_veto" if c.safety_veto else "lower_reward"}
            for c in candidates if c.name != elected.name
        ],
        "what_would_change_decision": (
            "A normal confirmatory test would lower risk; worsening vitals, "
            "imaging abnormality or biomarker trend would escalate urgency."
        ),
    }

    return {
        "system": "MeVILAS",
        "expansion": "Medical Evidence, Vision and Intelligent Learning Assessment System",
        "disclaimer": DISCLAIMER,
        "risk_probability": risk_probability,
        "risk_band": risk_band,
        "uncertainty": uncertainty,
        "data_completeness": round(completeness, 3),
        "evidence_map": sorted(evidence, key=lambda e: abs(e["contribution"]), reverse=True),
        "council_votes": council,
        "vote_scores": {"escalate": round(escalate_score, 3), "monitor": round(monitor_score, 3)},
        "candidate_actions": [asdict(c) for c in candidates],
        "elected_action": asdict(elected),
        "explanation": explanation,
        "doctor_review_required": True,
    }
