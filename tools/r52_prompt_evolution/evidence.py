"""Create and re-check R52 evidence; hashes alone do not authenticate its author.

Candidate evaluation requires an independently supplied VerificationContext. Its
manifest pin must come from the trusted verifier/control path, never from the
candidate's own bundle. Verification establishes integrity and attribution, not
that benchmark labels or measured model-quality scores are scientifically valid.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
import hashlib
import json
import math
import os
from pathlib import Path
import re
import stat
from typing import Any, Mapping


SHA_RE = re.compile(r"^[0-9a-f]{40}$")
DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
MAX_EVIDENCE_FILE_BYTES = 16 * 1024 * 1024
METRICS = ("accuracy", "completeness", "generalization", "reliability", "token_cost")
FILE_LOCATIONS = {
    "benchmark_report": "artifact",
    "unit_test_log": "artifact",
    "prompt_registry": "repository",
    "benchmark_cases": "repository",
}


def _require_text(name: str, value: str, pattern: re.Pattern[str] | None = None) -> None:
    if type(value) is not str or not value.strip() or (pattern and not pattern.fullmatch(value)):
        raise ValueError(f"invalid {name}")


def _require_path(name: str, value: str | Path) -> None:
    if not isinstance(value, (str, Path)) or not str(value) or "\0" in str(value):
        raise ValueError(f"invalid {name}")


@dataclass(frozen=True)
class CandidateIdentity:
    candidate_id: str
    content_sha256: str

    def __post_init__(self) -> None:
        _require_text("candidate_id", self.candidate_id)
        _require_text("content_sha256", self.content_sha256, DIGEST_RE)


@dataclass(frozen=True)
class CandidateEvidence:
    """Untrusted artifact locations, with no caller-supplied success flag."""

    manifest_path: str | Path
    artifact_dir: str | Path

    def __post_init__(self) -> None:
        _require_path("manifest_path", self.manifest_path)
        _require_path("artifact_dir", self.artifact_dir)


@dataclass(frozen=True)
class VerificationContext:
    """Trusted expectations from an independent verifier, not candidate input.

    Construct this in the coordinator/control path after independently checking
    the expected repository, source, run and manifest. A digest copied from the
    candidate's bundle is not an independent trust anchor. Refresh this context
    when the expected source, run or attempt changes.
    """

    repo_root: str | Path
    repository: str
    workflow: str
    workflow_commit_sha: str
    source_head_sha: str
    workflow_run_id: int
    workflow_run_attempt: int
    benchmark_id: str
    candidate: CandidateIdentity
    manifest_sha256: str

    def __post_init__(self) -> None:
        _require_path("repo_root", self.repo_root)
        for name in ("repository", "workflow", "benchmark_id"):
            _require_text(name, getattr(self, name))
        for name in ("workflow_commit_sha", "source_head_sha"):
            _require_text(name, getattr(self, name), SHA_RE)
        _require_text("manifest_sha256", self.manifest_sha256, DIGEST_RE)
        for name in ("workflow_run_id", "workflow_run_attempt"):
            value = getattr(self, name)
            if type(value) is not int or value <= 0:
                raise ValueError(f"{name} must be a positive integer")
        if type(self.candidate) is not CandidateIdentity:
            raise TypeError("candidate must be a CandidateIdentity")


@dataclass(frozen=True)
class EvidenceVerification:
    passed: bool
    errors: tuple[str, ...]


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _read_evidence_bytes(path: str | Path) -> bytes:
    """Take a bounded regular-file snapshot without blocking on a FIFO/device."""
    def opener(name: str, flags: int) -> int:
        return os.open(name, flags | getattr(os, "O_NONBLOCK", 0))

    with open(path, "rb", opener=opener) as stream:
        info = os.fstat(stream.fileno())
        if not stat.S_ISREG(info.st_mode):
            raise ValueError("evidence must be a regular file")
        if info.st_size > MAX_EVIDENCE_FILE_BYTES:
            raise ValueError("evidence file exceeds the 16 MiB limit")
        data = stream.read(MAX_EVIDENCE_FILE_BYTES + 1)
        if len(data) > MAX_EVIDENCE_FILE_BYTES:
            raise ValueError("evidence file exceeds the 16 MiB limit")
        return data


def _json_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"duplicate JSON key: {key}")
        result[key] = value
    return result


def _finite_float(value: str) -> float:
    number = float(value)
    if not math.isfinite(number):
        raise ValueError("non-finite JSON number")
    return number


def _read_json(data: bytes, label: str, errors: list[str]) -> dict[str, Any] | None:
    try:
        value = json.loads(data.decode("utf-8"), object_pairs_hook=_json_object,
                           parse_float=_finite_float, parse_constant=_finite_float)
        if type(value) is not dict:
            raise ValueError("root must be an object")
        return value
    except (UnicodeError, ValueError, RecursionError):
        errors.append(f"{label} is not a valid JSON object")
        return None


def _source_head_sha(environment: Mapping[str, str]) -> str:
    event_path = environment.get("GITHUB_EVENT_PATH")
    if event_path:
        try:
            event = _read_json(Path(event_path).read_bytes(), "event", [])
            head_sha = (event or {}).get("pull_request", {}).get("head", {}).get("sha")
            if isinstance(head_sha, str) and SHA_RE.fullmatch(head_sha):
                return head_sha
        except (OSError, ValueError, AttributeError):
            pass
    return environment.get("GITHUB_SHA", "")


def build_manifest(
    repo_root: str | Path,
    report_path: str | Path,
    test_log_path: str | Path,
    environment: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    env = environment if environment is not None else os.environ
    root = Path(repo_root)
    errors: list[str] = []
    report = _read_json(Path(report_path).read_bytes(), "benchmark report", errors)
    if report is None:
        raise ValueError(errors[0])
    workflow_sha = env.get("GITHUB_SHA", "")
    source_sha = _source_head_sha(env)
    _require_text("GITHUB_SHA", workflow_sha, SHA_RE)
    _require_text("source head commit", source_sha, SHA_RE)
    run_id = env.get("GITHUB_RUN_ID", "")
    attempt = env.get("GITHUB_RUN_ATTEMPT", "1")
    for name, value in (("GITHUB_RUN_ID", run_id), ("GITHUB_RUN_ATTEMPT", attempt)):
        if type(value) is not str or not value.isascii() or not value.isdigit() or int(value) <= 0:
            raise ValueError(f"{name} must be a positive integer")

    files = {
        "benchmark_report": {
            "location": "artifact", "path": "benchmark_report.json",
            "sha256": sha256_file(report_path),
        },
        "unit_test_log": {
            "location": "artifact", "path": "unit_tests.log",
            "sha256": sha256_file(test_log_path),
        },
        "prompt_registry": {
            "location": "repository", "path": "tools/r52_prompt_evolution/registry.json",
            "sha256": sha256_file(root / "tools/r52_prompt_evolution/registry.json"),
        },
        "benchmark_cases": {
            "location": "repository", "path": "tools/r52_prompt_evolution/benchmark_cases.json",
            "sha256": sha256_file(root / "tools/r52_prompt_evolution/benchmark_cases.json"),
        },
    }
    return {
        "schema_version": 1,
        "evidence_status": "CI_GENERATED_PENDING_SEPARATE_JOB_REHASH",
        "repository": env.get("GITHUB_REPOSITORY", ""),
        "workflow": env.get("GITHUB_WORKFLOW", ""),
        "event_name": env.get("GITHUB_EVENT_NAME", ""),
        "branch": env.get("GITHUB_HEAD_REF") or env.get("GITHUB_REF_NAME", ""),
        "workflow_commit_sha": workflow_sha,
        "source_head_sha": source_sha,
        "workflow_run_id": int(run_id),
        "workflow_run_attempt": int(attempt),
        "benchmark_id": report.get("benchmark_id", ""),
        "test_exit_code": 0,
        "files": files,
    }


def _manifest_snapshot(
    manifest_path: str | Path, artifact_dir: str | Path, repo_root: str | Path,
    expected: Mapping[str, Any], manifest_sha256: str | None = None,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    """Hash and parse the same bytes; no cached verdicts or second report read."""
    errors: list[str] = []
    checked_files: list[str] = []
    manifest: dict[str, Any] = {}
    report = None
    actual_manifest_digest = None
    try:
        manifest_bytes = _read_evidence_bytes(manifest_path)
        actual_manifest_digest = hashlib.sha256(manifest_bytes).hexdigest()
        if manifest_sha256 is not None and actual_manifest_digest != manifest_sha256:
            errors.append("manifest SHA-256 mismatch")
        manifest = _read_json(manifest_bytes, "evidence manifest", errors) or {}
    except (OSError, ValueError):
        errors.append("cannot read evidence manifest")

    if type(manifest.get("schema_version")) is not int or manifest.get("schema_version") != 1:
        errors.append("unsupported evidence manifest schema")
    if type(manifest.get("test_exit_code")) is not int or manifest.get("test_exit_code") != 0:
        errors.append("recorded test exit code is not zero")
    for name, label in (("workflow_commit_sha", "workflow commit SHA"),
                        ("source_head_sha", "source head SHA")):
        value = manifest.get(name)
        if type(value) is not str or not SHA_RE.fullmatch(value):
            errors.append(f"invalid {label}")
    for name in ("workflow_run_id", "workflow_run_attempt"):
        value = manifest.get(name)
        if type(value) is not int or value <= 0:
            errors.append(f"invalid {name}")
    for key, value in expected.items():
        if manifest.get(key) != value:
            errors.append(f"{key} does not match the current verification job")

    files = manifest.get("files")
    if type(files) is not dict:
        errors.append("evidence manifest files must be an object")
        files = {}
    for key, required_location in FILE_LOCATIONS.items():
        record = files.get(key)
        if type(record) is not dict:
            errors.append(f"missing or invalid file record: {key}")
            continue
        relative = record.get("path")
        digest = record.get("sha256")
        if type(relative) is not str or not relative or "\0" in relative:
            errors.append(f"invalid relative path for {key}")
            continue
        if Path(relative).is_absolute() or ".." in Path(relative).parts or "\\" in relative:
            errors.append(f"invalid relative path for {key}")
            continue
        if type(digest) is not str or not DIGEST_RE.fullmatch(digest):
            errors.append(f"invalid SHA-256 for {key}")
            continue
        if record.get("location") != required_location:
            errors.append(f"invalid file location for {key}")
            continue
        try:
            base = Path(artifact_dir if required_location == "artifact" else repo_root).resolve()
            path = (base / relative).resolve()
            if not path.is_relative_to(base):
                errors.append(f"evidence path escapes its root: {key}")
                continue
            data = _read_evidence_bytes(path)
        except (OSError, ValueError, RuntimeError):
            errors.append(f"missing or unreadable evidence file: {key}")
            continue
        if hashlib.sha256(data).hexdigest() != digest:
            errors.append(f"SHA-256 mismatch: {key}")
            continue
        checked_files.append(key)
        if key == "benchmark_report":
            report = _read_json(data, "benchmark report", errors)
            if report is not None and report.get("benchmark_id") != manifest.get("benchmark_id"):
                errors.append("benchmark ID does not match the report")

    return {
        "passed": not errors,
        "checked_files": checked_files,
        "errors": errors,
        "workflow_run_id": manifest.get("workflow_run_id"),
        "source_head_sha": manifest.get("source_head_sha"),
        "manifest_sha256": actual_manifest_digest,
    }, report


def verify_manifest(
    manifest_path: str | Path,
    artifact_dir: str | Path,
    repo_root: str | Path,
    environment: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    """Legacy integrity CLI; its result alone does not authorize an Evaluation."""
    env = environment if environment is not None else os.environ
    expected: dict[str, Any] = {}
    for key, env_key in (("workflow_commit_sha", "GITHUB_SHA"),
                         ("repository", "GITHUB_REPOSITORY"), ("workflow", "GITHUB_WORKFLOW")):
        if env_key in env:
            expected[key] = env[env_key]
    if "GITHUB_SHA" in env or "GITHUB_EVENT_PATH" in env:
        expected["source_head_sha"] = _source_head_sha(env)
    env_errors = []
    for key, env_key in (("workflow_run_id", "GITHUB_RUN_ID"),
                         ("workflow_run_attempt", "GITHUB_RUN_ATTEMPT")):
        if env_key in env:
            value = env[env_key]
            if type(value) is str and value.isascii() and value.isdigit() and int(value) > 0:
                expected[key] = int(value)
            else:
                env_errors.append(f"invalid verification environment: {env_key}")
    result, _ = _manifest_snapshot(manifest_path, artifact_dir, repo_root, expected)
    result["errors"].extend(env_errors)
    result["passed"] = not result["errors"]
    return result


def _valid_metrics(values: Any) -> bool:
    if not isinstance(values, Mapping) or set(values) != set(METRICS):
        return False
    for name in METRICS[:-1]:
        value = values[name]
        if type(value) not in (int, float) or not 0 <= value <= 1 or not math.isfinite(value):
            return False
    cost = values["token_cost"]
    return type(cost) is int and cost >= 0


def verify_candidate_evidence(
    evidence: CandidateEvidence | None,
    context: VerificationContext | None,
    candidate: CandidateIdentity | None,
    candidate_metrics: Mapping[str, int | float],
    baseline_metrics: Mapping[str, int | float],
) -> EvidenceVerification:
    """Revalidate candidate-bound evidence against independent trusted pins."""
    if type(evidence) is not CandidateEvidence:
        return EvidenceVerification(False, ("candidate lacks typed evidence",))
    if type(context) is not VerificationContext:
        return EvidenceVerification(False, ("candidate lacks a trusted verification context",))
    if type(candidate) is not CandidateIdentity or candidate != context.candidate:
        return EvidenceVerification(False, ("candidate identity does not match the verification context",))
    if not _valid_metrics(candidate_metrics) or not _valid_metrics(baseline_metrics):
        return EvidenceVerification(False, ("invalid candidate or baseline metrics",))

    expected = {name: getattr(context, name) for name in (
        "repository", "workflow", "workflow_commit_sha", "source_head_sha",
        "workflow_run_id", "workflow_run_attempt", "benchmark_id",
    )}
    result, report = _manifest_snapshot(
        evidence.manifest_path, evidence.artifact_dir, context.repo_root,
        expected, context.manifest_sha256,
    )
    errors = result["errors"]
    evaluation = report.get("evaluation") if report is not None else None
    if type(evaluation) is not dict:
        errors.append("benchmark report lacks a candidate evaluation binding")
    else:
        identity = {"candidate_id": candidate.candidate_id, "content_sha256": candidate.content_sha256}
        if evaluation.get("candidate") != identity:
            errors.append("candidate identity does not match the evidence report")
        metrics = evaluation.get("metrics")
        if not _valid_metrics(metrics) or metrics != dict(candidate_metrics):
            errors.append("candidate metrics do not match the evidence report")
        baseline = evaluation.get("baseline_metrics")
        if not _valid_metrics(baseline) or baseline != dict(baseline_metrics):
            errors.append("baseline metrics do not match the evidence report")
    return EvidenceVerification(not errors, tuple(errors))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)
    create = subparsers.add_parser("create")
    create.add_argument("--repo-root", type=Path, default=Path.cwd())
    create.add_argument("--report", type=Path, required=True)
    create.add_argument("--test-log", type=Path, required=True)
    create.add_argument("--output", type=Path, required=True)
    verify = subparsers.add_parser("verify")
    verify.add_argument("--repo-root", type=Path, default=Path.cwd())
    verify.add_argument("--artifact-dir", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "create":
        manifest = build_manifest(args.repo_root, args.report, args.test_log)
        args.output.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
        print(json.dumps({"created": str(args.output), "workflow_run_id": manifest["workflow_run_id"]}))
        return
    result = verify_manifest(args.artifact_dir / "manifest.json", args.artifact_dir, args.repo_root)
    print(json.dumps(result, indent=2, sort_keys=True))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
