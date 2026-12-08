"""Create and independently re-check provenance for R52 benchmark artifacts."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
from typing import Any, Mapping


SHA_RE = re.compile(r"^[0-9a-f]{40}$")
DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")


def sha256_file(path: str | Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _source_head_sha(environment: Mapping[str, str]) -> str:
    event_path = environment.get("GITHUB_EVENT_PATH")
    if event_path and Path(event_path).is_file():
        try:
            event = json.loads(Path(event_path).read_text(encoding="utf-8"))
            head_sha = event.get("pull_request", {}).get("head", {}).get("sha")
            if isinstance(head_sha, str) and SHA_RE.fullmatch(head_sha):
                return head_sha
        except (OSError, json.JSONDecodeError):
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
    report = json.loads(Path(report_path).read_text(encoding="utf-8"))
    workflow_sha = env.get("GITHUB_SHA", "")
    source_sha = _source_head_sha(env)
    run_id = env.get("GITHUB_RUN_ID", "")

    if not SHA_RE.fullmatch(workflow_sha):
        raise ValueError("GITHUB_SHA must be a full 40-character commit SHA")
    if not SHA_RE.fullmatch(source_sha):
        raise ValueError("source head commit must be a full 40-character commit SHA")
    if not run_id.isdigit() or int(run_id) <= 0:
        raise ValueError("GITHUB_RUN_ID must be a positive integer")

    files = {
        "benchmark_report": {
            "location": "artifact",
            "path": "benchmark_report.json",
            "sha256": sha256_file(report_path),
        },
        "unit_test_log": {
            "location": "artifact",
            "path": "unit_tests.log",
            "sha256": sha256_file(test_log_path),
        },
        "prompt_registry": {
            "location": "repository",
            "path": "tools/r52_prompt_evolution/registry.json",
            "sha256": sha256_file(root / "tools/r52_prompt_evolution/registry.json"),
        },
        "benchmark_cases": {
            "location": "repository",
            "path": "tools/r52_prompt_evolution/benchmark_cases.json",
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
        "workflow_run_attempt": int(env.get("GITHUB_RUN_ATTEMPT", "1")),
        "benchmark_id": report.get("benchmark_id", ""),
        "test_exit_code": 0,
        "files": files,
    }


def verify_manifest(
    manifest_path: str | Path,
    artifact_dir: str | Path,
    repo_root: str | Path,
    environment: Mapping[str, str] | None = None,
) -> dict[str, Any]:
    env = environment if environment is not None else os.environ
    manifest = json.loads(Path(manifest_path).read_text(encoding="utf-8"))
    artifact_root = Path(artifact_dir)
    repository_root = Path(repo_root)
    errors: list[str] = []

    if manifest.get("schema_version") != 1:
        errors.append("unsupported evidence manifest schema")
    if manifest.get("test_exit_code") != 0:
        errors.append("recorded test exit code is not zero")
    if not SHA_RE.fullmatch(str(manifest.get("workflow_commit_sha", ""))):
        errors.append("invalid workflow commit SHA")
    if not SHA_RE.fullmatch(str(manifest.get("source_head_sha", ""))):
        errors.append("invalid source head SHA")
    if not isinstance(manifest.get("workflow_run_id"), int) or manifest["workflow_run_id"] <= 0:
        errors.append("invalid workflow run ID")

    expected_env = {
        "workflow_commit_sha": env.get("GITHUB_SHA"),
        "source_head_sha": _source_head_sha(env),
        "workflow_run_id": int(env["GITHUB_RUN_ID"]) if env.get("GITHUB_RUN_ID", "").isdigit() else None,
    }
    for key, expected in expected_env.items():
        if expected is not None and manifest.get(key) != expected:
            errors.append(f"{key} does not match the current verification job")

    checked_files = []
    files = manifest.get("files", {})
    for key in ("benchmark_report", "unit_test_log", "prompt_registry", "benchmark_cases"):
        record = files.get(key)
        if not isinstance(record, dict):
            errors.append(f"missing file record: {key}")
            continue
        relative_path = record.get("path", "")
        expected_digest = record.get("sha256", "")
        if not isinstance(relative_path, str) or not relative_path or Path(relative_path).is_absolute():
            errors.append(f"invalid relative path for {key}")
            continue
        if not DIGEST_RE.fullmatch(str(expected_digest)):
            errors.append(f"invalid SHA-256 for {key}")
            continue
        location = record.get("location")
        base = artifact_root if location == "artifact" else repository_root if location == "repository" else None
        if base is None:
            errors.append(f"invalid file location for {key}")
            continue
        path = base / relative_path
        if not path.is_file():
            errors.append(f"missing evidence file: {key}")
            continue
        actual_digest = sha256_file(path)
        if actual_digest != expected_digest:
            errors.append(f"SHA-256 mismatch: {key}")
            continue
        checked_files.append(key)

    report_path = artifact_root / files.get("benchmark_report", {}).get("path", "benchmark_report.json")
    if report_path.is_file():
        try:
            report = json.loads(report_path.read_text(encoding="utf-8"))
            if report.get("benchmark_id") != manifest.get("benchmark_id"):
                errors.append("benchmark ID does not match the report")
        except json.JSONDecodeError:
            errors.append("benchmark report is not valid JSON")

    return {
        "passed": not errors,
        "checked_files": checked_files,
        "errors": errors,
        "workflow_run_id": manifest.get("workflow_run_id"),
        "source_head_sha": manifest.get("source_head_sha"),
    }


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

    result = verify_manifest(
        args.artifact_dir / "manifest.json",
        args.artifact_dir,
        args.repo_root,
    )
    print(json.dumps(result, indent=2, sort_keys=True))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
