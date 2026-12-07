"""In-container runner for ``demo_deploy local-run``.

Runs a use case's bronze -> silver -> gold notebooks against one local Spark 3.5
+ Delta session, imitating a Fabric lakehouse attach: each notebook's process cwd
and Hadoop working dir is ``<scratch>/<layer lakehouse>`` so relative ``Files/...``
and ``Tables/...`` paths resolve, and its default database is the layer's
lakehouse. Importable without pyspark (the planning and stub helpers are pure
Python); Spark is imported only inside :func:`run`.
"""

from __future__ import annotations

import argparse
import json
import linecache
import os
import shutil
import sys
import time
import traceback
import types
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from ..convert import py_to_cells

LAYERS = ("bronze", "silver", "gold")
LAKEHOUSES = tuple(f"lh_{x}" for x in LAYERS)
CELL_HEAD_LINES = 15
STALE_COLUMN = "_stale_layout_probe"


# --------------------------------------------------------------------------- planning


@dataclass(frozen=True)
class CellPlan:
    index: int  # 0-based position among all cells of the notebook
    action: str  # "code" | "sql" | "skip-markdown" | "skip-magic"
    source: str


def plan_cells(text: str) -> list[CellPlan]:
    """Classify each cell of a Databricks-source notebook (via ``convert``)."""
    plans: list[CellPlan] = []
    for i, cell in enumerate(py_to_cells(text)):
        src = "".join(cell["source"])
        if cell["cell_type"] == "markdown":
            plans.append(CellPlan(i, "skip-markdown", src))
            continue
        first = next((ln.strip() for ln in src.split("\n") if ln.strip()), "")
        if first.startswith("%%sql"):
            body = src.split("\n", 1)[1] if "\n" in src else ""
            plans.append(CellPlan(i, "sql", body))
        elif first.startswith(("%", "!")):
            plans.append(CellPlan(i, "skip-magic", src))
        else:
            plans.append(CellPlan(i, "code", src))
    return plans


def split_sql(body: str) -> list[str]:
    """Split a SQL cell on top-level ``;`` and drop comment-only statements."""
    stmts: list[str] = []
    cur: list[str] = []
    quote = ""
    for line in body.split("\n"):
        if not quote and line.strip().startswith("--"):
            continue
        for ch in line:
            if quote:
                if ch == quote:
                    quote = ""
            elif ch in ("'", '"', "`"):
                quote = ch
            elif ch == ";":
                stmts.append("".join(cur))
                cur = []
                continue
            cur.append(ch)
        cur.append("\n")
    stmts.append("".join(cur))
    return [s.strip() for s in stmts if s.strip()]


# --------------------------------------------------------------------------- stubs


class NotebookExit(BaseException):
    """Raised by ``notebook.exit``; ends the notebook successfully."""

    def __init__(self, value: Any = "") -> None:
        super().__init__(value)
        self.value = value


class NotAvailableLocallyError(RuntimeError):
    pass


@dataclass(frozen=True)
class FileInfo:
    name: str
    path: str
    size: int
    isDir: bool  # noqa: N815 - mirrors the Fabric API


def _local(path: str) -> str:
    if "://" in path:
        raise NotAvailableLocallyError(f"remote path '{path}' is not available locally")
    return path[len("file:") :] if path.startswith("file:") else path


