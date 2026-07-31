"""Six-Agent local reference workflow for SparseRec Infra.

The classes below mirror the role boundaries intended for AgentTeams. The
local runner is intentionally dependency-free so reviewers can reproduce the
governance logic without cloud credentials. It is not represented as an
installed or production-connected AgentTeams deployment.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .evidence import ExperimentStore, TraceRecorder, sha256_file, write_json
from .governance import (
    build_canary_and_rollback_plans,
    detect_negative_transfer,
    make_release_decision,
)
from .metrics import classification_report, segmented_ranking_report
from .synthetic import generate_synthetic_bundle


AGENT_IDENTITIES = [
    {
        "name": "FeedbackQualityAgent",
        "role": "稀疏反馈分析",
        "capability": "生成或校验反馈快照，标注模拟/真实边界；不执行模型发布",
    },
    {
        "name": "LifecycleClassificationAgent",
        "role": "生命周期分类评测",
        "capability": "计算分类指标与混淆矩阵；不据此单独批准整体上线",
    },
    {
        "name": "RecommendationAgent",
        "role": "商品推荐分群评测",
        "capability": "计算总体、新用户、长尾与复购指标；不修改生产流量",
    },
    {
        "name": "CrossTaskEvaluationAgent",
        "role": "跨任务负迁移筛查",
        "capability": "比较同一数据切分上的任务变化；只输出风险信号，不作因果断言",
    },
    {
        "name": "ReleaseGovernanceAgent",
        "role": "发布门禁与灰度规划",
        "capability": "生成阻断、5%灰度与回滚计划；真实执行必须人工审批",
    },
    {
        "name": "KnowledgeEvidenceAgent",
        "role": "实验知识与证据沉淀",
        "capability": "保存Trace、哈希、报告和实验记录；不保存未授权生产数据",
    },
]


@dataclass
class WorkflowContext:
    out_dir: Path
    trace: TraceRecorder
    policy: dict[str, Any]
    state: dict[str, Any]

    def artifact(self, name: str) -> Path:
        return self.out_dir / name

    def remember(self, key: str, value: Any) -> None:
        self.state[key] = value


class FeedbackQualityAgent:
    def run(self, context: WorkflowContext, *, seed: int, scenario: str) -> dict[str, Any]:
        bundle = generate_synthetic_bundle(seed=seed, scenario=scenario)
        path = context.artifact("synthetic_bundle.json")
        write_json(path, bundle)
        context.remember("input_bundle", path.name)
        context.trace.record(
            agent=self.__class__.__name__,
            skill="SparseFeedbackAuditSkill",
            status="OK",
            evidence=path.name,
            details={
                "data_mode": "synthetic",
                "positive_feedback_rate": bundle["manifest"]["positive_feedback_rate"],
            },
        )
        return bundle


class LifecycleClassificationAgent:
    def run(self, context: WorkflowContext, bundle: dict[str, Any]) -> dict[str, Any]:
        data = bundle["classification"]
        baseline = classification_report(data["labels"], data["baseline_predictions"])
        candidate = classification_report(data["labels"], data["candidate_predictions"])
        result = {
            "baseline": baseline,
            "candidate": candidate,
            "delta_macro_f1": round(candidate["macro_f1"] - baseline["macro_f1"], 6),
        }
        context.trace.record(
            agent=self.__class__.__name__,
            skill="LifecycleClassificationEvaluationSkill",
            status="OK",
            evidence="evaluation.json#classification",
            details={"delta_macro_f1": result["delta_macro_f1"]},
        )
        return result


class RecommendationAgent:
    def run(self, context: WorkflowContext, bundle: dict[str, Any]) -> dict[str, Any]:
        policy = context.policy
        common = {
            "k": int(policy["ranking_k"]),
            "catalog_size": int(bundle["manifest"]["item_count"]),
            "min_samples": int(policy["min_segment_samples"]),
        }
        result = {
            "baseline": segmented_ranking_report(
                bundle["recommendation_cases"], "baseline_ranking", **common
            ),
            "candidate": segmented_ranking_report(
                bundle["recommendation_cases"], "candidate_ranking", **common
            ),
        }
        context.trace.record(
            agent=self.__class__.__name__,
            skill="SegmentedRecommendationEvaluationSkill",
            status="OK",
            evidence="evaluation.json#recommendation",
            details={
                "protected_segments": policy["protected_segments"],
                "ranking_k": policy["ranking_k"],
            },
        )
        return result


class CrossTaskEvaluationAgent:
    def run(
        self,
        context: WorkflowContext,
        *,
        bundle: dict[str, Any],
        classification: dict[str, Any],
        recommendation: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any]]:
        evaluation = {
            "data_mode": "synthetic",
            "production_claim": False,
            "scenario": bundle["scenario"],
            "seed": bundle["seed"],
            "classification": classification,
            "recommendation": recommendation,
            "metric_boundary": (
                "All values are calculated from generated demo data and are not "
                "production performance claims."
            ),
        }
        risk = detect_negative_transfer(evaluation, context.policy)
        write_json(context.artifact("evaluation.json"), evaluation)
        write_json(context.artifact("negative_transfer_risk.json"), risk)
        context.remember("evaluation", "evaluation.json")
        context.remember("risk_signal", risk["signal"])
        context.trace.record(
            agent=self.__class__.__name__,
            skill="NegativeTransferScreeningSkill",
            status="RISK_SIGNAL" if risk["signal"] else "NO_SIGNAL",
            evidence="negative_transfer_risk.json",
            details={
                "causal_claim": False,
                "failed_segments": risk["failed_segments"],
            },
        )
        return evaluation, risk


class ReleaseGovernanceAgent:
    def run(
        self,
        context: WorkflowContext,
        *,
        bundle: dict[str, Any],
        evaluation: dict[str, Any],
        risk: dict[str, Any],
    ) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any]]:
        decision = make_release_decision(evaluation, risk, context.policy)
        canary, rollback = build_canary_and_rollback_plans(
            decision,
            [row["user_id"] for row in bundle["users"]],
            context.policy,
            salt=f"sparserec:{bundle['scenario']}:{bundle['seed']}",
        )
        write_json(context.artifact("gate_decision.json"), decision)
        write_json(context.artifact("canary_plan.json"), canary)
        write_json(context.artifact("rollback_plan.json"), rollback)
        context.remember("gate_decision", decision["joint_release"])
        context.remember("next_action", decision["next_action"])
        context.trace.record(
            agent=self.__class__.__name__,
            skill="ReleaseGateAndRollbackSkill",
            status=decision["joint_release"],
            evidence="gate_decision.json",
            details={
                "next_action": decision["next_action"],
                "human_approval_required": True,
            },
        )
        return decision, canary, rollback


class KnowledgeEvidenceAgent:
    def run(
        self,
        context: WorkflowContext,
        *,
        bundle: dict[str, Any],
        evaluation: dict[str, Any],
        risk: dict[str, Any],
        decision: dict[str, Any],
        canary: dict[str, Any],
    ) -> dict[str, Any]:
        bundle_hash = sha256_file(context.artifact("synthetic_bundle.json"))
        experiment_id = f"demo-{bundle['scenario']}-{bundle['seed']}"
        database = context.artifact("experiments.db")
        with ExperimentStore(database) as store:
            store.record(
                experiment_id=experiment_id,
                scenario=bundle["scenario"],
                input_sha256=bundle_hash,
                evaluation=evaluation,
                decision=decision,
                trace_path="trace.ndjson",
            )
            idempotent_count = store.count(experiment_id)

        report = _build_markdown_report(
            experiment_id=experiment_id,
            bundle=bundle,
            evaluation=evaluation,
            risk=risk,
            decision=decision,
            canary=canary,
            bundle_hash=bundle_hash,
        )
        context.artifact("demo_report.md").write_text(report, encoding="utf-8")
        context.remember("experiment_id", experiment_id)
        context.remember("experiment_record_count", idempotent_count)
        write_json(
            context.artifact("shared_state.json"),
            {
                "data_mode": "synthetic",
                "production_claim": False,
                "agentteams_mapping": "local reference workflow; see docs/05_AgentTeams映射.md",
                "state": context.state,
            },
        )
        context.trace.record(
            agent=self.__class__.__name__,
            skill="ExperimentEvidenceMemorySkill",
            status="OK",
            evidence="experiments.db + demo_report.md + shared_state.json",
            details={
                "experiment_id": experiment_id,
                "idempotent_record_count": idempotent_count,
            },
        )
        return {
            "experiment_id": experiment_id,
            "input_sha256": bundle_hash,
            "experiment_record_count": idempotent_count,
        }


def _build_markdown_report(
    *,
    experiment_id: str,
    bundle: dict[str, Any],
    evaluation: dict[str, Any],
    risk: dict[str, Any],
    decision: dict[str, Any],
    canary: dict[str, Any],
    bundle_hash: str,
) -> str:
    baseline_class = evaluation["classification"]["baseline"]["macro_f1"]
    candidate_class = evaluation["classification"]["candidate"]["macro_f1"]
    rows = []
    for segment in ("overall", "new_user", "long_tail", "repurchase"):
        baseline = evaluation["recommendation"]["baseline"][segment]
        candidate = evaluation["recommendation"]["candidate"][segment]
        rows.append(
            f"| {segment} | {baseline.get('sample_count', 0)} | "
            f"{baseline.get('recall_at_k', 'N/A')} | "
            f"{candidate.get('recall_at_k', 'N/A')} |"
        )
    return f"""# SparseRec Infra 本地演示报告

