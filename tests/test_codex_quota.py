import unittest
from unittest.mock import patch

from ahdh.codex_planner import PlannerUnavailable, included_usage, run_structured


class CodexQuotaTests(unittest.TestCase):
    def setUp(self):
        self.bucket = {"credits": {"hasCredits": False}, "primary": {"usedPercent": 24}}

    def test_included_usage_without_paid_credits(self):
        flags = included_usage({"rateLimits": self.bucket, "rateLimitsByLimitId": {
            "additional": {"credits": None},
        }})
        self.assertFalse(flags["paid_credits"])
        self.assertEqual(flags["used_percent"], {"primary": 24})

    def test_refuses_unavailable_or_unconfirmed_allowance(self):
        for changes in ({"credits": {}}, {"credits": {"hasCredits": True}},
                        {"primary": {"usedPercent": 100}}, {"primary": {"usedPercent": False}},
                        {"primary": []}, {"rateLimitReachedType": "limit"}):
            with self.subTest(changes=changes), self.assertRaises(PlannerUnavailable):
                included_usage({"rateLimits": {**self.bucket, **changes}})

    def test_refuses_paid_or_unconfirmed_additional_credits(self):
        for credits in ({"hasCredits": True}, {}, []):
            with self.subTest(credits=credits), self.assertRaises(PlannerUnavailable):
                included_usage({"rateLimits": self.bucket, "rateLimitsByLimitId": {
                    "additional": {"credits": credits},
                }})

    def test_quota_block_prevents_inference_subprocess(self):
        with (patch("ahdh.codex_planner.executable", return_value="codex.exe"),
              patch("ahdh.codex_planner.account_status", side_effect=PlannerUnavailable("Unavailable")),
              patch("ahdh.codex_planner.subprocess.run") as launch):
            with self.assertRaises(PlannerUnavailable):
                run_structured("Synthetic task", {})
        launch.assert_not_called()