def build_stub(
    name: str = "notebookutils", workspace: str = "local", lakehouse: str = "lh_bronze"
) -> types.ModuleType:
    """A minimal ``notebookutils`` / ``mssparkutils`` replacement module."""
    mod = types.ModuleType(name)

    fs = types.SimpleNamespace()

    def put(path: str, content: str, overwrite: bool = False) -> bool:
        p = _local(path)
        if os.path.exists(p) and not overwrite:
            raise FileExistsError(p)
        os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
        Path(p).write_text(content, encoding="utf-8")
        return True

    def mkdirs(path: str) -> bool:
        os.makedirs(_local(path), exist_ok=True)
        return True

    def ls(path: str) -> list[FileInfo]:
        p = _local(path)
        return [
            FileInfo(e.name, e.path, e.stat().st_size if e.is_file() else 0, e.is_dir())
            for e in sorted(os.scandir(p), key=lambda e: e.name)
        ]

    def exists(path: str) -> bool:
        return os.path.exists(_local(path))

    def rm(path: str, recurse: bool = False) -> bool:
        p = _local(path)
        if os.path.isdir(p):
            if not recurse:
                raise IsADirectoryError(p)
            shutil.rmtree(p)
        elif os.path.exists(p):
            os.remove(p)
        else:
            return False
        return True

    def cp(src: str, dst: str, recurse: bool = False) -> bool:
        s, d = _local(src), _local(dst)
        if os.path.isdir(s):
            shutil.copytree(s, d, dirs_exist_ok=True)
        else:
            os.makedirs(os.path.dirname(os.path.abspath(d)), exist_ok=True)
            shutil.copy2(s, d)
        return True

    fs.put, fs.mkdirs, fs.ls, fs.exists, fs.rm, fs.cp = put, mkdirs, ls, exists, rm, cp  # type: ignore[attr-defined]

    nb = types.SimpleNamespace()

    def exit_(value: Any = "") -> None:
        raise NotebookExit(value)

    def get_argument(arg_name: str, default: Any = None) -> Any:
        return default

    nb.exit, nb.getArgument = exit_, get_argument  # type: ignore[attr-defined]

    credentials = types.SimpleNamespace()

    def _no_creds(*_a: Any, **_k: Any) -> Any:
        raise NotAvailableLocallyError(
            "notebookutils.credentials is not available locally (no Fabric identity)"
        )

    credentials.getToken = credentials.getSecret = _no_creds  # type: ignore[attr-defined]

    runtime = types.SimpleNamespace(
        context={
            "currentWorkspaceName": workspace,
            "defaultLakehouseName": lakehouse,
            "currentNotebookName": "local",
            "isForPipeline": False,
        }
    )

    mod.fs = fs  # type: ignore[attr-defined]
    mod.notebook = nb  # type: ignore[attr-defined]
    mod.credentials = credentials  # type: ignore[attr-defined]
    mod.runtime = runtime  # type: ignore[attr-defined]
    mod.mssparkutils = mod  # type: ignore[attr-defined]
    return mod


def install_stubs(
    workspace: str = "local", lakehouse: str = "lh_bronze"
) -> types.ModuleType:
    stub = build_stub("notebookutils", workspace, lakehouse)
    sys.modules["notebookutils"] = stub
    sys.modules["mssparkutils"] = stub
    sys.modules["notebookutils.mssparkutils"] = stub
    return stub


def make_display(spark: Any) -> Any:
    def display(obj: Any = None, *_a: Any, **_k: Any) -> None:
        if hasattr(obj, "show"):
            obj.show(5)
        else:
            print(obj)

    return display


# --------------------------------------------------------------------------- spark


def _hadoop_chdir(spark: Any, path: str) -> None:
    jvm = spark.sparkContext._jvm
    hconf = spark.sparkContext._jsc.hadoopConfiguration()
    fs = jvm.org.apache.hadoop.fs.FileSystem.get(hconf)
    fs.setWorkingDirectory(jvm.org.apache.hadoop.fs.Path("file:" + path))
    os.chdir(path)


def make_spark(scratch: Path) -> Any:
    from delta import configure_spark_with_delta_pip
    from pyspark.sql import SparkSession

    builder = (
        SparkSession.builder.master("local[2]")
        .appName("demo-deploy-local")
        .config("spark.sql.extensions", "io.delta.sql.DeltaSparkSessionExtension")
        .config(
            "spark.sql.catalog.spark_catalog",
            "org.apache.spark.sql.delta.catalog.DeltaCatalog",
        )
        .config("spark.sql.warehouse.dir", str(scratch / "warehouse"))
        .config("spark.sql.shuffle.partitions", "4")
        # Fabric's default table format is Delta; plain saveAsTable must match.
        .config("spark.sql.sources.default", "delta")
        .config("spark.sql.legacy.createHiveTableByDefault", "false")
        .config("spark.ui.enabled", "false")
        .config("spark.ui.showConsoleProgress", "false")
        .config("spark.driver.memory", os.environ.get("LOCAL_RUN_DRIVER_MEMORY", "2g"))
    )
    spark = configure_spark_with_delta_pip(builder).getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    return spark


