import unittest

from sparserec_infra.governance import (
    build_canary_and_rollback_plans,
    detect_negative_transfer,
    make_release_decision,
    stable_canary_bucket,
)


def _segment(value):
    return {
        "sample_count": 30,
        "status": "PASS",
        "recall_at_k": value,
        "hit_rate_at_k": value,
        "ndcg_at_k": value,
        "coverage_at_k": value,
        "k": 5,
    }


class GovernanceTests(unittest.TestCase):
    def setUp(self):
        self.policy = {
            "policy_version": "test-v1",
            "classification_min_macro_f1_delta": 0.02,
            "protected_segments": ["new_user", "long_tail", "repurchase"],
            "max_recall_at_k_regression": 0.02,
            "min_segment_samples": 10,
            "canary_percent": 5,
            "rollback_triggers": {"missing_trace_or_human_approval": True},
        }
        self.evaluation = {
            "data_mode": "synthetic",
            "classification": {"delta_macro_f1": 0.08},
            "recommendation": {
                "baseline": {
                    "new_user": _segment(0.80),
                    "long_tail": _segment(0.75),
                    "repurchase": _segment(0.70),
                },
                "candidate": {
                    "new_user": _segment(0.60),
                    "long_tail": _segment(0.50),
                    "repurchase": _segment(0.40),
                },
            },
        }

    def test_negative_transfer_signal_blocks_joint_release(self):
        risk = detect_negative_transfer(self.evaluation, self.policy)
        decision = make_release_decision(self.evaluation, risk, self.policy)
        self.assertTrue(risk["signal"])
        self.assertFalse(risk["causal_claim"])
        self.assertEqual(decision["joint_release"], "BLOCKED")
        self.assertEqual(
            decision["classifier_release"],
            "APPROVED_FOR_SIMULATED_5_PERCENT_CANARY",
        )
        self.assertEqual(decision["recommender_release"], "FROZEN_BASELINE")

    def test_canary_bucket_is_stable(self):
        first = stable_canary_bucket("user-001", salt="demo", basis_points=500)
        second = stable_canary_bucket("user-001", salt="demo", basis_points=500)
        self.assertEqual(first, second)

    def test_canary_plan_never_claims_production_execution(self):
        risk = detect_negative_transfer(self.evaluation, self.policy)
        decision = make_release_decision(self.evaluation, risk, self.policy)
        canary, rollback = build_canary_and_rollback_plans(
            decision,
            [f"user-{idx:03d}" for idx in range(100)],
            self.policy,
            salt="demo",
        )
        self.assertEqual(canary["status"], "PLAN_ONLY")
        self.assertFalse(canary["production_claim"])
        self.assertTrue(canary["human_approval_required"])
        self.assertEqual(rollback["status"], "READY_PLAN_ONLY")


if __name__ == "__main__":
    unittest.main()
