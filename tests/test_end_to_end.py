import json
import tempfile
import unittest
from pathlib import Path

from sparserec_infra.evidence import ExperimentStore
from sparserec_infra.synthetic import generate_synthetic_bundle
from sparserec_infra.workflow import run_demo, verify_artifact_manifest


class EndToEndTests(unittest.TestCase):
    def test_synthetic_generation_is_reproducible(self):
        first = generate_synthetic_bundle(seed=7, scenario="negative-transfer")
        second = generate_synthetic_bundle(seed=7, scenario="negative-transfer")
        self.assertEqual(first, second)
        self.assertEqual(first["data_mode"], "synthetic")
        self.assertFalse(first["production_claim"])

    def test_negative_transfer_demo_produces_expected_governance_relationship(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            result = run_demo(out_dir=out, seed=20260730, scenario="negative-transfer")
            self.assertEqual(result["joint_release"], "BLOCKED")
            self.assertEqual(result["recommender_release"], "FROZEN_BASELINE")
            self.assertTrue(result["artifact_verification"]["ok"])

            evaluation = json.loads((out / "evaluation.json").read_text(encoding="utf-8"))
            risk = json.loads(
                (out / "negative_transfer_risk.json").read_text(encoding="utf-8")
            )
            self.assertGreater(evaluation["classification"]["delta_macro_f1"], 0)
            self.assertTrue(risk["signal"])
            self.assertFalse(risk["causal_claim"])
            self.assertTrue(risk["failed_segments"])

    def test_safe_demo_does_not_false_positive(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            result = run_demo(out_dir=out, seed=20260730, scenario="safe")
            risk = json.loads(
                (out / "negative_transfer_risk.json").read_text(encoding="utf-8")
            )
            self.assertFalse(risk["signal"])
            self.assertEqual(result["joint_release"], "APPROVED_FOR_CANARY")
            self.assertEqual(result["next_action"], "JOINT_5_PERCENT_CANARY")
            self.assertTrue(result["artifact_verification"]["ok"])

    def test_artifact_tampering_is_detected(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            run_demo(out_dir=out, seed=9, scenario="negative-transfer")
            with (out / "gate_decision.json").open("a", encoding="utf-8") as stream:
                stream.write("\nmodified")
            result = verify_artifact_manifest(out)
            self.assertFalse(result["ok"])
            self.assertIn("hash mismatch: gate_decision.json", result["errors"])

    def test_experiment_store_is_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp:
            database = Path(tmp) / "experiments.db"
            with ExperimentStore(database) as store:
                values = {
                    "experiment_id": "exp-1",
                    "scenario": "negative-transfer",
                    "input_sha256": "abc",
                    "evaluation": {"data_mode": "synthetic"},
                    "decision": {"joint_release": "BLOCKED"},
                    "trace_path": "trace.ndjson",
                }
                store.record(**values)
                store.record(**values)
                self.assertEqual(store.count("exp-1"), 1)


if __name__ == "__main__":
    unittest.main()
