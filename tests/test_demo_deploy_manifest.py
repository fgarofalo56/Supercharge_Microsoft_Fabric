"""manifest.py: schema validation."""

import copy
from pathlib import Path

import pytest

from scripts.demo_deploy import manifest
from scripts.demo_deploy.manifest import MAX_FACT_ROWS, ManifestError, parse

CASINO = Path(manifest.USECASES_DIR) / "casino.yaml"


def _raw() -> dict:
    import yaml

    return yaml.safe_load(CASINO.read_text(encoding="utf-8"))


def test_casino_loads() -> None:
    uc = manifest.load(CASINO)
    assert uc.id == "casino"
    assert uc.workspace_name == "UC - Casino Floor Analytics"
    assert set(uc.notebooks) == {"bronze", "silver", "gold"}
    assert len(uc.fewshots) >= 3


def test_casino_notebooks_exist() -> None:
    uc = manifest.load(CASINO)
    for paths in uc.notebooks.values():
        for p in paths:
            assert (manifest.REPO_ROOT / p).exists(), p


def test_list_ids_excludes_schema() -> None:
    ids = manifest.list_ids()
    assert "casino" in ids
    assert "_schema" not in ids


def test_record_counts_within_cap() -> None:
    assert MAX_FACT_ROWS == 10_000_000
    data = _raw()
    data["generators"][0]["records"] = MAX_FACT_ROWS
    parse(data)  # at the cap is fine
    data["generators"][0]["records"] = MAX_FACT_ROWS + 1
    with pytest.raises(ManifestError, match="MAX_FACT_ROWS"):
        parse(data)


@pytest.mark.parametrize(
    "mutate, match",
    [
        (lambda d: d.pop("id"), "id"),
        (lambda d: d["notebooks"].pop("gold"), "notebooks.gold"),
        (lambda d: d["uploads"][0].update(target="output/x"), "Files/"),
        (lambda d: d["measures"][0].update(table="nope"), "gold_tables"),
        (lambda d: d["agent"].update(fewshots=d["agent"]["fewshots"][:2]), "fewshots"),
        (lambda d: d.pop("dax_smoke"), "dax_smoke"),
    ],
)
def test_invalid_manifests_rejected(mutate, match) -> None:  # type: ignore[no-untyped-def]
    data = copy.deepcopy(_raw())
    mutate(data)
    with pytest.raises(ManifestError, match=match):
        parse(data)


def test_unknown_use_case() -> None:
    with pytest.raises(ManifestError):
        manifest.load_by_id("does-not-exist")


def test_workspace_override_and_default() -> None:
    data = _raw()
    assert parse(data).workspace_name == "UC - Casino Floor Analytics"
    data["workspace"] = "Demo - Custom Name"
    assert parse(data).workspace_name == "Demo - Custom Name"


DEMO_PACK = {
    "program-command-center": "Demo - Program Command Center",
    "pbi-usage-adoption": "Demo - Power BI Usage & Adoption",
    "veteran-access-explorer": "Demo - Veteran Access Explorer",
}


@pytest.mark.parametrize("uc_id, workspace", sorted(DEMO_PACK.items()))
def test_demo_pack_manifests(uc_id: str, workspace: str) -> None:
    uc = manifest.load_by_id(uc_id)
    assert uc.workspace_name == workspace
    assert len(uc.fewshots) >= 4  # PRP requires 4 (agent.MIN_FEWSHOTS is 3)
    assert uc.visual is not None
    assert uc.measures and uc.relationships and uc.dax_smoke
    for paths in uc.notebooks.values():
        for p in paths:
            assert (manifest.REPO_ROOT / p).exists(), p


def test_demo_pack_agent_content() -> None:
    cc = manifest.load_by_id("program-command-center")
    assert "Which programs are over budget?" in [f.question for f in cc.fewshots]
    va = manifest.load_by_id("veteran-access-explorer")
    assert "synthetic" in va.agent_instructions.lower()


# ------------------------------------------------------------------ governance
def _gov(block: object) -> dict:
    raw = _raw()
    raw["governance"] = block
    return raw


def test_governance_block_parses() -> None:
    gold = _raw()["gold_tables"]
    uc = parse(
        _gov(
            {
                "public_shareable": False,
                "tags": ["a", "b"],
                "label": "General/Anyone",
                "endorsement": "Promoted",
                "restricted_tables": ["person_level"],
                "restricted_columns": {gold[0]: ["x"]},
                "roles": [
                    {
                        "name": "Analysts",
                        "tables": [gold[0]],
                        "hidden_columns": {gold[0]: ["x"]},
                    }
                ],
            }
        )
    )
    assert uc.governance is not None
    assert uc.governance.endorsement == "promoted"
    assert uc.governance.roles[0].name == "Analysts"
    assert parse(_raw()).governance is None


@pytest.mark.parametrize(
    "block, match",
    [
        ({"surprise": 1}, "unknown keys"),
        ("not a mapping", "must be a mapping"),
        ({"tags": [f"t{i}" for i in range(11)]}, "limit of 10"),
        ({"tags": ["x" * 41]}, "limit 40"),
        ({"tags": "a"}, "list of non-empty strings"),
        ({"public_shareable": "yes"}, "true or false"),
        ({"endorsement": "gold"}, "endorsement must be one of"),
        ({"roles": [{"name": "bad name", "tables": ["t"]}]}, "must match"),
        ({"roles": [{"name": "R", "tables": ["t"], "extra": 1}]}, "unknown keys"),
        ({"restricted_columns": {"t": []}}, "column list is empty"),
    ],
)
def test_governance_block_rejected(block: object, match: str) -> None:
    with pytest.raises(ManifestError, match=match):
        parse(_gov(block))


def test_public_shareable_with_restricted_model_table_rejected() -> None:
    table = _raw()["gold_tables"][0]
    for restricted in (
        {"restricted_tables": [table]},
        {"restricted_columns": {table: ["c"]}},
        {"roles": [{"name": "R", "tables": [table], "hidden_columns": {table: ["c"]}}]},
    ):
        with pytest.raises(ManifestError, match="public_shareable is true"):
            parse(_gov({"public_shareable": True, **restricted}))
    # a lakehouse-only restricted table (not in the model) is fine
    parse(_gov({"public_shareable": True, "restricted_tables": ["person_level_only"]}))


def test_hub_key_is_a_strict_bool() -> None:
    raw = _raw()
    raw["hub"] = False
    assert parse(raw).hub is False
    assert parse(_raw()).hub is True
    raw["hub"] = "no"
    with pytest.raises(ManifestError, match="hub must be true or false"):
        parse(raw)


def test_history_days_parses_per_use_case_and_generator() -> None:
    raw = _raw()
    assert parse(copy.deepcopy(raw), "t").history_days is None
    raw["history_days"] = 365
    raw["generators"][0]["history_days"] = 90
    uc = parse(raw, "t")
    assert uc.history_days == 365
    assert uc.generators[0].history_days == 90
    assert uc.generators[1].history_days is None


@pytest.mark.parametrize("bad", [0, -5, "30", 1.5, True])
def test_history_days_rejected(bad: object) -> None:
    raw = _raw()
    raw["history_days"] = bad
    with pytest.raises(ManifestError, match="history_days"):
        parse(raw, "t")
    raw = _raw()
    raw["generators"][0]["history_days"] = bad
    with pytest.raises(ManifestError, match="history_days"):
        parse(raw, "t")
