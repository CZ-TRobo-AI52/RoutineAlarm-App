"""Candidate admission regressions using synthetic, independently pinned fixtures.

Pins in this file are TEST FIXTURES, not production attestations. A production
controller must obtain its manifest pin and expected run context independently
of the candidate submitting evidence.
"""
from __future__ import annotations

from dataclasses import replace
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest

from engine import Evaluation, PromptEvaluator, VerificationResult
from evidence import (
    CandidateEvidence,
    CandidateIdentity,
    EvidenceVerification,
    MAX_EVIDENCE_FILE_BYTES,
    VerificationContext,
    build_manifest,
    sha256_file,
)


BASELINE_METRICS = {
    "accuracy": .70,
    "completeness": .70,
    "generalization": .60,
    "reliability": .90,
    "token_cost": 1000,
}
CANDIDATE_METRICS = {
    "accuracy": .78,
    "completeness": .76,
    "generalization": .68,
    "reliability": .90,
    "token_cost": 1050,
}


class EvidenceFixture:
    """A complete four-file evidence bundle with an explicit test trust root."""

    def __init__(self, *, baseline_metrics=None, candidate_metrics=None):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.artifact = self.root / "artifact"
        self.artifact.mkdir()
        registry_dir = self.root / "tools" / "r52_prompt_evolution"
        registry_dir.mkdir(parents=True)
        (registry_dir / "registry.json").write_text(
            '{"registry_id":"test-registry"}', encoding="utf-8"
        )
        (registry_dir / "benchmark_cases.json").write_text(
            '{"benchmark_id":"candidate-quality-v1"}', encoding="utf-8"
        )
        self.identity = CandidateIdentity(
            "candidate-v1", hashlib.sha256(b"fixed candidate instructions").hexdigest()
        )
        self.baseline_metrics = dict(BASELINE_METRICS)
        self.baseline_metrics.update(baseline_metrics or {})
        self.candidate_metrics = dict(CANDIDATE_METRICS)
        self.candidate_metrics.update(candidate_metrics or {})
        self.report_data = {
            "benchmark_id": "candidate-quality-v1",
            "evaluation": {
                "candidate": {
                    "candidate_id": self.identity.candidate_id,
                    "content_sha256": self.identity.content_sha256,
                },
                "metrics": dict(self.candidate_metrics),
                "baseline_metrics": dict(self.baseline_metrics),
            },
        }
        self.report = self.artifact / "benchmark_report.json"
        self.write_report()
        self.test_log = self.artifact / "unit_tests.log"
        self.test_log.write_text("Ran 1 test\nOK\n", encoding="utf-8")
        event = self.root / "event.json"
        event.write_text(json.dumps({
            "pull_request": {"head": {"sha": "b" * 40}}
        }), encoding="utf-8")
        self.env = {
            "GITHUB_SHA": "a" * 40,
            "GITHUB_EVENT_PATH": str(event),
            "GITHUB_RUN_ID": "12345",
            "GITHUB_RUN_ATTEMPT": "2",
            "GITHUB_REPOSITORY": "owner/repo",
            "GITHUB_WORKFLOW": "Candidate Evaluation",
            "GITHUB_EVENT_NAME": "pull_request",
            "GITHUB_HEAD_REF": "feature/candidate-evidence",
        }
        self.manifest_path = self.artifact / "manifest.json"
        self.manifest = build_manifest(self.root, self.report, self.test_log, self.env)
        self.write_manifest()
        self.context = VerificationContext(
            repo_root=self.root,
            repository="owner/repo",
            workflow="Candidate Evaluation",
            workflow_commit_sha="a" * 40,
            source_head_sha="b" * 40,
            workflow_run_id=12345,
            workflow_run_attempt=2,
            benchmark_id="candidate-quality-v1",
            candidate=self.identity,
            manifest_sha256=sha256_file(self.manifest_path),
        )
        self.evidence = CandidateEvidence(self.manifest_path, self.artifact)

    @property
    def baseline(self):
        return Evaluation(**self.baseline_metrics)

    @property
    def candidate(self):
        return Evaluation(
            **self.candidate_metrics, candidate=self.identity, evidence=self.evidence
        )

    @property
    def evaluator(self):
        return PromptEvaluator(verification_context=self.context)

    def write_report(self):
        self.report.write_text(json.dumps(self.report_data), encoding="utf-8")

    def write_manifest(self, manifest=None, *, repin=False):
        if manifest is not None:
            self.manifest = manifest
        self.manifest_path.write_text(json.dumps(self.manifest), encoding="utf-8")
        if repin:
            self.repin_for_test()

    def rebuild_manifest(self, *, repin=True):
        self.manifest = build_manifest(self.root, self.report, self.test_log, self.env)
        self.write_manifest(repin=repin)

    def repin_for_test(self):
        # Deliberately controlled by the test, never inferred from candidate data.
        self.context = replace(
            self.context, manifest_sha256=sha256_file(self.manifest_path)
        )

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.temp.cleanup()


