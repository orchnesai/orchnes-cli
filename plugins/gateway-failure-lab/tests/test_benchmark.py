import importlib.util
from pathlib import Path
import unittest

SCRIPT = Path(__file__).resolve().parents[1] / "skills/gateway-failure-lab/scripts/gateway_lab.py"
spec = importlib.util.spec_from_file_location("gateway_lab_bench", SCRIPT)
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)


class BenchmarkTests(unittest.TestCase):
    def test_success_receipt_checks_model_tokens_and_fixture_price(self):
        receipt, errors = lab.completion_receipt(
            "success", "model=primary tier=T2 tokens in=3 out=2 $0.000014", [1, 0]
        )
        self.assertEqual(errors, [])
        self.assertEqual(receipt["model"], "primary")
        self.assertEqual(receipt["fixture_input_tokens"], 3)
        self.assertEqual(receipt["fixture_output_tokens"], 2)
        self.assertEqual(receipt["estimated_success_cost_usd"], "0.000014")
        self.assertIsNone(receipt["actual_provider_cost_usd"])

    def test_fallback_receipt_uses_observed_successful_endpoint_price(self):
        receipt, errors = lab.completion_receipt(
            "fallback-control", "model=backup tier=T1 tokens in=3 out=2 $0.000009", [1, 1]
        )
        self.assertEqual(errors, [])
        self.assertEqual(receipt["estimated_success_cost_usd"], "0.000009")
        self.assertIsNone(receipt["actual_provider_cost_usd"])

    def test_wrong_cost_or_endpoint_is_rejected(self):
        _, errors = lab.completion_receipt(
            "fallback-control", "model=primary tier=T2 tokens in=3 out=2 $0.000014", [1, 1]
        )
        self.assertTrue(errors)
        _, errors = lab.completion_receipt(
            "success", "model=primary tier=T2 tokens in=3 out=2 $0.000099", [1, 0]
        )
        self.assertTrue(errors)
        _, errors = lab.completion_receipt(
            "success", "model=primary tier=T2 tokens in=0 out=2 $0.000014", [1, 0]
        )
        self.assertTrue(errors)

    def test_missing_price_and_usage_are_not_zero_cost(self):
        receipt, errors = lab.completion_receipt(
            "unpriced", "model=primary tier=T2 tokens in=3 out=2 cost n/a", [1, 0]
        )
        self.assertEqual(errors, [])
        self.assertEqual(receipt["fixture_input_tokens"], 3)
        self.assertIsNone(receipt["estimated_success_cost_usd"])
        receipt, errors = lab.completion_receipt(
            "missing-usage", "model=primary tier=T2 tokens in=0 out=0 cost n/a", [1, 0]
        )
        self.assertEqual(errors, [])
        self.assertIsNone(receipt["fixture_input_tokens"])
        self.assertIsNone(receipt["fixture_output_tokens"])
        self.assertIsNone(receipt["estimated_success_cost_usd"])

    def test_partial_usage_preserves_known_counter_without_estimate(self):
        receipt, errors = lab.completion_receipt(
            "partial-usage", "model=primary tier=T2 tokens in=3 out=0 cost n/a", [1, 0]
        )
        self.assertEqual(errors, [])
        self.assertEqual(receipt["fixture_input_tokens"], 3)
        self.assertIsNone(receipt["fixture_output_tokens"])
        self.assertIsNone(receipt["estimated_success_cost_usd"])
        _, errors = lab.completion_receipt(
            "partial-usage", "model=primary tier=T2 tokens in=99 out=0 cost n/a", [1, 0]
        )
        self.assertTrue(errors)

    def test_output_requires_one_complete_metric_line(self):
        good = "model=primary tier=T2 tokens in=3 out=2 $0.000014"
        for bad in ("", good + "\n" + good):
            _, errors = lab.completion_receipt("success", bad, [1, 0])
            self.assertTrue(errors)

    def test_ambiguous_failure_does_not_claim_zero_billing(self):
        receipt, errors = lab.completion_receipt("disconnect", "uncertain outcome", [1, 0])
        self.assertEqual(errors, [])
        self.assertIsNone(receipt["estimated_success_cost_usd"])
        self.assertIsNone(receipt["actual_provider_cost_usd"])

    def test_summary_includes_failed_samples_and_marks_unmeasured(self):
        rows = [
            {"case": "success", "status": "pass", "elapsed_seconds": .01},
            {"case": "success", "status": "fail", "elapsed_seconds": .25},
            {"case": "success", "status": "not-verified", "failures": ["TimeoutExpired"]},
        ]
        self.assertEqual(lab.summarize(rows)["success"], {
            "samples": 3, "passed": 1, "failed": 1, "not_verified": 1,
            "timed_samples": 2, "p50_seconds": .01, "p95_seconds": .25,
            "max_seconds": .25
        })

    def test_summary_no_measurement_has_null_latency(self):
        entry = lab.summarize([{"case": "slow", "status": "not-verified"}])["slow"]
        self.assertEqual(entry["timed_samples"], 0)
        self.assertIsNone(entry["p95_seconds"])


if __name__ == "__main__":
    unittest.main()