> **模拟演示 - 不是生产结果。** 本报告中的用户、商品、反馈、预测、排序、指标和 5% 流量分配均由本地代码生成。

## 运行身份

- 实验编号：`{experiment_id}`
- 数据模式：`synthetic`
- 场景：`{bundle['scenario']}`
- 随机种子：`{bundle['seed']}`
- 输入 SHA-256：`{bundle_hash}`

## 分类任务

- 稳定基线 Macro-F1：`{baseline_class}`
- 候选版本 Macro-F1：`{candidate_class}`
- 变化：`{evaluation['classification']['delta_macro_f1']}`

## 推荐任务（Recall@K）

| 分群 | 样本数 | 稳定基线 | 候选版本 |
|---|---:|---:|---:|
{chr(10).join(rows)}

## 治理结论

- 负迁移风险信号：`{risk['signal']}`；证据等级：`{risk['evidence_level']}`。
- 因果结论：`False`。当前结果只支持筛查信号，需要任务级消融实验进一步验证。
- 整体发布：`{decision['joint_release']}`。
- 分类模块：`{decision['classifier_release']}`。
- 推荐模块：`{decision['recommender_release']}`。
- 下一步：`{decision['next_action']}`。
- 模拟灰度分配：{canary['assigned_user_count']} / {canary['eligible_user_count']} 个演示用户。

