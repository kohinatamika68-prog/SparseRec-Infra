"""Dependency-free classification and ranking metrics used by the demo."""

from __future__ import annotations

import math
from collections import Counter
from typing import Any, Iterable, Sequence


def classification_report(
    y_true: Sequence[str], y_pred: Sequence[str]
) -> dict[str, Any]:
    if len(y_true) != len(y_pred):
        raise ValueError("y_true and y_pred must have the same length")
    if not y_true:
        raise ValueError("classification input must not be empty")

    labels = sorted(set(y_true) | set(y_pred))
    per_class: dict[str, dict[str, float | int]] = {}
    confusion = {label: Counter() for label in labels}
    correct = 0

    for truth, predicted in zip(y_true, y_pred):
        confusion[truth][predicted] += 1
        correct += int(truth == predicted)

    for label in labels:
        tp = confusion[label][label]
        fp = sum(confusion[other][label] for other in labels if other != label)
        fn = sum(confusion[label][other] for other in labels if other != label)
        precision = tp / (tp + fp) if tp + fp else 0.0
        recall = tp / (tp + fn) if tp + fn else 0.0
        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall
            else 0.0
        )
        per_class[label] = {
            "precision": round(precision, 6),
            "recall": round(recall, 6),
            "f1": round(f1, 6),
            "support": sum(confusion[label].values()),
        }

    macro_f1 = sum(float(per_class[label]["f1"]) for label in labels) / len(labels)
    return {
        "sample_count": len(y_true),
        "accuracy": round(correct / len(y_true), 6),
        "macro_f1": round(macro_f1, 6),
        "per_class": per_class,
        "confusion_matrix": {
            truth: {pred: confusion[truth][pred] for pred in labels}
            for truth in labels
        },
    }


def _ranking_row(relevant_item: str, ranking: Sequence[str], k: int) -> tuple[float, float]:
    top_k = list(ranking[:k])
    if relevant_item not in top_k:
        return 0.0, 0.0
    rank = top_k.index(relevant_item) + 1
    return 1.0, 1.0 / math.log2(rank + 1)


def ranking_report(
    cases: Iterable[dict[str, Any]],
    ranking_field: str,
    *,
    k: int = 5,
    catalog_size: int,
    min_samples: int = 10,
) -> dict[str, Any]:
    rows = list(cases)
    if not rows:
        return {
            "sample_count": 0,
            "status": "UNVERIFIABLE",
            "reason": "no evaluation samples",
        }

    hits: list[float] = []
    ndcgs: list[float] = []
    recommended_items: set[str] = set()
    for row in rows:
        hit, ndcg = _ranking_row(row["relevant_item"], row[ranking_field], k)
        hits.append(hit)
        ndcgs.append(ndcg)
        recommended_items.update(row[ranking_field][:k])

    status = "PASS" if len(rows) >= min_samples else "UNVERIFIABLE"
    return {
        "sample_count": len(rows),
        "status": status,
        "recall_at_k": round(sum(hits) / len(hits), 6),
        "hit_rate_at_k": round(sum(hits) / len(hits), 6),
        "ndcg_at_k": round(sum(ndcgs) / len(ndcgs), 6),
        "coverage_at_k": round(len(recommended_items) / max(catalog_size, 1), 6),
        "k": k,
    }


def segmented_ranking_report(
    cases: Sequence[dict[str, Any]],
    ranking_field: str,
    *,
    k: int,
    catalog_size: int,
    min_samples: int,
) -> dict[str, Any]:
    selectors = {
        "overall": lambda row: True,
        "new_user": lambda row: bool(row["segments"]["new_user"]),
        "long_tail": lambda row: bool(row["segments"]["long_tail"]),
        "repurchase": lambda row: bool(row["segments"]["repurchase"]),
    }
    return {
        name: ranking_report(
            [row for row in cases if selector(row)],
            ranking_field,
            k=k,
            catalog_size=catalog_size,
            min_samples=min_samples,
        )
        for name, selector in selectors.items()
    }
