import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import compare  # noqa: E402


def write(directory, name, data):
    (Path(directory) / f"{name}.json").write_text(json.dumps(data))


class CompareTest(unittest.TestCase):
    def setUp(self):
        self.src = tempfile.mkdtemp()
        self.tgt = tempfile.mkdtemp()

    def test_cloud_account_missing_in_target(self):
        write(self.src, "cloud-accounts", [
            {"type": "AwsCfg", "name": "a", "account": "111111111111", "enabled": True, "ok": True},
            {"type": "AwsCtSqs", "name": "b", "account": "111111111111", "enabled": True, "ok": True},
        ])
        write(self.tgt, "cloud-accounts", [
            {"type": "AwsCfg", "name": "other name", "account": "111111111111", "enabled": True, "ok": True},
        ])
        text, total = compare.build(self.src, self.tgt)
        self.assertIn("- [ ] AwsCtSqs for 111111111111", text)
        self.assertIn("- [x] AwsCfg for 111111111111", text)
        self.assertEqual(total, 1)

    def test_unhealthy_target_listed(self):
        write(self.src, "cloud-accounts", [])
        write(self.tgt, "cloud-accounts", [
            {"type": "AwsCfg", "name": "x", "account": "2", "enabled": True, "ok": False}])
        text, _ = compare.build(self.src, self.tgt)
        self.assertIn("Target integrations that report an error", text)

    def test_alert_channel_by_type_and_name(self):
        write(self.src, "alert-channels", [{"type": "SplunkHec", "name": "siem"}])
        write(self.tgt, "alert-channels", [{"type": "Webhook", "name": "siem"}])
        text, total = compare.build(self.src, self.tgt)
        self.assertIn("- [ ] SplunkHec / siem", text)
        self.assertEqual(total, 1)

    def test_code_repository_missing_in_target(self):
        write(self.src, "code-repositories", [
            {"provider": "GITHUB", "repository": "github.com/example/app", "defaultBranch": "main"},
            {"provider": "GITHUB", "repository": "github.com/example/infra", "defaultBranch": "main"},
        ])
        write(self.tgt, "code-repositories", [
            {"provider": "GITHUB", "repository": "github.com/example/app", "defaultBranch": "main"},
        ])
        text, total = compare.build(self.src, self.tgt)
        self.assertIn("- [ ] GITHUB / github.com/example/infra", text)
        self.assertEqual(total, 1)

    def test_users_match_case_insensitive(self):
        write(self.src, "team-users", [{"email": "A@example.com"}])
        write(self.tgt, "team-users", [{"email": "a@example.com"}])
        text, total = compare.build(self.src, self.tgt)
        self.assertIn("All 1 present in the target.", text)
        self.assertEqual(total, 0)

    def test_policy_state_difference(self):
        write(self.src, "policies-state", [
            {"policyId": "lacework-global-1", "owner": "Lacework", "enabled": True, "alertEnabled": True, "severity": "high"}])
        write(self.tgt, "policies-state", [
            {"policyId": "lacework-global-1", "owner": "Lacework", "enabled": False, "alertEnabled": True, "severity": "high"}])
        text, total = compare.build(self.src, self.tgt)
        self.assertIn("lacework-global-1: enabled: False -> True", text)
        self.assertEqual(total, 1)

    def test_missing_files_are_empty(self):
        text, total = compare.build(self.src, self.tgt)
        self.assertEqual(total, 0)
        self.assertIn("The source tenant has no cloud integrations.", text)


class EmptySourceTest(unittest.TestCase):
    def test_empty_source_detected(self):
        self.assertTrue(compare.is_empty(tempfile.mkdtemp()))

    def test_non_empty_source(self):
        d = tempfile.mkdtemp()
        write(d, "team-users", [{"email": "a@example.com"}])
        self.assertFalse(compare.is_empty(d))


if __name__ == "__main__":
    unittest.main()
