"""Back up Synapse workspace definitions to JSON, without secrets (Tutorial 41 Step 11).

Writes one file per pipeline, notebook, linked service, dataset and trigger, and a
``manifest.json`` with the counts. Secret removal is pattern based, so read the
files before you share them.
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from _migration_common import cli, outputs

if TYPE_CHECKING:
    import argparse

REDACTED = "***REMOVED***"

# folder -> (ArtifactsClient attribute, list method)
ARTIFACTS = {
    "pipelines": ("pipeline", "get_pipelines_by_workspace"),
    "notebooks": ("notebook", "get_notebooks_by_workspace"),
    "linked_services": ("linked_service", "get_linked_services_by_workspace"),
    "datasets": ("dataset", "get_datasets_by_workspace"),
    "triggers": ("trigger", "get_triggers_by_workspace"),
}

# JSON keys (lower case) whose plain string value is a secret.
_SECRET_KEY = re.compile(
    r"password|pwd|accountkey|accesskey|secretaccesskey|sharedaccesskey|sastoken|"
    r"accesstoken|refreshtoken|sessiontoken|apikey|apitoken|clientsecret|"
    r"serviceprincipalkey|functionkey|encryptedcredential|authorization|"
    r"x-api-key|x-functions-key|ocp-apim-subscription-key",
    re.IGNORECASE,
)

# A quoted or braced value may contain the separator.
_QUOTED = r""""(?:[^"]|"")*"|'(?:[^']|'')*'|\{(?:[^}]|\}\})*\}"""
_SECRET_PAIRS = (
    # A SAS signature ends at the next query parameter.
    re.compile(r"(?i)\b(sig\s*=\s*[\"']?)([^;&\"'\s]+)"),
    # spark.conf.set("fs.azure.account.key.<account>...", "<key>")
    re.compile(
        r"(?i)(\bfs\.azure\.(?:account\.key|account\.oauth2\.client\.secret|sas)"
        r"[^\"'\s]*[\"']?\s*[,:=]?\s*)([^\r\n]+)"
    ),
    re.compile(
        r"(?i)\b((?:password|pwd|accountkey|sharedaccesskey|sharedaccesssignature|"
        rf"clientsecret|secret)[\"']?\s*[=:]\s*)((?:{_QUOTED})?[^;\r\n]*)"
    ),
)
_URL_PASSWORD = re.compile(r"(://[^/\s:@]+:)[^/\s@]+@")

_RESERVED = frozenset(
    ["CON", "PRN", "AUX", "NUL"]
    + [f"{port}{n}" for port in ("COM", "LPT") for n in range(10)]
)


def strip_text(text: str) -> str:
    """Remove secret values from a connection string, URL or line of code."""
    for pattern in _SECRET_PAIRS:
        text = pattern.sub(rf"\g<1>{REDACTED}", text)
    return _URL_PASSWORD.sub(rf"\g<1>{REDACTED}@", text)


def strip_secrets(value: Any) -> Any:
    """Return a copy without secrets. Key Vault references are kept."""
    if isinstance(value, str):
        return strip_text(value)
    if isinstance(value, list):
        return [strip_secrets(item) for item in value]
    if not isinstance(value, dict):
        return value
    if value.get("type") == "SecureString":
        return {**value, "value": REDACTED}
    return {
        key: REDACTED
        if _SECRET_KEY.fullmatch(key) and isinstance(item, str) and item
        else strip_secrets(item)
        for key, item in value.items()
    }


def safe_name(name: str, used: set[str]) -> str:
    """A file name for an artifact name. Changed or repeated names get a hash."""
    clean = re.sub(r"[^A-Za-z0-9_.-]", "_", name).strip(".")[:100] or "unnamed"
    if clean.split(".")[0].upper() in _RESERVED:
        clean = f"_{clean}"
    if clean != name or clean.lower() in used:  # Windows ignores case
        digest = hashlib.sha256(name.encode("utf-8")).hexdigest()[:8]
        clean = f"{clean}-{digest}"
    used.add(clean.lower())
    return clean