真实生产执行仍需完成数据授权、框架接入、模型验证、安全评审、人工审批和在线监控；本原型不会连接或修改真实流量。
"""


def _load_policy(policy_path: Path | None) -> dict[str, Any]:
    if policy_path is None:
        policy_path = (
            Path(__file__).resolve().parents[1]
            / "configs"
            / "release_policy.example.json"
        )
    return json.loads(policy_path.read_text(encoding="utf-8"))


def _write_artifact_manifest(out_dir: Path) -> dict[str, Any]:
    candidates = sorted(
        path
        for path in out_dir.iterdir()
        if path.is_file() and path.name != "artifact_manifest.json"
    )
    manifest = {
        "data_mode": "synthetic",
        "production_claim": False,
        "hash_algorithm": "sha256",
        "artifacts": {
            path.name: {"sha256": sha256_file(path), "size_bytes": path.stat().st_size}
            for path in candidates
        },
    }
    write_json(out_dir / "artifact_manifest.json", manifest)
    return manifest


def verify_artifact_manifest(out_dir: Path) -> dict[str, Any]:
    manifest_path = out_dir / "artifact_manifest.json"
    if not manifest_path.exists():
        return {"ok": False, "errors": ["artifact_manifest.json not found"]}
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    errors: list[str] = []
    for name, expected in manifest["artifacts"].items():
        path = out_dir / name
        if not path.exists():
            errors.append(f"missing: {name}")
        elif sha256_file(path) != expected["sha256"]:
            errors.append(f"hash mismatch: {name}")
    return {"ok": not errors, "errors": errors, "checked": len(manifest["artifacts"])}


def run_demo(
    *,
    out_dir: Path,
    seed: int = 20260730,
    scenario: str = "negative-transfer",
    policy_path: Path | None = None,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    policy = _load_policy(policy_path)
    trace_id = f"trace-{scenario}-{seed}"
    context = WorkflowContext(
        out_dir=out_dir,
        trace=TraceRecorder(out_dir / "trace.ndjson", trace_id),
        policy=policy,
        state={
            "pipeline": "SparseRec Infra local reference",
            "agent_count": len(AGENT_IDENTITIES),
            "agents": [row["name"] for row in AGENT_IDENTITIES],
            "data_mode": "synthetic",
        },
    )

    bundle = FeedbackQualityAgent().run(context, seed=seed, scenario=scenario)
    classification = LifecycleClassificationAgent().run(context, bundle)
    recommendation = RecommendationAgent().run(context, bundle)
    evaluation, risk = CrossTaskEvaluationAgent().run(
        context,
        bundle=bundle,
        classification=classification,
        recommendation=recommendation,
    )
    decision, canary, _rollback = ReleaseGovernanceAgent().run(
        context,
        bundle=bundle,
        evaluation=evaluation,
        risk=risk,
    )
    knowledge = KnowledgeEvidenceAgent().run(
        context,
        bundle=bundle,
        evaluation=evaluation,
        risk=risk,
        decision=decision,
        canary=canary,
    )
    manifest = _write_artifact_manifest(out_dir)
    verification = verify_artifact_manifest(out_dir)
    return {
        "data_mode": "synthetic",
        "production_claim": False,
        "experiment_id": knowledge["experiment_id"],
        "joint_release": decision["joint_release"],
        "classifier_release": decision["classifier_release"],
        "recommender_release": decision["recommender_release"],
        "next_action": decision["next_action"],
        "artifact_count": len(manifest["artifacts"]),
        "artifact_verification": verification,
    }
