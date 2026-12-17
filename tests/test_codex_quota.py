import json
import unittest
from unittest.mock import patch

from ahdh.codex_planner import PlannerUnavailable, included_usage, run_structured
from ahdh.core import propose_with_codex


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

    def test_distinguishes_exhausted_allowance_from_unknown_allowance(self):
        for value, expected in ((100, "está agotado"), (None, "No se pudo comprobar"),
                                (101, "No se pudo comprobar")):
            with self.subTest(value=value), self.assertRaisesRegex(PlannerUnavailable, expected):
                included_usage({"rateLimits": {**self.bucket, "primary": {"usedPercent": value}}})
        with self.assertRaisesRegex(PlannerUnavailable, "límite de uso activo"):
            included_usage({"rateLimits": {**self.bucket, "rateLimitReachedType": "limit"}})

    def test_quota_block_prevents_inference_subprocess(self):
        with (patch("ahdh.codex_planner.executable", return_value="codex.exe"),
              patch("ahdh.codex_planner.account_status", side_effect=PlannerUnavailable("Unavailable")),
              patch("ahdh.codex_planner.subprocess.run") as launch):
            with self.assertRaises(PlannerUnavailable):
                run_structured("Synthetic task", {})
        launch.assert_not_called()

    def test_cloud_editor_does_not_send_raw_verification_output(self):
        files = {"price.py": "PRICE = 1\n"}
        diagnostic = {"exit_code": 1, "output": r"Failure at C:\private\path with a synthetic secret"}
        with patch("ahdh.core.run_structured", return_value=({"edits": []}, {})) as send:
            propose_with_codex("Update price", files, files, diagnostic)
        prompt = send.call_args.args[0]
        self.assertNotIn(diagnostic["output"], prompt)
        request = json.loads(prompt.split("\n", 1)[1])
        self.assertEqual(request["verification_failure"], {"exit_code": 1})
        self.assertEqual(request["files"], files)
