#!/usr/bin/env python3
"""Draft Fabric versions of Redshift UDFs and stored procedures from udfs.json.

Each routine gets three files: the source, a T-SQL draft and a review checklist.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, outputs


def _load_conversion() -> Any:
    """Import 02_schema_conversion.py for its type and dialect rules."""
    alias = "redshift_t43_schema"
    if alias not in sys.modules:
        spec = importlib.util.spec_from_file_location(
            alias, Path(__file__).with_name("02_schema_conversion.py")
        )
        module = importlib.util.module_from_spec(spec)
        sys.modules[alias] = module
        spec.loader.exec_module(module)
    return sys.modules[alias]


conversion = _load_conversion()


def _arguments(routine: dict[str, Any]) -> list[str]:
    text = (routine.get("arguments") or "").strip()
    return [a.strip() for a in text.split(",")] if text else []


def _type(name: str, review: list[str]) -> str:
    """A T-SQL type for a parameter. The catalog drops lengths and precision."""
    lowered = name.strip().lower()
    if lowered in ("numeric", "decimal"):
        review.append("decimal precision and scale are not in the catalog: set them")
        return "decimal(38,9)"
    if lowered == "character varying":
        review.append("varchar length is not in the catalog: set it")
        return "varchar(8000)"
    target, note = conversion.convert_type(name)
    if target is None or note:
        review.append(note or f"type {name}: manual review")
    return target or name


def original_sql(routine: dict[str, Any]) -> str:
    kind = "PROCEDURE" if routine["language"].lower() == "plpgsql" else "FUNCTION"
    returns = "" if kind == "PROCEDURE" else f"\nRETURNS {routine.get('returns')}"
    return (
        f"-- Rebuilt from pg_proc\nCREATE {kind} {routine['schema']}."
        f"{routine['name']}({routine.get('arguments') or ''}){returns}\n"
        f"AS $$\n{routine['body']}\n$$ LANGUAGE {routine['language']};\n"
    )


def _commented(text: str) -> str:
    return "\n".join(f"-- {line}" for line in text.splitlines())


def convert_routine(routine: dict[str, Any]) -> tuple[str, list[str]]:
    """Return a T-SQL draft and the review checklist."""
    language = routine["language"].lower()
    body = routine["body"] or ""
    name = (
        f"{conversion.bracket(routine['schema'])}.{conversion.bracket(routine['name'])}"
    )
    review: list[str] = []
    if language not in ("sql", "plpgsql"):
        review.append(
            "Python UDF: AWS ended support after 2026-06-30. Port it to a PySpark "
            "function in a Fabric notebook and change the SQL that calls it"
        )
        draft = (
            f"-- No T-SQL equivalent for {language} routine {name}.\n"
            f"-- Port this body to a notebook:\n{_commented(body)}\n"
        )
        return draft, review
    params = [
        f"@p{n} {_type(kind, review)}" for n, kind in enumerate(_arguments(routine), 1)
    ]
    text = re.sub(r"\$(\d+)\b", r"@p\1", body)
    if language == "sql":
        result = conversion.translate_sql(text.strip().rstrip(";"))
        review += result.review
        if re.search(r"(?i)\bfrom\b", result.sql):
            review.append("the body reads a table: rewrite as an inline table function")
            return _commented(result.sql) + "\n", review
        expression = re.sub(r"(?is)^\s*select\s+", "", result.sql)
        returns = _type(str(routine.get("returns")), review)
        draft = (
            f"CREATE FUNCTION {name} ({', '.join(params)})\nRETURNS {returns}\n"
            f"AS\nBEGIN\n    RETURN {expression};\nEND;\n"
        )
        review.append("check that Fabric can inline this function where it is used")
        return draft, review
    if re.search(r"(?i)\bRAISE\s+\w+\s+'[^']*%", text):
        review.append("RAISE with % arguments: build the PRINT string by hand")
    text = re.sub(r"(?i)\bRAISE\s+(NOTICE|INFO)\b", "PRINT", text)
    if re.search(r"(?i)\b(DECLARE|LOOP|CURSOR|EXCEPTION|ELSIF)\b|:=", text):
        review.append("plpgsql blocks, loops or assignments: rewrite by hand")
    result = conversion.translate_sql(text)
    review += result.review
    inner = re.sub(r"(?is)^\s*BEGIN\b|\bEND\s*;?\s*$", "", result.sql).strip()
    head = f"CREATE PROCEDURE {name}"
    if params:
        head += " " + ", ".join(params)
    review.append("plpgsql to T-SQL is a draft: compare output on the same input")
    return f"{head}\nAS\nBEGIN\n{inner}\nEND;\n", review


def convert_all(routines: list[dict[str, Any]], out: Path) -> int:
    seen: dict[str, int] = {}
    written = 0
    for routine in routines:
        schema, name = routine["schema"], routine["name"]
        if not all(
            conversion.assessment.is_plain_name(part) for part in (schema, name)
        ):
            print(f"Skipped {schema}.{name}: not a safe file name")
            continue
        stem = f"{schema}.{name}"
        seen[stem] = seen.get(stem, 0) + 1
        if seen[stem] > 1:  # overloaded
            stem = f"{stem}_{seen[stem]}"
        draft, review = convert_routine(routine)
        outputs.write_text(out / f"{stem}.original.sql", original_sql(routine))
        outputs.write_text(out / f"{stem}.fabric.sql", draft)
        checks = review or ["compare results with the Redshift version"]
        outputs.write_markdown(
            out / f"{stem}.notes.md",
            [f"# {stem}", "", *(f"- [ ] {item}" for item in checks)],
        )
        written += 1
    return written


def _build_parser():
    parser = cli.build_parser(
        "Draft Fabric versions of Redshift UDFs and procedures.", live_path=False
    )
    parser.add_argument("--udfs", help="udfs.json from 01_assessment.py.")
    parser.add_argument("--output-dir", default="./udf-conversions/")
    return parser


def _run(args) -> None:
    cli.require_args(args, "udfs")
    if args.mock_mode:
        routines = conversion.assessment.mock_catalog()["routines"]
    else:
        try:
            routines = json.loads(Path(args.udfs).read_text(encoding="utf-8-sig"))
        except ValueError as exc:
            raise cli.CliError(f"{args.udfs} is not valid JSON: {exc}") from exc
    count = convert_all(routines, Path(args.output_dir))
    print(f"Drafted {count} routines in {args.output_dir}")


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
