"""GCC High parameterization contracts (issue #178): cloud-derived endpoints."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
MODULES = ROOT / "infra" / "modules"
NOTEBOOKS = ROOT / "notebooks"
ENDPOINT_NOTEBOOKS = [
    "hitchhikers-guide/01_guide_connectivity.py",
    "hitchhikers-guide/03_guide_security_identity.py",
    "hitchhikers-guide/04_guide_admin_governance.py",
    "hitchhikers-guide/05_guide_automation_utilities.py",
    "hitchhikers-guide/06_guide_troubleshooting.py",
    "bronze/19_variable_library_demo.py",
]
CELL_START = '\nCLOUD = "commercial"'
CELL_END = "# COMMAND ----------"


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def test_no_hardcoded_commercial_private_dns_zones_outside_the_map() -> None:
    """Only common/cloud-endpoints.bicep may spell a commercial privatelink zone."""
    offenders = []
    pattern = re.compile(r"'privatelink\.[a-z.]+'")
    for path in MODULES.rglob("*.bicep"):
        if path.name == "cloud-endpoints.bicep":
            continue
        for line in _read(path).splitlines():
            if line.lstrip().startswith("//"):
                continue
            if pattern.search(line) and "dnsZoneNames" not in line:
                offenders.append(f"{path.relative_to(ROOT)}: {line.strip()}")
    assert not offenders, offenders


def test_zone_map_covers_commercial_and_us_government() -> None:
    text = _read(MODULES / "common" / "cloud-endpoints.bicep")
    assert "AzureCloud: {" in text
    assert "AzureUSGovernment: {" in text
    commercial, gov = text.split("AzureUSGovernment: {", 1)
    # Learn lists the commercial Kusto zone per region: privatelink.{regionName}.kusto.windows.net.
    assert "kusto: 'privatelink.{0}.kusto.windows.net'" in commercial
    # Kusto is undocumented for US Government and must stay empty, not guessed.
    assert "kusto: ''" in gov


def test_eventhouse_fills_the_kusto_zone_region_from_its_location() -> None:
    text = _read(MODULES / "fabric" / "fabric-eventhouse.bicep")
    assert "var kustoRegionName = toLower(replace(location, ' ', ''))" in text
    assert "format(privateDnsZones[environment().name].kusto, kustoRegionName)" in text


def test_gcc_high_example_uses_placeholders_and_us_gov_region() -> None:
    text = _read(ROOT / "infra" / "environments" / "gcchigh" / "gcchigh.bicepparam")
    assert "param location = 'usgovvirginia'" in text
    assert "param cloudProfile = 'GccHigh'" in text
    assert not re.search(
        r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", text
    )


def _config_cell(name: str) -> str:
    text = _read(NOTEBOOKS / name)
    start = text.index(CELL_START)
    return text[start : text.index(CELL_END, start)]


@pytest.mark.parametrize("name", ENDPOINT_NOTEBOOKS)
def test_notebook_cloud_cell_is_commercial_by_default(name: str) -> None:
    scope: dict = {}
    exec(_config_cell(name), scope)
    assert scope["CLOUD"] == "commercial"
    assert scope["ep"]("fabric_api") == "https://api.fabric.microsoft.com"
    assert scope["ep"]("pbi_audience") == "https://analysis.windows.net/powerbi/api"
    assert scope["ep"]("login") == "https://login.microsoftonline.com"
    # No raw commercial host is left in the notebook outside the config cell.
    body = _read(NOTEBOOKS / name).replace(_config_cell(name), "")
    assert not re.search(
        r"https://(api\.fabric\.microsoft\.com|login\.microsoftonline\.com)",
        body.replace("# MAGIC", ""),
    )


def test_notebook_cloud_cells_are_identical() -> None:
    cells = {_config_cell(n) for n in ENDPOINT_NOTEBOOKS}
    assert len(cells) == 1


def test_gcc_high_selects_documented_hosts_and_refuses_to_guess() -> None:
    scope: dict = {}
    exec(_config_cell(ENDPOINT_NOTEBOOKS[0]), scope)
    scope["CLOUD"] = "gcc-high"
    assert scope["ep"]("fabric_api") == "https://highapi.fabric.microsoft.us"
    assert scope["ep"]("pbi_api") == "https://api.high.powerbigov.us"
    assert scope["ep"]("login") == "https://login.microsoftonline.us"
    assert (
        scope["ep"]("pbi_audience")
        == "https://high.analysis.usgovcloudapi.net/powerbi/api"
    )
    assert scope["ep"]("onelake") == "onelake.dfs.fabric.microsoft.us"
    for undocumented in ("fabric_audience", "pbi_xmla"):
        with pytest.raises(ValueError):
            scope["ep"](undocumented)
    scope["ENDPOINT_OVERRIDES"] = {"fabric_audience": "https://example.invalid"}
    assert scope["ep"]("fabric_audience") == "https://example.invalid"
