"""Deterministic synthetic evidence for the local demonstration.

This module does not train a production model. It creates a sparse user-item
graph and two reproducible candidate output sets so that the governance,
evaluation and release-control code can be exercised end to end.
"""

from __future__ import annotations

import hashlib
import random
from collections import Counter, defaultdict
from typing import Any


EVENT_WEIGHTS = {"exposure": 0.0, "click": 1.0, "cart": 2.0, "purchase": 3.0}
CLASSES = ("new", "active", "loyal")


def _score(key: str) -> float:
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") / float(2**64)


def _make_ranking(
    target: str,
    *,
    catalog_size: int,
    key: str,
    hit_rate: float,
    hit_rank: int,
    k: int = 10,
) -> list[str]:
    hit = _score(f"{key}:hit") < hit_rate
    start = int(_score(f"{key}:start") * catalog_size)
    step = 17
    ranking: list[str] = []
    cursor = start
    while len(ranking) < k:
        item = f"item-{cursor % catalog_size:03d}"
        cursor += step
        if item != target and item not in ranking:
            ranking.append(item)
    if hit:
        ranking.insert(min(hit_rank - 1, len(ranking)), target)
        ranking = ranking[:k]
    return ranking


def generate_synthetic_bundle(
    *, seed: int, scenario: str, user_count: int = 180, item_count: int = 90
) -> dict[str, Any]:
    if scenario not in {"negative-transfer", "safe"}:
        raise ValueError("scenario must be 'negative-transfer' or 'safe'")

    rng = random.Random(seed)
    items = [
        {"item_id": f"item-{idx:03d}", "category": f"cat-{idx % 9:02d}"}
        for idx in range(item_count)
    ]
    item_category = {row["item_id"]: row["category"] for row in items}
    users = [{"user_id": f"user-{idx:03d}"} for idx in range(user_count)]
    events: list[dict[str, str]] = []
    user_positive: Counter[str] = Counter()
    item_positive: Counter[str] = Counter()
    user_categories: dict[str, set[str]] = defaultdict(set)
    user_purchase_categories: dict[str, set[str]] = defaultdict(set)

    for user_idx, user in enumerate(users):
        user_id = user["user_id"]
        exposure_count = 3 + (user_idx % 5)
        for offset in range(exposure_count):
            item_idx = (user_idx * 13 + offset * 17 + rng.randrange(item_count)) % item_count
            item_id = f"item-{item_idx:03d}"
            events.append(
                {
                    "user_id": user_id,
                    "item_id": item_id,
                    "event_type": "exposure",
                    "split": "train",
                }
            )
            if _score(f"{seed}:{user_id}:{item_id}:click") < 0.19:
                events.append(
                    {
                        "user_id": user_id,
                        "item_id": item_id,
                        "event_type": "click",
                        "split": "train",
                    }
                )
                user_positive[user_id] += 1
                item_positive[item_id] += 1
                user_categories[user_id].add(item_category[item_id])
                if _score(f"{seed}:{user_id}:{item_id}:purchase") < 0.23:
                    events.append(
                        {
                            "user_id": user_id,
                            "item_id": item_id,
                            "event_type": "purchase",
                            "split": "train",
                        }
                    )
                    user_positive[user_id] += 1
                    item_positive[item_id] += 1
                    user_purchase_categories[user_id].add(item_category[item_id])

        # Give a deterministic subset a prior purchase in the future target
        # category so the repurchase cohort is large enough to evaluate.
        if user_idx % 5 == 0:
            target_idx = (user_idx * 29 + 7) % item_count
            history_item = f"item-{(target_idx + 9) % item_count:03d}"
            events.extend(
                [
                    {
                        "user_id": user_id,
                        "item_id": history_item,
                        "event_type": "exposure",
                        "split": "train",
                    },
                    {
                        "user_id": user_id,
                        "item_id": history_item,
                        "event_type": "purchase",
                        "split": "train",
                    },
                ]
            )
            user_positive[user_id] += 1
            item_positive[history_item] += 1
            user_categories[user_id].add(item_category[history_item])
            user_purchase_categories[user_id].add(item_category[history_item])

    popularity_values = sorted(item_positive.get(row["item_id"], 0) for row in items)
    long_tail_threshold = popularity_values[len(popularity_values) // 2]
    positive_edges = {
        (row["user_id"], row["item_id"])
        for row in events
        if EVENT_WEIGHTS[row["event_type"]] > 0
    }

    labels: list[str] = []
    baseline_predictions: list[str] = []
    candidate_predictions: list[str] = []
    recommendation_cases: list[dict[str, Any]] = []

    for idx, user in enumerate(users):
        user_id = user["user_id"]
        positives = user_positive[user_id]
        purchases = len(user_purchase_categories[user_id])
        label = "new" if positives <= 1 else ("loyal" if purchases >= 2 else "active")
        labels.append(label)
        class_index = CLASSES.index(label)
        baseline_error_rate = 0.30 if positives <= 1 else 0.21
        baseline_error = (
            _score(f"{seed}:{user_id}:class:baseline") < baseline_error_rate
        )
        candidate_error_rate = (
            0.13 if positives <= 1 else (0.08 if scenario == "negative-transfer" else 0.06)
        )
        candidate_error = _score(f"{seed}:{user_id}:class:candidate") < candidate_error_rate
        baseline_predictions.append(
            CLASSES[(class_index + 1) % len(CLASSES)] if baseline_error else label
        )
        candidate_predictions.append(
            CLASSES[(class_index + 1) % len(CLASSES)] if candidate_error else label
        )

        target_idx = (idx * 29 + 7) % item_count
        relevant_item = f"item-{target_idx:03d}"
        relevant_category = item_category[relevant_item]
        is_new_user = positives <= 1
        is_long_tail = item_positive.get(relevant_item, 0) <= long_tail_threshold
        is_repurchase = relevant_category in user_purchase_categories[user_id]
        protected = is_new_user or is_long_tail or is_repurchase

        baseline_hit_rate = 0.80 if protected else 0.72
        if scenario == "negative-transfer":
            candidate_hit_rate = 0.49 if protected else 0.93
            candidate_hit_rank = 4 if protected else 1
        else:
            candidate_hit_rate = 0.86 if protected else 0.94
            candidate_hit_rank = 2 if protected else 1

        recommendation_cases.append(
            {
                "case_id": f"case-{idx:03d}",
                "user_id": user_id,
                "relevant_item": relevant_item,
                "train_positive_feedback_count": positives,
                "graph_features": {
                    "positive_degree": positives,
                    "category_degree": len(user_categories[user_id]),
                    "purchase_category_degree": len(user_purchase_categories[user_id]),
                    "target_item_positive_degree": item_positive.get(relevant_item, 0),
                },
                "segments": {
                    "new_user": is_new_user,
                    "long_tail": is_long_tail,
                    "repurchase": is_repurchase,
                },
                "baseline_ranking": _make_ranking(
                    relevant_item,
                    catalog_size=item_count,
                    key=f"{seed}:{user_id}:rec:baseline",
                    hit_rate=baseline_hit_rate,
                    hit_rank=2,
                ),
                "candidate_ranking": _make_ranking(
                    relevant_item,
                    catalog_size=item_count,
                    key=f"{seed}:{user_id}:rec:candidate:{scenario}",
                    hit_rate=candidate_hit_rate,
                    hit_rank=candidate_hit_rank,
                ),
            }
        )

    positive_events = sum(1 for row in events if EVENT_WEIGHTS[row["event_type"]] > 0)
    return {
        "data_mode": "synthetic",
        "production_claim": False,
        "scenario": scenario,
        "seed": seed,
        "manifest": {
            "project": "SparseRec Infra",
            "purpose": "local governance demonstration only",
            "user_count": user_count,
            "item_count": item_count,
            "event_count": len(events),
            "positive_event_count": positive_events,
            "positive_feedback_rate": round(positive_events / max(len(events), 1), 6),
            "long_tail_popularity_threshold": long_tail_threshold,
            "graph_summary": {
                "user_nodes": user_count,
                "item_nodes": item_count,
                "positive_edges": len(positive_edges),
                "positive_edge_density": round(
                    len(positive_edges) / max(user_count * item_count, 1), 8
                ),
            },
            "reference_model_boundary": (
                "Predictions and rankings are deterministic synthetic outputs; "
                "they are not a trained GNN or production recommendation model."
            ),
        },
        "users": users,
        "items": items,
        "events": events,
        "classification": {
            "labels": labels,
            "baseline_predictions": baseline_predictions,
            "candidate_predictions": candidate_predictions,
        },
        "recommendation_cases": recommendation_cases,
    }
