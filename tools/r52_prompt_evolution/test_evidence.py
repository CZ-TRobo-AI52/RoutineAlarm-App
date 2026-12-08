"""Tests for R52 benchmark evidence manifest creation and verification."""
import json
from pathlib import Path
import tempfile
import unittest

from evidence import build_manifest, verify_manifest


class EvidenceManifestTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.artifact = self.root / "artifact"
        self.artifact.mkdir()
        registry_dir = self.root / "tools" / "r52_prompt_evolution"
        registry_dir.mkdir(parents=True)
        (registry_dir / "registry.json").write_text('{"registry_id":"test"}', encoding="utf-8")
        (registry_dir / "benchmark_cases.json").write_text('{"benchmark_id":"test-v1"}', encoding="utf-8")
        self.report = self.artifact / "benchmark_report.json"
        self.report.write_text('{"benchmark_id":"test-v1"}', encoding="utf-8")
        self.test_log = self.artifact / "unit_tests.log"
        self.test_log.write_text("Ran 1 test\nOK\n", encoding="utf-8")
        self.event = self.root / "event.json"
        self.event.write_text(json.dumps({
            "pull_request": {"head": {"sha": "b" * 40}}
        }), encoding="utf-8")
        self.env = {
            "GITHUB_SHA": "a" * 40,
            "GITHUB_EVENT_PATH": str(self.event),
            "GITHUB_RUN_ID": "12345",
            "GITHUB_RUN_ATTEMPT": "1",
            "GITHUB_REPOSITORY": "owner/repo",
            "GITHUB_WORKFLOW": "R52 Prompt Evolution",
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_HEAD_REF": "feature/r52",
        }

    def tearDown(self):
        self.temp.cleanup()

    def test_manifest_binds_run_inputs_outputs_and_test_log(self):
        manifest = build_manifest(self.root, self.report, self.test_log, self.env)
        path = self.artifact / "manifest.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        result = verify_manifest(path, self.artifact, self.root, self.env)
        self.assertTrue(result["passed"], result["errors"])
        self.assertEqual(len(result["checked_files"]), 4)
        self.assertEqual(manifest["source_head_sha"], "b" * 40)
        self.assertEqual(manifest["workflow_commit_sha"], "a" * 40)

    def test_verifier_detects_artifact_tampering(self):
        manifest = build_manifest(self.root, self.report, self.test_log, self.env)
        path = self.artifact / "manifest.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        self.test_log.write_text("tampered", encoding="utf-8")
        result = verify_manifest(path, self.artifact, self.root, self.env)
        self.assertFalse(result["passed"])
        self.assertIn("SHA-256 mismatch: unit_test_log", result["errors"])

    def test_verifier_detects_run_identity_mismatch(self):
        manifest = build_manifest(self.root, self.report, self.test_log, self.env)
        path = self.artifact / "manifest.json"
        path.write_text(json.dumps(manifest), encoding="utf-8")
        other_env = dict(self.env, GITHUB_RUN_ID="54321")
        result = verify_manifest(path, self.artifact, self.root, other_env)
        self.assertFalse(result["passed"])
        self.assertIn("workflow_run_id does not match the current verification job", result["errors"])


if __name__ == "__main__":
    unittest.main()