def write_backup(
    artifacts: dict[str, list[dict[str, Any]]], workspace: str, output: str | Path
) -> dict[str, Any]:
    """Write the artifact files and the manifest. Returns the manifest."""
    out = Path(output)
    files: dict[str, list[str]] = {}
    for folder in ARTIFACTS:
        used: set[str] = set()
        files[folder] = []
        for item in artifacts.get(folder, []):
            name = f"{folder}/{safe_name(str(item.get('name') or ''), used)}.json"
            outputs.write_json(out / name, strip_secrets(item))
            files[folder].append(name)
    manifest = {
        "workspace": workspace,
        "generated": outputs.generated_line(),
        "counts": {folder: len(names) for folder, names in files.items()},
        "files": files,
    }
    outputs.write_json(out / "manifest.json", manifest)
    return manifest


def fetch_artifacts(client: Any) -> dict[str, list[dict[str, Any]]]:
    """List every artifact through an ``ArtifactsClient`` as REST-shaped JSON."""
    found: dict[str, list[dict[str, Any]]] = {}
    for folder, (group, method) in ARTIFACTS.items():
        try:
            found[folder] = [
                resource.serialize(keep_readonly=True)
                for resource in getattr(getattr(client, group), method)()
            ]
        except Exception as exc:
            raise cli.CliError(
                f"Could not list {folder}: {exc}. The identity needs a Synapse RBAC "
                "role that reads published artifacts and network access to the "
                "workspace development endpoint."
            ) from exc
    return found


def _artifacts_client(workspace: str) -> Any:
    # The name becomes part of the host the access token is sent to.
    if not re.fullmatch(r"[A-Za-z0-9-]+", workspace):
        raise cli.CliError("--workspace takes the workspace name, not a URL.")
    sdk = cli.require_module("azure.synapse.artifacts", "azure-synapse-artifacts")
    identity = cli.require_module("azure.identity", "azure-identity")
    return sdk.ArtifactsClient(
        identity.DefaultAzureCredential(),
        f"https://{workspace}.dev.azuresynapse.net",
    )


def mock_artifacts() -> dict[str, list[dict[str, Any]]]:
    """Fixed sample definitions. The secrets are placeholders, removed on write."""

    def linked(name: str, kind: str, properties: dict[str, Any]) -> dict[str, Any]:
        return {
            "name": name,
            "properties": {"type": kind, "typeProperties": properties},
        }

    vault_reference = {
        "type": "AzureKeyVaultSecret",
        "store": {"referenceName": "ls_keyvault", "type": "LinkedServiceReference"},
        "secretName": "sql-loader",
    }
    return {
        "pipelines": [
            {
                "name": "pl_load_sales",
                "properties": {"activities": [{"name": "copy_sales", "type": "Copy"}]},
            }
        ],
        "notebooks": [
            {
                "name": "nb_silver_sales",
                "properties": {
                    "cells": [{"cell_type": "code", "source": ["print('silver')\n"]}]
                },
            }
        ],
        "linked_services": [
            linked(
                "ls_datalake",
                "AzureBlobFS",
                {"connectionString": "AccountName=sample;AccountKey=not-a-real-key;"},
            ),
            linked(
                "ls_sql",
                "AzureSqlDW",
                {
                    "connectionString": "Server=sample;User ID=loader",
                    "password": vault_reference,
                },
            ),
        ],
        "datasets": [{"name": "ds_sales", "properties": {"type": "Parquet"}}],
        "triggers": [{"name": "tr_daily", "properties": {"type": "ScheduleTrigger"}}],
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = cli.build_parser(
        "Back up Synapse workspace definitions to JSON, without secrets."
    )
    parser.add_argument("--workspace", help="Synapse workspace name.")
    parser.add_argument("--output", default="./synapse-backup/", help="Output folder.")
    return parser


def _run(args: argparse.Namespace) -> None:
    cli.require_args(args, "workspace")
    if args.mock_mode:
        workspace, artifacts = "mock-workspace", mock_artifacts()
    else:
        workspace = args.workspace
        artifacts = fetch_artifacts(_artifacts_client(workspace))
    manifest = write_backup(artifacts, workspace, args.output)
    counts = ", ".join(f"{n} {folder}" for folder, n in manifest["counts"].items())
    print(f"Backed up {counts} to {args.output}")


def main(argv: list[str] | None = None) -> int:
    return cli.run_main(_build_parser(), _run, argv)


if __name__ == "__main__":
    sys.exit(main())
