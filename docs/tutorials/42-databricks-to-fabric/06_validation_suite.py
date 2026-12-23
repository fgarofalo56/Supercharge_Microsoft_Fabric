"""Tutorial 42: compare tables and model predictions between Databricks and Fabric."""

from __future__ import annotations

import importlib.util
import math
import os
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, validation

if TYPE_CHECKING:
    from collections.abc import Callable

REGRESSION_TOLERANCE = 1e-6
MODEL_TYPES = ("classification", "regression")


def _databricks():
    """``01_assessment.py`` next to this file holds the Databricks access code."""
    if "t42_assessment" not in sys.modules:
        path = Path(__file__).with_name("01_assessment.py")
        spec = importlib.util.spec_from_file_location("t42_assessment", path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = module
        spec.loader.exec_module(module)
    return sys.modules["t42_assessment"]


class _SqlConnection:
    """Just enough DB-API over the statement API for ``validation.DbApiReader``."""

    def __init__(self, query: Callable[[str], list[dict[str, Any]]]) -> None:
        self._query = query

    def cursor(self):
        return _Cursor(self._query)


class _Cursor:
    def __init__(self, query: Callable[[str], list[dict[str, Any]]]) -> None:
        self._query = query
        self._rows: list[tuple] = []
        self.description: list[tuple[str]] = []

    def execute(self, sql: str) -> None:
        rows = self._query(sql)
        self.description = [(name,) for name in (rows[0] if rows else {})]
        self._rows = [tuple(row.values()) for row in rows]

    def fetchall(self) -> list[tuple]:
        return self._rows

    def close(self) -> None:
        pass


def compare_predictions(
    source: list[Any], target: list[Any], model_type: str
) -> tuple[bool, str]:
    """Exact match for classification, absolute 1e-6 for regression."""
    if len(source) != len(target) or not source:
        return False, f"{len(source)} source and {len(target)} target predictions"
    if model_type == "regression":
        bad = sum(
            not math.isclose(a, b, rel_tol=0.0, abs_tol=REGRESSION_TOLERANCE)
            for a, b in zip(source, target, strict=True)
        )
    else:
        bad = sum(a != b for a, b in zip(source, target, strict=True))
    return bad == 0, f"{bad} of {len(source)} predictions differ ({model_type})"


def load_models(path: str | Path) -> list[dict[str, str]]:
    try:
        data = yaml.safe_load(Path(path).read_text(encoding="utf-8-sig"))
    except yaml.YAMLError as exc:
        raise cli.CliError(f"{path} is not valid YAML: {exc}") from exc
    models = data.get("models") if isinstance(data, dict) else None
    required = {"name", "type", "source_uri", "target_uri", "holdout"}
    if not isinstance(models, list) or not all(
        isinstance(m, dict) and required <= set(m) for m in models
    ):
        raise cli.CliError(
            f"{path} needs a 'models' list, each with {', '.join(sorted(required))}."
        )
    if any(m["type"] not in MODEL_TYPES for m in models):
        raise cli.CliError("Model type is 'classification' or 'regression'.")
    return models


def mlflow_predictions(model: dict[str, str]) -> tuple[list, list]:
    """Score the hold-out file with both models."""
    mlflow = cli.require_module("mlflow", "mlflow")
    pyfunc = cli.require_module("mlflow.pyfunc", "mlflow")
    pandas = cli.require_module("pandas", "pandas")
    holdout = pandas.read_csv(model["holdout"])
    results = []
    for side, default in (("source", "databricks"), ("target", "")):
        uri = model.get(f"{side}_tracking_uri", default)
        if uri:
            mlflow.set_tracking_uri(uri)
            mlflow.set_registry_uri(model.get(f"{side}_registry_uri", uri))
        else:
            raise cli.CliError("Each model needs target_tracking_uri.")
        loaded = pyfunc.load_model(model[f"{side}_uri"])
        results.append(list(loaded.predict(holdout).tolist()))
    return results[0], results[1]


def mock_predictions(model: dict[str, str]) -> tuple[list, list]:
    values = [0, 1, 0, 1] if model["type"] == "classification" else [12.5, 40.25]
    return values, list(values)


def mock_models() -> list[dict[str, str]]:
    return [
        {"name": "fraud_detection", "type": "classification"},
        {"name": "player_ltv", "type": "regression"},
    ]


def check_models(
    models: list[dict[str, str]],
    predict: Callable[[dict[str, str]], tuple[list, list]],
) -> list[validation.TableResult]:
    """One result per model, so models count toward the same pass rule."""
    results = []
    for model in models:
        try:
            passed, detail = compare_predictions(*predict(model), model["type"])
        except cli.CliError:
            raise
        except Exception as exc:  # a model that cannot score fails its own check
            passed, detail = False, f"error: {type(exc).__name__}: {exc}"
        check = validation.CheckResult("model parity", passed, detail)
        name = f"model:{model['name']}"
        results.append(validation.TableResult(name, name, [check]))
    return results


def _build_parser():
    parser = cli.build_parser("Validate a Databricks to Fabric migration.")
    parser.add_argument("--source-databricks-host", help="Or set DATABRICKS_HOST.")
    parser.add_argument("--source-databricks-token-env", default="DATABRICKS_TOKEN")
    parser.add_argument(
        "--source-warehouse-id",
        default=os.environ.get("DATABRICKS_WAREHOUSE_ID"),
        help="Databricks SQL warehouse that runs the source queries.",
    )
    parser.add_argument("--models-yaml", help="Models to compare.")
    validation.add_validation_options(parser)
    return parser


def _run(args) -> int:
    cli.require_args(args, "tables_yaml", "target_workspace", "target_warehouse")
    if args.mock_mode:
        specs = validation.mock_tables()
        source, target = validation.mock_readers(specs)
        models, predict = mock_models(), mock_predictions
    else:
        cli.require_args(args, "source_warehouse_id")
        specs = validation.load_tables(args.tables_yaml)
        models = load_models(args.models_yaml) if args.models_yaml else []
        predict = mlflow_predictions
        databricks = _databricks()
        client = databricks.workspace_client(
            args.source_databricks_host, args.source_databricks_token_env
        )
        source = validation.DbApiReader(
            _SqlConnection(
                lambda sql: databricks.run_sql(client, args.source_warehouse_id, sql)
            ),
            style="backtick",
        )
        target = validation.FabricWarehouseReader.from_ids(
            args.target_workspace, args.target_warehouse
        )
    report = validation.run_validation(
        specs, source, target, sample_size=args.sample_size
    )
    report.tables += check_models(models, predict)
    validation.write_html_report(
        args.output_report,
        report,
        extra_sections=[
            ("Scope", f"{len(specs)} tables and {len(models)} models checked.")
        ],
    )
    print(report.summary())
    return report.exit_code


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
