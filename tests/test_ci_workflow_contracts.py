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
        "3.11",
        "3.13",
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


def test_docs_link_checks_are_blocking() -> None:
    workflow = load_workflow("docs.yml")
    steps = workflow["jobs"]["build"]["steps"]
    internal = next(s for s in steps if s.get("name") == "Validate internal links")
    assert internal["run"].strip() == "python scripts/check_internal_links.py docs"
    first, recheck = (
        s for s in steps if s.get("uses", "").startswith("lycheeverse/lychee-action@")
    )
    # The first lychee pass may fail on a one-off server error; the re-check
    # runs whenever it fails and is the blocking step.
    assert first["id"] == "lychee"
    assert first["continue-on-error"] is True
    assert recheck["if"] == "steps.lychee.outcome == 'failure'"
    for step in (internal, recheck):
        assert "continue-on-error" not in step
    for step in (first, recheck):
        assert step["with"]["fail"] is True
        assert "--config lychee.toml" in step["with"]["args"]
        assert "--cache" in step["with"]["args"]
    assert first["with"]["args"] == recheck["with"]["args"]
    assert (ROOT / "lychee.toml").is_file()
    # PRs run the checks but never deploy or upload a Pages artifact.
    assert "pull_request" in workflow["on"]
    assert workflow["jobs"]["deploy"]["if"] == "github.event_name != 'pull_request'"
    assert "pages" not in workflow.get("permissions", {})


def test_deploy_demo_hub_workflow_shape() -> None:
    workflow = load_workflow("deploy-demo-hub.yml")
    assert list(workflow["on"]) == ["workflow_dispatch"]
    assert workflow["permissions"]["id-token"] == "write"
    assert workflow["concurrency"]["group"]
    job = workflow["jobs"]["deploy"]
    assert job["environment"] == "demo-hub"
    steps = job["steps"]
    login = next(s for s in steps if s.get("uses", "").startswith("azure/login@"))
    assert login["uses"] == "azure/login@v3"
    assert login["with"]["allow-no-subscriptions"] is True
    uploads = [
        s for s in steps if s.get("uses", "").startswith("actions/upload-artifact@")
    ]
    assert uploads, "fallback artifact upload step is missing"
    for upload in uploads:
        assert upload["with"]["retention-days"] == 1
        assert "known-limitation" in upload["if"]
    for step in steps:
        assert "${{ inputs." not in step.get("run", ""), step.get("name")
        assert "${{ secrets." not in step.get("run", ""), step.get("name")
    # Dispatch inputs and step env values are printed in (public) run logs, so the
    # capacity id must come from a masked environment secret, never an input.
    inputs = workflow["on"]["workflow_dispatch"]["inputs"]
    assert "capacity_id" not in inputs
    deploy = next(s for s in steps if s.get("id") == "deploy")
    assert deploy["env"]["CAPACITY_ID"] == "${{ secrets.FABRIC_CAPACITY_ID }}"
    for step in steps:
        for key, value in (step.get("env") or {}).items():
            if "${{ inputs." in str(value):
                assert key in {"PREFIX", "PROFILE", "WITH_OPENFDA", "PUBLISH_HUB"}, key


def test_demo_hub_ci_workflow_shape() -> None:
    workflow = load_workflow("demo-hub-ci.yml")
    assert workflow["permissions"] == {"contents": "read"}
    for trigger in ("pull_request", "push"):
        assert "demo-hub/**" in workflow["on"][trigger]["paths"]
    job = workflow["jobs"]["hub"]
    assert job["defaults"]["run"]["working-directory"] == "demo-hub"
    steps = job["steps"]
    node = next(s for s in steps if s.get("uses", "").startswith("actions/setup-node@"))
    assert str(node["with"]["node-version"]) == "22"
    assert node["with"]["cache-dependency-path"] == "demo-hub/package-lock.json"
    runs = [s.get("run", "") for s in steps]
    for cmd in ("npm ci", "npm run lint", "npm test", "npm run build"):
        assert cmd in runs


def test_demo_deploy_tests_run_in_ci() -> None:
    steps = load_workflow("run-tests.yml")["jobs"]["changes"]["steps"]
    step = next(
        s
        for s in steps
        if s.get("name") == "Validate repository paths and README sample"
    )
    assert "python -m pytest tests/test_demo_deploy_*.py --noconftest -q" in step["run"]


def test_mypy_covers_demo_deploy() -> None:
    steps = load_workflow("run-tests.yml")["jobs"]["lint-and-typecheck"]["steps"]
    step = next(s for s in steps if s.get("name") == "Run mypy on demo_deploy")
    assert "scripts/demo_deploy/" in step["run"]
    for flag in (
        "--python-version 3.11",
        "--ignore-missing-imports",
        "--namespace-packages",
        "--explicit-package-bases",
    ):
        assert flag in step["run"]
    assert "continue-on-error" not in step
    assert "|| true" not in step["run"]


def test_python_filter_covers_demo_deploy() -> None:
    steps = load_workflow("run-tests.yml")["jobs"]["changes"]["steps"]
    step = next(s for s in steps if s.get("id") == "filter")
    python_paths = yaml.safe_load(step["with"]["filters"])["python"]
    assert "scripts/demo_deploy/**" in python_paths
    assert "tests/test_demo_deploy_*.py" in python_paths
