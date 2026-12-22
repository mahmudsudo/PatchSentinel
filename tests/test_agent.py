import os
import unittest
from unittest.mock import patch

from patchsentinel.agent import analyze_with_agent, redact_secrets


class AgentSafetyTests(unittest.TestCase):
    def test_redacts_common_credentials(self):
        log = (
            "API_KEY=sk-abcdefghijklmnopqrstuvwxyz123456\n"
            "Authorization: Bearer abcdefghijklmnopqrstuvwxyz123456\n"
            "GITHUB_TOKEN=ghp_abcdefghijklmnopqrstuvwxyz123456\n"
            "AWS_ACCESS_KEY_ID=AKIA1234567890ABCDEF\n"
            "PRIVATE_KEY=0x" + "a" * 64 + "\n"
        )
        redacted = redact_secrets(log)
        for secret in (
            "sk-abcdefghijklmnopqrstuvwxyz123456",
            "abcdefghijklmnopqrstuvwxyz123456",
            "ghp_abcdefghijklmnopqrstuvwxyz123456",
            "AKIA1234567890ABCDEF",
            "0x" + "a" * 64,
        ):
            self.assertNotIn(secret, redacted)

    def test_ai_request_falls_back_without_api_key(self):
        with patch.dict(os.environ, {"OPENAI_API_KEY": ""}):
            report, mode = analyze_with_agent(
                "error[E0432]: unresolved import crate::store",
                use_ai=True,
            )
        self.assertEqual(report.category, "rust.compile")
        self.assertEqual(mode, "deterministic (AI key not configured)")


if __name__ == "__main__":
    unittest.main()
