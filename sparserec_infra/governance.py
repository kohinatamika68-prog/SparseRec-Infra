"""Negative-transfer screening, release gates and simulated canary planning."""

from __future__ import annotations

import hashlib
from typing import Any, Iterable


def detect_negative_transfer(
    evaluation: dict[str, Any], policy: dict[str, Any]
) -> dict[str, Any]:
    class_delta = evaluation["classification"]["delta_macro_f1"]
    protected = policy["protected_segments"]
    max_regression = float(policy["max_recall_at_k_regression"])
    failed_segments: list[str] = []
    unverifiable_segments: list[str] = []
    segment_deltas: dict[str, float | None] = {}

    for name in protected:
        baseline = evaluation["recommendation"]["baseline"][name]
        candidate = evaluation["recommendation"]["candidate"][name]
        if baseline["status"] == "UNVERIFIABLE" or candidate["status"] == "UNVERIFIABLE":
            unverifiable_segments.append(name)
            segment_deltas[name] = None
            continue
        delta = round(candidate["recall_at_k"] - baseline["recall_at_k"], 6)
        segment_deltas[name] = delta
        if delta < -max_regression:
            failed_segments.append(name)

    screening_signal = (
        class_delta >= float(policy["classification_min_macro_f1_delta"])
        and bool(failed_segments)
    )
    return {
        "data_mode": evaluation["data_mode"],
        "production_claim": False,
        "signal": screening_signal,
        "evidence_level": "screening",
        "causal_claim": False,
        "classification_delta_macro_f1": class_delta,
        "recommendation_recall_deltas": segment_deltas,
        "failed_segments": failed_segments,
        "unverifiable_segments": unverifiable_segments,
        "interpretation": (
            "This is a reproducible governance risk signal, not a causal proof "
            "of multi-task negative transfer."
        ),
        "recommended_action": (
            "run_task_specific_ablation"
            if screening_signal
            else "continue_standard_validation"
        ),
    }


def make_release_decision(
    evaluation: dict[str, Any],
    risk: dict[str, Any],
    policy: dict[str, Any],
) -> dict[str, Any]:
    class_delta = evaluation["classification"]["delta_macro_f1"]
    class_ready = class_delta >= float(policy["classification_min_macro_f1_delta"])
    reasons: list[str] = []
    if risk["signal"]:
        reasons.append(
            "classification improved while protected recommendation segments regressed"
        )
    if risk["unverifiable_segments"]:
        reasons.append(
            "protected segments are unverifiable: "
            + ", ".join(risk["unverifiable_segments"])
        )

    blocked = bool(risk["signal"] or risk["unverifiable_segments"])
    if blocked and class_ready:
        classifier_release = "APPROVED_FOR_SIMULATED_5_PERCENT_CANARY"
        next_action = "CLASSIFIER_ONLY_5_PERCENT_CANARY"
    elif blocked:
        classifier_release = "BLOCKED"
        next_action = "RETURN_TO_EXPERIMENT"
    else:
        classifier_release = "APPROVED_FOR_SIMULATED_5_PERCENT_CANARY"
        next_action = "JOINT_5_PERCENT_CANARY"

    return {
        "data_mode": evaluation["data_mode"],
        "production_claim": False,
        "policy_version": policy["policy_version"],
        "joint_release": "BLOCKED" if blocked else "APPROVED_FOR_CANARY",
        "classifier_release": classifier_release,
        "recommender_release": "FROZEN_BASELINE" if blocked else "APPROVED_FOR_CANARY",
        "approved_components": ["lifecycle_classifier"] if blocked and class_ready else [],
        "next_action": next_action,
        "human_approval_required": True,
        "reasons": reasons,
        "safety_note": (
            "The prototype generates a plan only; it does not change real traffic."
        ),
    }


def stable_canary_bucket(user_id: str, *, salt: str, basis_points: int) -> bool:
    if not 0 <= basis_points <= 10_000:
        raise ValueError("basis_points must be between 0 and 10000")
    digest = hashlib.sha256(f"{salt}:{user_id}".encode("utf-8")).digest()
    bucket = int.from_bytes(digest[:8], "big") % 10_000
    return bucket < basis_points


def build_canary_and_rollback_plans(
    decision: dict[str, Any],
    user_ids: Iterable[str],
    policy: dict[str, Any],
    *,
    salt: str,
) -> tuple[dict[str, Any], dict[str, Any]]:
    percent = int(policy["canary_percent"])
    basis_points = percent * 100
    user_id_list = list(user_ids)
    assignments = [
        user_id
        for user_id in user_id_list
        if stable_canary_bucket(user_id, salt=salt, basis_points=basis_points)
    ]
    canary = {
        "data_mode": "synthetic",
        "production_claim": False,
        "status": "PLAN_ONLY",
        "component": (
            "lifecycle_classifier"
            if decision["next_action"] == "CLASSIFIER_ONLY_5_PERCENT_CANARY"
            else "joint_candidate"
        ),
        "recommender_version": "stable_baseline",
        "requested_percent": percent,
        "assignment_method": "sha256 stable hash bucket",
        "salt": salt,
        "eligible_user_count": len(user_id_list),
        "assigned_user_count": len(assignments),
        "assigned_user_ids": assignments,
        "human_approval_required": True,
        "note": "Synthetic assignment only; no production traffic is modified.",
    }
    rollback = {
        "data_mode": "synthetic",
        "production_claim": False,
        "status": "READY_PLAN_ONLY",
        "rollback_target": {
            "lifecycle_classifier": "stable_baseline",
            "recommender": "stable_baseline",
        },
        "triggers": policy["rollback_triggers"],
        "actions": [
            "stop canary expansion",
            "restore stable classifier routing",
            "keep recommender on stable baseline",
            "write trigger evidence and reviewer decision to the experiment store",
        ],
        "approval_boundary": (
            "Execution in a real environment requires an authenticated human approver."
        ),
    }
    return canary, rollback