class CandidateEvidenceTests(unittest.TestCase):
    def assert_rejected(self, fixture, *, candidate=None, baseline=None, context=None):
        evaluator = (fixture.evaluator if context is None else
                     PromptEvaluator(verification_context=context))
        decision = evaluator.compare(
            fixture.baseline if baseline is None else baseline,
            fixture.candidate if candidate is None else candidate,
        )
        self.assertFalse(decision.accepted, decision)
        self.assertIn("verification", decision.reason)
        return decision

    def test_accepts_current_candidate_with_rechecked_evidence(self):
        with EvidenceFixture() as f:
            decision = f.evaluator.compare(f.baseline, f.candidate)
            self.assertTrue(decision.accepted, decision.reason)
            self.assertGreater(decision.quality_delta, 0)
            self.assertNotEqual(f.context.source_head_sha, f.context.workflow_commit_sha)

    def test_legacy_boolean_keyword_and_sixth_positional_argument_are_rejected(self):
        metrics = tuple(CANDIDATE_METRICS.values())
        with self.assertRaises(TypeError):
            Evaluation(*metrics, verified=True)
        with self.assertRaises(TypeError):
            Evaluation(*metrics, True)

    def test_caller_supplied_pass_flags_and_forged_results_cannot_admit_candidate(self):
        impostors = (
            True,
            {"passed": True},
            SimpleNamespace(passed=True, errors=()),
            VerificationResult(True, "a" * 64, "a" * 64, True, "passed"),
            EvidenceVerification(True, ()),
        )
        with EvidenceFixture() as f:
            for impostor in impostors:
                with self.subTest(impostor=type(impostor).__name__):
                    try:
                        candidate = replace(f.candidate, evidence=impostor)
                    except (TypeError, ValueError):
                        continue
                    self.assert_rejected(f, candidate=candidate)

    def test_missing_context_evidence_or_candidate_identity_is_rejected(self):
        with EvidenceFixture() as f:
            decision = PromptEvaluator().compare(f.baseline, f.candidate)
            self.assertFalse(decision.accepted)
            self.assertIn("verification", decision.reason)
            self.assert_rejected(f, candidate=replace(f.candidate, evidence=None))
            self.assert_rejected(f, candidate=replace(f.candidate, candidate=None))

    def test_rehashed_forgery_cannot_replace_independently_pinned_manifest(self):
        with EvidenceFixture() as f:
            f.report_data["evaluation"]["metrics"]["accuracy"] = .99
            f.write_report()
            f.rebuild_manifest(repin=False)
            forged_candidate = replace(f.candidate, accuracy=.99)
            decision = self.assert_rejected(f, candidate=forged_candidate)
            self.assertIn("manifest", decision.reason)

    def test_each_artifact_is_rechecked_after_a_previously_successful_comparison(self):
        for key in ("benchmark_report", "unit_test_log", "prompt_registry", "benchmark_cases"):
            with self.subTest(file=key), EvidenceFixture() as f:
                evaluator = f.evaluator
                candidate = f.candidate
                self.assertTrue(evaluator.compare(f.baseline, candidate).accepted)
                record = f.manifest["files"][key]
                base = f.artifact if record["location"] == "artifact" else f.root
                path = base / record["path"]
                path.write_bytes(path.read_bytes() + b"\nchanged")
                decision = evaluator.compare(f.baseline, candidate)
                self.assertFalse(decision.accepted, decision.reason)
                self.assertIn("verification", decision.reason)

    def test_stale_source_workflow_commit_run_and_attempt_are_rejected(self):
        replacements = {
            "source_head_sha": "c" * 40,
            "workflow_commit_sha": "d" * 40,
            "workflow_run_id": 54321,
            "workflow_run_attempt": 3,
        }
        with EvidenceFixture() as f:
            for field, value in replacements.items():
                with self.subTest(field=field):
                    context = replace(f.context, **{field: value})
                    decision = self.assert_rejected(f, context=context)
                    self.assertIn(field, decision.reason)

    def test_wrong_repository_workflow_or_benchmark_is_rejected(self):
        replacements = {
            "repository": "other/repo",
            "workflow": "Other Evaluation",
            "benchmark_id": "another-benchmark",
        }
        with EvidenceFixture() as f:
            for field, value in replacements.items():
                with self.subTest(field=field):
                    self.assert_rejected(f, context=replace(f.context, **{field: value}))

    def test_other_candidate_id_or_content_cannot_reuse_identical_scores(self):
        with EvidenceFixture() as f:
            for identity in (
                replace(f.identity, candidate_id="other-candidate"),
                replace(f.identity, content_sha256="e" * 64),
            ):
                with self.subTest(identity=identity):
                    self.assert_rejected(f, candidate=replace(f.candidate, candidate=identity))

    def test_report_for_another_candidate_is_rejected_even_with_a_pinned_manifest(self):
        for field, value in (("candidate_id", "other-candidate"), ("content_sha256", "e" * 64)):
            with self.subTest(field=field), EvidenceFixture() as f:
                f.report_data["evaluation"]["candidate"][field] = value
                f.write_report()
                f.rebuild_manifest()
                self.assert_rejected(f)

    def test_changed_candidate_metrics_and_token_cost_do_not_reuse_evidence(self):
        with EvidenceFixture() as f:
            for field in CANDIDATE_METRICS:
                with self.subTest(field=field):
                    value = 1049 if field == "token_cost" else .95
                    decision = self.assert_rejected(f, candidate=replace(f.candidate, **{field: value}))
                    self.assertIn("metrics", decision.reason)

    def test_changed_baseline_metrics_do_not_reuse_evidence(self):
        with EvidenceFixture() as f:
            for field in BASELINE_METRICS:
                with self.subTest(field=field):
                    value = 1001 if field == "token_cost" else .50
                    decision = self.assert_rejected(f, baseline=replace(f.baseline, **{field: value}))
                    self.assertIn("baseline", decision.reason)

    def test_routing_only_report_is_not_candidate_quality_evidence(self):
        with EvidenceFixture() as f:
            del f.report_data["evaluation"]
            f.report_data["summary"] = {"direct_routing_recall": 1.0}
            f.write_report()
            f.rebuild_manifest()
            self.assert_rejected(f)

    def test_malformed_manifest_documents_fail_closed(self):
        for raw in ("{", "[]", "null", "{}"):
            with self.subTest(raw=raw), EvidenceFixture() as f:
                f.manifest_path.write_text(raw, encoding="utf-8")
                f.repin_for_test()
                self.assert_rejected(f)

    def test_duplicate_json_keys_are_rejected_even_with_matching_hashes(self):
        for document in ("manifest", "report"):
            with self.subTest(document=document), EvidenceFixture() as f:
                if document == "manifest":
                    raw = f.manifest_path.read_text(encoding="utf-8")
                    f.manifest_path.write_text(
                        '{"test_exit_code":1,' + raw[1:], encoding="utf-8"
                    )
                    f.repin_for_test()
                else:
                    raw = f.report.read_text(encoding="utf-8")
                    f.report.write_text(
                        '{"benchmark_id":"other-benchmark",' + raw[1:], encoding="utf-8"
                    )
                    f.manifest["files"]["benchmark_report"]["sha256"] = sha256_file(f.report)
                    f.write_manifest(repin=True)
                self.assert_rejected(f)

    def test_malformed_file_records_fail_closed(self):
        for location, value in (("files", []), ("files", None), ("record", []), ("record", None)):
            with self.subTest(location=location, value=value), EvidenceFixture() as f:
                if location == "files":
                    f.manifest["files"] = value
                else:
                    f.manifest["files"]["benchmark_report"] = value
                f.write_manifest(repin=True)
                self.assert_rejected(f)

    def test_absolute_and_traversal_artifact_paths_are_rejected(self):
        for path_kind in ("absolute", "traversal"):
            with self.subTest(path_kind=path_kind), EvidenceFixture() as f:
                outside = f.root / "outside-report.json"
                outside.write_bytes(f.report.read_bytes())
                record = f.manifest["files"]["benchmark_report"]
                record["path"] = str(outside) if path_kind == "absolute" else "../outside-report.json"
                f.write_manifest(repin=True)
                self.assert_rejected(f)

    def test_artifact_and_repository_symlinks_cannot_escape_their_roots(self):
        for key in ("benchmark_report", "prompt_registry"):
            with self.subTest(file=key), EvidenceFixture() as f, tempfile.TemporaryDirectory() as external:
                record = f.manifest["files"][key]
                base = f.artifact if record["location"] == "artifact" else f.root
                path = base / record["path"]
                outside = Path(external) / path.name
                outside.write_bytes(path.read_bytes())
                path.unlink()
                path.symlink_to(outside)
                self.assert_rejected(f)

    def test_malformed_reports_with_matching_hashes_fail_closed(self):
        for raw in ("{", "[]", "null", '{"benchmark_id":"candidate-quality-v1","evaluation":[]}'):
            with self.subTest(raw=raw), EvidenceFixture() as f:
                f.report.write_text(raw, encoding="utf-8")
                f.manifest["files"]["benchmark_report"]["sha256"] = sha256_file(f.report)
                f.write_manifest(repin=True)
                self.assert_rejected(f)

    def test_malformed_evaluation_numbers_are_rejected_at_construction(self):
        invalid = (
            ("accuracy", True), ("accuracy", "0.8"),
            ("accuracy", float("nan")), ("accuracy", float("inf")),
            ("accuracy", 10 ** 400),
            ("token_cost", True), ("token_cost", 1.5),
            ("token_cost", -1), ("token_cost", "1000"),
            ("token_cost", float("nan")), ("token_cost", float("inf")),
        )
        for field, value in invalid:
            with self.subTest(field=field, value=value):
                metrics = dict(CANDIDATE_METRICS, **{field: value})
                with self.assertRaises((TypeError, ValueError)):
                    Evaluation(**metrics)

    def test_malformed_report_metric_types_do_not_gain_authority_from_valid_hashes(self):
        invalid = (
            ("metrics", "accuracy", True),
            ("metrics", "accuracy", "0.78"),
            ("metrics", "accuracy", float("nan")),
            ("metrics", "accuracy", float("inf")),
            ("metrics", "accuracy", 10 ** 400),
            ("metrics", "token_cost", 1050.0),
            ("baseline_metrics", "token_cost", True),
        )
        for section, field, value in invalid:
            with self.subTest(section=section, field=field, value=value), EvidenceFixture() as f:
                f.report_data["evaluation"][section][field] = value
                f.write_report()
                f.manifest["files"]["benchmark_report"]["sha256"] = sha256_file(f.report)
                f.write_manifest(repin=True)
                self.assert_rejected(f)

    def test_valid_evidence_still_requires_quality_cost_and_minimum_gain_gates(self):
        cases = (
            ({"accuracy": .90, "completeness": .90, "generalization": .90,
              "reliability": .70}, "regressed"),
            ({"token_cost": 1200}, "token cost"),
            (BASELINE_METRICS, "minimum gain"),
        )
        for metrics, reason in cases:
            with self.subTest(reason=reason), EvidenceFixture(candidate_metrics=metrics) as f:
                decision = f.evaluator.compare(f.baseline, f.candidate)
                self.assertFalse(decision.accepted)
                self.assertIn(reason, decision.reason)
                self.assertNotIn("verification", decision.reason)

    def test_missing_evidence_files_are_rejected(self):
        for key in ("benchmark_report", "unit_test_log", "prompt_registry", "benchmark_cases"):
            with self.subTest(file=key), EvidenceFixture() as f:
                record = f.manifest["files"][key]
                base = f.artifact if record["location"] == "artifact" else f.root
                (base / record["path"]).unlink()
                self.assert_rejected(f)

    @unittest.skipUnless(os.name == "posix" and hasattr(os, "mkfifo"), "requires POSIX FIFOs")
    def test_fifo_manifest_and_report_are_rejected_without_blocking(self):
        # A child-process deadline keeps this regression test bounded even if
        # the verifier accidentally restores a blocking open/read in future.
        script = """
import json
import os
import sys
from test_candidate_evidence import EvidenceFixture

with EvidenceFixture() as fixture:
    path = fixture.manifest_path if sys.argv[1] == "manifest" else fixture.report
    path.unlink()
    os.mkfifo(path)
    decision = fixture.evaluator.compare(fixture.baseline, fixture.candidate)
    print(json.dumps({"accepted": decision.accepted, "reason": decision.reason}))
"""
        for target, reason in (
            ("manifest", "cannot read evidence manifest"),
            ("report", "unreadable evidence file"),
        ):
            with self.subTest(target=target):
                try:
                    result = subprocess.run(
                        [sys.executable, "-c", script, target],
                        cwd=Path(__file__).resolve().parent,
                        capture_output=True,
                        text=True,
                        timeout=5,
                        check=False,
                    )
                except subprocess.TimeoutExpired:
                    self.fail(f"verification blocked on the {target} FIFO for five seconds")
                self.assertEqual(result.returncode, 0, result.stderr)
                decision = json.loads(result.stdout)
                self.assertFalse(decision["accepted"], decision)
                self.assertIn(reason, decision["reason"])

    def test_oversized_manifest_and_report_are_refused_at_the_read_boundary(self):
        for target, reason in (
            ("manifest", "cannot read evidence manifest"),
            ("report", "unreadable evidence file"),
        ):
            with self.subTest(target=target), EvidenceFixture() as f:
                path = f.manifest_path if target == "manifest" else f.report
                # Sparse extension exercises the size gate without allocating
                # or reading an oversized byte buffer in the test itself.
                with path.open("r+b") as stream:
                    stream.truncate(MAX_EVIDENCE_FILE_BYTES + 1)
                decision = self.assert_rejected(f)
                self.assertIn(reason, decision.reason)

    def test_failed_or_malformed_test_exit_status_is_rejected(self):
        for exit_code in (1, True, "0"):
            with self.subTest(exit_code=exit_code), EvidenceFixture() as f:
                f.manifest["test_exit_code"] = exit_code
                f.write_manifest(repin=True)
                self.assert_rejected(f)


if __name__ == "__main__":
    unittest.main()
