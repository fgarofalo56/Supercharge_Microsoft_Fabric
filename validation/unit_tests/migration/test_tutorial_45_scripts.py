"""Tests for the Tutorial 45 companion scripts (SSAS, SSIS and SSRS).

No network, credentials or vendor SDK: live paths run against stand-ins.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[3]
TUTORIAL = ROOT / "docs" / "tutorials" / "45-onprem-ssas-ssis-ssrs"


def _load(path: Path, name: str):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


subs = _load(TUTORIAL / "04_export_ssrs_subscriptions.py", "tutorial45_ssrs")
ssis = _load(TUTORIAL / "03_ssis_to_pipeline.py", "tutorial45_ssis")
inventory = _load(TUTORIAL / "01_msbi_inventory.py", "tutorial45_inventory")
copy_job = _load(TUTORIAL / "02_create_copy_job.py", "tutorial45_copy_job")
pixel = _load(TUTORIAL / "04_rdl_pixel_compare.py", "tutorial45_pixel")
checker = _load(ROOT / "scripts" / "check_tutorial_commands.py", "tutorial45_checker")

cli = inventory.cli
GUID = "aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee"
SCRIPTS = {
    "01_msbi_inventory.py": inventory,
    "02_create_copy_job.py": copy_job,
    "03_ssis_to_pipeline.py": ssis,
    "04_rdl_pixel_compare.py": pixel,
    "04_export_ssrs_subscriptions.py": subs,
}
INVENTORY_FILES = [
    "ssas_inventory.csv",
    "ssis_inventory.csv",
    "ssrs_inventory.csv",
    "mdx_dax_translation_report.md",
    "complexity_scores.csv",
    "dependency_graph.json",
    "unsupported_features.md",
]


class StandInClient:
    def __init__(self):
        self.posts = []

    def post(self, url, body):
        self.posts.append((url, body))
        return {"id": GUID}


class Reply:
    def __init__(self, status=200, data=None, content=b"", headers=None):
        self.status_code = status
        self.content = content
        self.headers = headers or {}
        self._data = data

    def json(self):
        return self._data


class Session:
    """Answers by URL suffix. A list value is used up one reply at a time."""

    def __init__(self, replies):
        self.replies = replies
        self.calls = []

    def get(self, url, **_):
        self.calls.append(url)
        for suffix, reply in self.replies.items():
            if url.endswith(suffix):
                return reply.pop(0) if isinstance(reply, list) else reply
        return Reply(404)

    post = get


# --- README commands (AC3 and AC4) -------------------------------------------


def _readme_commands():
    return [
        command
        for command in checker.find_commands(TUTORIAL / "README.md")
        if command.kind == "run" and command.script in SCRIPTS
    ]


def _outputs(command) -> list[str]:
    if command.script == "01_msbi_inventory.py":
        if "wave-plan" in command.args:
            return ["assessment-output/migration-waves.md"]
        return [f"assessment-output/{name}" for name in INVENTORY_FILES]
    return {
        "02_create_copy_job.py": [
            "copy-job/copyjob-content.json",
            "copy-job/copyjob.request.json",
            "copy-job/schedule.request.json",
        ],
        "03_ssis_to_pipeline.py": [
            "fabric-pipelines/ssis_classification.csv",
            "fabric-pipelines/ssis_conversion_report.md",
            "fabric-pipelines/pl_LoadSales.pipeline-content.json",
            "fabric-pipelines/pl_LoadSales.request.json",
        ],
        "04_rdl_pixel_compare.py": ["pixel-diff-report.html"],
        "04_export_ssrs_subscriptions.py": ["ssrs-subscriptions.json"],
    }[command.script]


def test_every_script_has_a_readme_command():
    assert {c.script for c in _readme_commands()} == set(SCRIPTS)


@pytest.mark.parametrize(
    "command", _readme_commands(), ids=lambda c: f"{c.script}:{c.line}"
)
def test_readme_command_parses_and_runs_in_mock_mode(command, tmp_path, monkeypatch):
    module = SCRIPTS[command.script]
    module._build_parser().parse_args(list(command.args))
    monkeypatch.chdir(tmp_path)
    assert module.main([*command.args, "--mock-mode"]) == 0
    for name in _outputs(command):
        assert (tmp_path / name).stat().st_size > 0, name


@pytest.mark.parametrize("module", SCRIPTS.values())
def test_help_says_live_path_is_untested(module):
    assert (
        "has not been run against a real source" in module._build_parser().description
    )


@pytest.mark.parametrize("module", SCRIPTS.values())
def test_live_run_without_options_exits_1(module, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    assert module.main([]) == 1
    assert not list(tmp_path.iterdir())


# --- 01 inventory --------------------------------------------------------------


def test_mdx_translation_only_takes_simple_expressions():
    translate = inventory.translate_mdx
    assert translate("[Measures].[Sales] - [Measures].[Cost]") == "[Sales] - [Cost]"
    assert translate("IIF([Measures].[Sales] > 0, 1, 0)") == "IF([Sales] > 0, 1, 0)"
    assert translate("SUM([Date].[Calendar].Children, [Measures].[Sales])") is None
    assert translate("TOPCOUNT([Customer].[Name], 10)") is None
    assert translate("[Date].[Year]") is None
    assert translate("[Sales] * 1.5") == "[Sales] * 1.5"
    assert translate("1" * 5000 + "x") is None


def test_waves_keep_the_fixed_order_and_flag_couplings():
    artifacts = inventory.build_artifacts(inventory.mock_inventory())
    planned = inventory.plan(artifacts, 15)
    labels = list(dict.fromkeys(w.label for w in planned))
    assert labels == list(inventory.WAVE_LABELS)
    wave_of = {item: w.number for w in planned for item in w.items}
    report = "ssrs:/Finance/Monthly PnL"
    assert wave_of["ssas:FinanceCube"] < wave_of[report]
    assert artifacts[report]["depends_on"] == ["ssas:FinanceCube"]
    notes = [note for w in planned for note in w.notes]
    assert any("migrate the cube first" in note for note in notes)


def test_wave_plan_reads_back_the_inventory_files(tmp_path):
    data = inventory.mock_inventory()
    written = inventory.write_inventory(tmp_path, data)
    loaded = inventory.load_artifacts(str(tmp_path))
    assert loaded.keys() == written.keys()
    assert inventory.plan(loaded, 15) == inventory.plan(written, 15)


def test_read_ssas_stand_in():
    def query(database, sql):
        if "DBSCHEMA_CATALOGS" in sql:
            return [{"CATALOG_NAME": "Tab"}, {"CATALOG_NAME": "Cube"}]
        view = sql.rsplit(".", 1)[1]
        if database == "Cube" and view.startswith("TMSCHEMA"):
            raise cli.CliError("no such view")
        return {
            "TMSCHEMA_TABLES": [{"ID": 1, "Name": "Fact"}],
            "TMSCHEMA_DATA_SOURCES": [
                {"ConnectionString": "Server=s;Initial Catalog=Sales;Password=p"}
            ],
            "MDSCHEMA_MEASURES": [
                {"CUBE_NAME": "C", "MEASURE_NAME": "M", "EXPRESSION": "1"}
            ],
        }.get(view, [])

    rows, mdx = inventory.read_ssas(query)
    assert [r["mode"] for r in rows if r["object_type"] == "measure"] == [
        "Multidimensional"
    ]
    assert [r["name"] for r in rows if r["object_type"] == "data source"] == ["Sales"]
    assert mdx[0]["expression"] == "1"
    assert "Password" not in json.dumps(rows)


def test_read_ssis_stand_in():
    results = [
        [("ETL", "Sales", 7, "Load.dtsx")],
        [
            (7, 20, "Sales", "CM.src.InitialCatalog", "SalesDb"),
            (7, 30, "Other.dtsx", "Batch", "1"),
        ],
        [(7, "Prod")],
        [("ETL", "Sales", "Load.dtsx", "2026-12-01")],
    ]
    cursor = SimpleNamespace(execute=lambda sql: None, fetchall=lambda: results.pop(0))
    (row,) = inventory.read_ssis(cursor)
    assert row["parameters"] == 1
    assert row["source_databases"] == "SalesDb"
    assert (row["environments"], row["last_execution"]) == ("Prod", "2026-12-01")


def test_live_inventory_with_stand_in_drivers(tmp_path, monkeypatch):
    class Cursor:
        description = [SimpleNamespace(name="CATALOG_NAME")]

        def __enter__(self):
            return self

        def __exit__(self, *_):
            return False

        def execute(self, sql):
            return self

        def fetchall(self):
            return []

        def cursor(self):
            return self

        def close(self):
            pass

    rdl = b"<Report><CodeModules/></Report>"
    session = Session(
        {
            "/Reports": Reply(
                data={"value": [{"Id": GUID, "Path": "/r", "Name": "r"}]}
            ),
            "/DataSources": Reply(
                data={
                    "value": [
                        {"DataSourceType": "SQL", "ConnectionString": "Database=Sales"}
                    ]
                }
            ),
            "/$value": Reply(content=rdl),
            "/DataSets": Reply(data={"value": []}),
            "/Subscriptions": Reply(data={"value": []}),
        }
    )
    monkeypatch.setitem(
        sys.modules, "pyadomd", SimpleNamespace(Pyadomd=lambda _: Cursor())
    )
    monkeypatch.setitem(
        sys.modules, "pyodbc", SimpleNamespace(connect=lambda _: Cursor())
    )
    monkeypatch.setattr(subs, "ntlm_session", lambda *_: session)
    args = ["--ssas-server", "tcp://as01", "--ssis-server", "sql01"]
    args += ["--ssrs-url", "http://rs/reports", "--ssrs-user", "u"]
    assert inventory.main([*args, "--output-dir", str(tmp_path)]) == 0
    report = (tmp_path / "ssrs_inventory.csv").read_text("utf-8")
    assert "Sales" in report and "custom assembly" in report
    assert "/r: custom assembly" in (tmp_path / "unsupported_features.md").read_text(
        "utf-8"
    )


@pytest.mark.parametrize("server", ["a;Database=x", "", "a b"])
def test_server_names_are_validated(server):
    with pytest.raises(cli.CliError):
        inventory.check_server(server, "--ssas-server")


# --- 02 copy job ---------------------------------------------------------------


def test_copy_job_definition_and_schedule():
    tables = copy_job.split_tables("Customer, Sales.Order")
    assert tables == [("dbo", "Customer"), ("Sales", "Order")]
    content = copy_job.copy_job_content("Sales", tables, GUID, GUID, GUID)
    assert content["properties"]["jobMode"] == "CDC"
    assert len(content["activities"]) == 2
    schedule = copy_job.schedule_body(datetime(2027, 1, 1))["configuration"]
    assert (schedule["type"], schedule["interval"]) == ("Cron", 60)


def test_copy_job_is_sent_only_with_apply(tmp_path):
    client = StandInClient()
    args = (GUID, "cj", {}, datetime(2027, 1, 1), tmp_path)
    copy_job.create_copy_job(*args, client=client)
    assert client.posts == []
    copy_job.create_copy_job(*args, apply=True, client=client)
    assert [url.split("/workspaces/")[1] for url, _ in client.posts] == [
        f"{GUID}/copyJobs",
        f"{GUID}/items/{GUID}/jobs/Execute/schedules",
    ]


def test_copy_job_rejects_bad_ids_and_mock_apply(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    live = ["--source-server", "s", "--source-database", "d", "--tables", "t"]
    live += ["--target-warehouse", "../x", "--workspace-id", GUID]
    assert copy_job.main([*live, "--source-connection-id", GUID]) == 1
    assert copy_job.main(["--mock-mode", "--apply"]) == 1
    assert not list(tmp_path.iterdir())


# --- 03 SSIS -------------------------------------------------------------------

_NS = 'xmlns:DTS="www.microsoft.com/SqlServer/Dts"'


def _task(name, kind="Microsoft.ExecuteSQLTask", inner="", extra=""):
    return (
        f'<DTS:Executable DTS:refId="{name}" DTS:ObjectName="{name}" '
        f'DTS:ExecutableType="{kind}" {extra}>{inner}</DTS:Executable>'
    )


def _link(source, target, extra=""):
    return f'<DTS:PrecedenceConstraint DTS:From="{source}" DTS:To="{target}" {extra}/>'


def _body(tasks, links=""):
    return (
        f"<DTS:Executables>{tasks}</DTS:Executables>"
        f"<DTS:PrecedenceConstraints>{links}</DTS:PrecedenceConstraints>"
    )


def _dtsx(tasks, links=""):
    xml = f"<DTS:Executable {_NS}>{_body(tasks, links)}</DTS:Executable>"
    return ssis.convert_package(xml.encode(), "p")


def _named(package):
    return {a["name"]: a for a in package.activities}


def test_ratings_of_the_sample_packages():
    ratings = {
        name: ssis.convert_package(data, name).rating
        for name, data in ssis.mock_packages().items()
    }
    assert ratings == {
        "LoadCustomers": "Green",
        "LoadSales": "Yellow",
        "ExportToVendor": "Red",
    }


def test_red_package_gets_no_pipeline(tmp_path):
    packages = [
        ssis.convert_package(data, name) for name, data in ssis.mock_packages().items()
    ]
    ssis.write_pipelines(packages, tmp_path, GUID)
    assert not (tmp_path / "pl_ExportToVendor.request.json").exists()
    assert "Upload: task Contoso" in (tmp_path / "ssis_conversion_report.md").read_text(
        "utf-8"
    )


def test_pipelines_are_sent_only_with_apply(tmp_path):
    client = StandInClient()
    package = _dtsx(_task("a"))
    ssis.write_pipelines([package], tmp_path, GUID, client=client)
    assert client.posts == []
    ssis.write_pipelines([package], tmp_path, GUID, apply=True, client=client)
    assert client.posts[0][0].endswith(f"workspaces/{GUID}/dataPipelines")


def test_constraints_containers_and_unmapped_tasks():
    sequence = _task("seq", "STOCK:SEQUENCE", _body(_task("b") + _task("c")))
    package = _dtsx(
        _task("a") + sequence + _task("d", "Microsoft.XMLTask"),
        _link("a", "seq") + _link("seq", "d", 'DTS:Value="2"'),
    )
    activities = _named(package)
    assert set(activities) == {"a", "b", "c", "d"}
    after_a = [{"activity": "a", "dependencyConditions": ["Succeeded"]}]
    assert activities["b"]["dependsOn"] == activities["c"]["dependsOn"] == after_a
    assert [x["activity"] for x in activities["d"]["dependsOn"]] == ["b", "c"]
    assert activities["d"]["state"] == "InActive"
    assert package.rating == "Yellow"
    assert any("XMLTask has no mapping" in line for line in package.review)


@pytest.mark.parametrize(
    "extra",
    ['DTS:EvalOp="1" DTS:Expression="@x > 1"', 'DTS:LogicalAnd="False"'],
)
def test_conditions_a_pipeline_cannot_express_block_the_task(extra):
    package = _dtsx(_task("a") + _task("b"), _link("a", "b", extra))
    assert package.rating == "Yellow"
    assert _named(package)["b"]["onInactiveMarkAs"] == "Failed"


def test_data_flow_components():
    def flow(class_id):
        component = f'<component name="c" componentClassID="{class_id}"/>'
        return _dtsx(_task("flow", "Microsoft.Pipeline", component)).rating

    assert flow("Microsoft.OLEDBSource") == "Yellow"
    assert flow("Vendor.Fuzzy") == "Red"


@pytest.mark.parametrize("encoding", ["utf-8", "utf-16"])
def test_doctype_is_refused(encoding):
    xml = f'<?xml version="1.0" encoding="{encoding}"?><!DOCTYPE a []><a/>'
    with pytest.raises(cli.CliError, match="DOCTYPE"):
        ssis.parse_xml(xml.encode(encoding), "bad.dtsx")


def test_live_folder_read(tmp_path):
    source = tmp_path / "in"
    source.mkdir()
    (source / "one.dtsx").write_bytes(ssis.mock_packages()["LoadCustomers"])
    args = ["--source-folder", str(source), "--target-workspace", GUID]
    assert ssis.main([*args, "--output-dir", str(tmp_path / "out")]) == 0
    assert (tmp_path / "out" / "pl_one.request.json").exists()


# --- 04 pixel compare ------------------------------------------------------------


def _page(changed, width=10, height=10):
    pixels = bytearray(width * height)
    pixels[:changed] = b"\x01" * changed
    return pixel.Page(width, height, 1, bytes(pixels))


def test_one_percent_passes_and_more_fails():
    assert pixel.page_difference(_page(0), _page(1)) == 1.0
    assert pixel.passes(1.0)
    assert not pixel.passes(pixel.page_difference(_page(0), _page(2)))
    assert pixel.page_difference(_page(0), _page(0, width=20)) == 50.0
    assert pixel.compare_reports([_page(0)], [_page(0), _page(0)])[0] == 100.0


def test_failing_report_exits_3(tmp_path, monkeypatch):
    monkeypatch.setattr(
        pixel, "mock_renders", lambda: [("<r>", [_page(0)], [_page(50)])]
    )
    output = tmp_path / "diff.html"
    assert pixel.main(["--mock-mode", "--output", str(output)]) == 3
    assert "&lt;r&gt;" in output.read_text("utf-8")


def test_live_compare_with_stand_ins(tmp_path, monkeypatch):
    class Bitmap:
        width, height, n_channels, stride = 2, 1, 1, 3
        buffer = b"ab\x00"

    class Document(list):
        def __init__(self, _):
            super().__init__([SimpleNamespace(render=lambda scale: Bitmap())])

    source = Session({"rs:Format=PDF": Reply(content=b"%PDF-1")})
    target = Session(
        {
            "/ExportTo": Reply(202, data={"id": "e1"}),
            "/exports/e1": [
                Reply(202, data={"status": "Running"}, headers={"Retry-After": "1"}),
                Reply(data={"status": "Succeeded"}),
            ],
            "/file": Reply(content=b"%PDF-2"),
        }
    )
    target.headers = {}
    monkeypatch.setitem(sys.modules, "pypdfium2", SimpleNamespace(PdfDocument=Document))
    monkeypatch.setitem(
        sys.modules, "requests", SimpleNamespace(Session=lambda: target)
    )
    monkeypatch.setattr(subs, "ntlm_session", lambda *_: source)
    monkeypatch.setattr(pixel.fabric, "get_token", lambda _: "t")
    monkeypatch.setattr(pixel.fabric_pdf, "__defaults__", (lambda _: None,))
    listing = tmp_path / "reports.csv"
    listing.write_text(f"report_path,target_report_id\n/A b,{GUID}\n", "utf-8")
    args = ["--source-ssrs", "http://rs/reportserver", "--ssrs-user", "u"]
    args += ["--target-fabric-workspace", GUID, "--report-list", str(listing)]
    assert pixel.main([*args, "--output", str(tmp_path / "d.html")]) == 0
    assert "/A%20b&rs:Command=Render" in source.calls[0]
    assert pixel.rasterise(b"x")[0].pixels == b"ab"


# --- 04 subscriptions ------------------------------------------------------------


def test_manifest_marks_data_driven_and_drops_passwords():
    sub = dict(subs.MOCK_SUBSCRIPTIONS[0])
    sub["ExtensionSettings"] = {
        "ParameterValues": [
            {"Name": "PATH", "Value": "\\\\share"},
            {"Name": "PASSWORD", "Value": "hunter2"},
        ]
    }
    manifest = subs.build_manifest([sub, subs.MOCK_SUBSCRIPTIONS[1]])
    assert manifest["data_driven_count"] == 1
    assert "hunter2" not in json.dumps(manifest)
    assert manifest["subscriptions"][1]["action"].startswith("Data-driven")


def test_live_export_follows_pages(tmp_path, monkeypatch):
    next_link = "http://rs/reports/api/v2.0/Subscriptions?$skip=1"
    session = Session(
        {
            "/Subscriptions": Reply(
                data={"value": [{"Report": "/a"}], "@odata.nextLink": next_link}
            ),
            "$skip=1": Reply(data={"value": [{"Report": "/b"}]}),
        }
    )
    monkeypatch.setattr(subs, "ntlm_session", lambda *_: session)
    output = tmp_path / "s.json"
    args = ["--ssrs-url", "http://rs/reports", "--ssrs-user", "u"]
    assert subs.main([*args, "--output", str(output)]) == 0
    assert json.loads(output.read_text("utf-8"))["subscription_count"] == 2


@pytest.mark.parametrize(
    "url", ["http://rs/reportserver", "file:///x", "http://u:p@rs/reports"]
)
def test_portal_url_is_validated(url):
    with pytest.raises(cli.CliError):
        subs.portal_url(url)


def test_password_comes_from_the_environment(monkeypatch):
    monkeypatch.delenv("SSRS_PASSWORD", raising=False)
    with pytest.raises(cli.CliError, match="SSRS_PASSWORD"):
        subs.ntlm_session("u", "SSRS_PASSWORD")