def setup_lakehouses(spark: Any, scratch: Path) -> None:
    """Databases lh_*; managed tables live under ``<scratch>/<lh>/Tables``.

    Delta tables already on disk (from a ``--keep`` run) are re-registered so
    ``--only`` can run one layer on top of the previous one.
    """
    for lh in LAKEHOUSES:
        tables = scratch / lh / "Tables"
        tables.mkdir(parents=True, exist_ok=True)
        (scratch / lh / "Files").mkdir(parents=True, exist_ok=True)
        spark.sql(f"CREATE DATABASE IF NOT EXISTS {lh} LOCATION 'file:{tables}'")
        for t in sorted(tables.iterdir()):
            if (t / "_delta_log").is_dir():
                spark.sql(
                    f"CREATE TABLE IF NOT EXISTS {lh}.{t.name} USING DELTA LOCATION 'file:{t}'"
                )


def stage_uploads(uploads: list[dict[str, str]], out_dir: Path, scratch: Path) -> None:
    for u in uploads:
        src = out_dir / u["source"]
        dst = scratch / "lh_bronze" / u["target"]
        if not src.exists():
            raise SystemExit(f"error: generated file missing: {src}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            shutil.copy2(src, dst)
        print(f"  staged {u['source']} -> lh_bronze/{u['target']}")


# --------------------------------------------------------------------------- execution


class CellFailureError(Exception):
    def __init__(self, notebook: str, plan: CellPlan, tb: str) -> None:
        super().__init__(f"{notebook} cell {plan.index} failed")
        self.notebook, self.plan, self.tb = notebook, plan, tb


def run_notebook(
    spark: Any, scratch: Path, layer: str, rel_path: str, repo: Path
) -> None:
    lh = f"lh_{layer}"
    name = Path(rel_path).stem
    text = (repo / rel_path).read_text(encoding="utf-8")
    _hadoop_chdir(spark, str(scratch / lh))
    spark.catalog.setCurrentDatabase(lh)
    stub = install_stubs(lakehouse=lh)
    ns: dict[str, Any] = {
        "__name__": "__main__",
        "spark": spark,
        "sc": spark.sparkContext,
        "display": make_display(spark),
        "notebookutils": stub,
        "mssparkutils": stub,
        "getArgument": stub.notebook.getArgument,  # type: ignore[attr-defined]
    }
    t0 = time.time()
    print(f"\n=== {layer}/{name} ({lh}) ===", flush=True)
    for plan in plan_cells(text):
        if plan.action == "skip-markdown":
            continue
        if plan.action == "skip-magic":
            head = plan.source.strip().split("\n", 1)[0]
            print(f"  [warn] cell {plan.index}: magic skipped locally: {head}")
            continue
        try:
            if plan.action == "sql":
                for stmt in split_sql(plan.source):
                    spark.sql(stmt).collect()
            else:
                fname = f"<{name}:cell{plan.index}>"
                linecache.cache[fname] = (
                    len(plan.source),
                    None,
                    plan.source.splitlines(True),
                    fname,
                )
                exec(compile(plan.source, fname, "exec"), ns)
        except NotebookExit as ex:
            print(f"  notebook.exit({ex.value!r}) at cell {plan.index}")
            break
        except Exception:
            raise CellFailureError(
                f"{layer}/{name}", plan, traceback.format_exc()
            ) from None
    print(f"  ok: {layer}/{name} in {time.time() - t0:.1f}s", flush=True)


def report_failure(f: CellFailureError) -> None:
    print("\n" + "=" * 70)
    print(f"FAILED notebook={f.notebook} cell={f.plan.index} kind={f.plan.action}")
    print("-" * 70)
    lines = f.plan.source.split("\n")
    print("\n".join(lines[:CELL_HEAD_LINES]))
    if len(lines) > CELL_HEAD_LINES:
        print(f"... ({len(lines) - CELL_HEAD_LINES} more lines)")
    print("-" * 70)
    print(f.tb)


def gold_counts(spark: Any, tables: list[str]) -> bool:
    ok = True
    print("\n=== gold row counts ===")
    for t in tables:
        try:
            n = spark.sql(f"SELECT COUNT(*) FROM lh_gold.{t}").collect()[0][0]
        except Exception as exc:  # missing table
            first = (
                str(exc).strip().splitlines()[0][:120]
                if str(exc).strip()
                else type(exc).__name__
            )
            print(f"  {t}: MISSING ({first})")
            ok = False
            continue
        print(f"  {t}: {n:,}" + ("   <-- EMPTY" if n == 0 else ""))
        ok = ok and n > 0
    return ok


def count_tables(spark: Any, lh: str, tables: list[str]) -> dict[str, int]:
    return {
        t: spark.sql(f"SELECT COUNT(*) FROM {lh}.{t}").collect()[0][0] for t in tables
    }


def make_layout_stale(spark: Any) -> list[str]:
    """Rewrite every table as an unpartitioned Delta table with one extra column.

    Imitates a lakehouse left by an earlier deploy with a different layout: Delta
    rejects a later write whose partitioning or schema differs unless it is an
    overwrite that sets ``overwriteSchema``. Returns the ``lh.table`` names rewritten.
    """
    from pyspark.sql.functions import lit

    done: list[str] = []
    for lh in LAKEHOUSES:
        for t in spark.catalog.listTables(lh):
            if t.isTemporary or t.tableType == "VIEW":
                continue
            name = f"{lh}.{t.name}"
            (
                spark.table(name)
                .withColumn(STALE_COLUMN, lit("stale"))
                .write.format("delta")
                .mode("overwrite")
                .option("overwriteSchema", "true")
                .saveAsTable(name)
            )
            done.append(name)
    return done


def run_chain(
    spark: Any, scratch: Path, repo: Path, plan: dict[str, Any], only: str | None
) -> int:
    for layer in LAYERS:
        if only and layer != only:
            continue
        for rel in plan["notebooks"][layer]:
            try:
                run_notebook(spark, scratch, layer, rel, repo)
            except CellFailureError as f:
                report_failure(f)
                return 1
    return 0


def run(
    plan_file: Path, scratch: Path, repo: Path, only: str | None, rerun: bool = False
) -> int:
    plan = json.loads(plan_file.read_text(encoding="utf-8"))
    spark = make_spark(scratch)
    setup_lakehouses(spark, scratch)
    if only in (None, "bronze"):
        stage_uploads(plan["uploads"], scratch.parent / "output", scratch)
    if run_chain(spark, scratch, repo, plan, only):
        return 1
    if only not in (None, "gold"):
        return 0
    if not gold_counts(spark, plan["gold_tables"]):
        print("\nFAILED: gold tables missing or empty")
        return 1
    if rerun:
        first = count_tables(spark, "lh_gold", plan["gold_tables"])
        stale = make_layout_stale(spark)
        print(
            f"\n=== rerun: {len(stale)} tables given a stale layout; running again ==="
        )
        if run_chain(spark, scratch, repo, plan, None):
            print("\nFAILED: rerun over a stale table layout")
            return 1
        second = count_tables(spark, "lh_gold", plan["gold_tables"])
        gold_counts(spark, plan["gold_tables"])
        if first != second:
            diff = {t: (first[t], second[t]) for t in first if first[t] != second[t]}
            print(f"\nFAILED: rerun changed gold row counts (first, second): {diff}")
            return 1
        print("rerun: gold row counts identical to the first run")
    print("\nPASSED")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--plan", required=True, type=Path)
    p.add_argument("--scratch", required=True, type=Path)
    p.add_argument("--repo", default=Path("/repo"), type=Path)
    p.add_argument("--only", choices=LAYERS)
    p.add_argument("--rerun", action="store_true")
    a = p.parse_args(argv)
    if a.rerun and a.only:
        p.error("--rerun runs the whole chain; it cannot be combined with --only")
    return run(a.plan, a.scratch, a.repo, a.only, a.rerun)


if __name__ == "__main__":
    raise SystemExit(main())
