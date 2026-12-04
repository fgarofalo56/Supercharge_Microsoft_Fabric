"""Regression checks for CI efficiency without dropping required lanes."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_workflow(name: str) -> dict:
    workflow = yaml.safe_load(
        (ROOT / ".github/workflows" / name).read_text(encoding="utf-8")
    )
    # PyYAML uses YAML 1.1, which interprets GitHub's unquoted on key as True.
    if True in workflow:
        workflow["on"] = workflow.pop(True)
    return workflow


def test_ci_gate_covers_all_validation_jobs() -> None:
    workflow = load_workflow("run-tests.yml")
    jobs = workflow["jobs"]
    assert set(jobs["ci-gate"]["needs"]) == set(jobs) - {"ci-gate", "test-summary"}
    assert jobs["ci-gate"]["if"] == "always()"
    assert workflow["on"]["pull_request"] is None
    assert jobs["unit-tests"]["strategy"]["matrix"]["python-version"] == [
        "3.10",
        "3.11",
    ]


def test_ci_installs_only_job_specific_development_tools() -> None:
    jobs = load_workflow("run-tests.yml")["jobs"]
    for job in jobs.values():
        for step in job.get("steps", []):
            assert "requirements-dev.txt" not in step.get("run", "")
    lint = jobs["lint-and-typecheck"]["steps"]
    install = next(
        step["run"] for step in lint if step.get("name") == "Install dependencies"
    )
    assert "ruff>=" in install and "mypy>=" in install
    assert "pandas-stubs>=" in install and "types-python-dateutil>=" in install


def test_security_scan_retains_blocking_medium_threshold() -> None:
    steps = load_workflow("run-tests.yml")["jobs"]["security-scan"]["steps"]
    bandit = next(
        step for step in steps if step.get("name") == "Run bandit security linter"
    )
    assert bandit["run"].count("python -m bandit") == 1
    assert "--severity-level medium" in bandit["run"]
    assert "--output bandit-report.json" in bandit["run"]
    assert "continue-on-error" not in bandit
    assert any("python -m pip_audit --strict" in step.get("run", "") for step in steps)


def test_cancellation_is_limited_to_superseded_pr_runs() -> None:
    concurrency = load_workflow("run-tests.yml")["concurrency"]
    assert (
        concurrency["cancel-in-progress"]
        == "${{ github.event_name == 'pull_request' }}"
    )
    assert "github.event_name" in concurrency["group"]
    assert "github.event.pull_request.number || github.ref" in concurrency["group"]


def test_docs_keep_link_checking_without_unused_package() -> None:
    steps = load_workflow("docs.yml")["jobs"]["build"]["steps"]
    assert not any("pip install linkchecker" in step.get("run", "") for step in steps)
    assert any(
        step.get("uses", "").startswith("lycheeverse/lychee-action@") for step in steps
    )
    assert any("mkdocs build" in step.get("run", "") for step in steps)
