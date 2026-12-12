"""Fabric IQ ontology definition for the "VA knowledge graph".

All data is synthetic. Not an official U.S. Department of Veterans Affairs
system and not endorsed by VA.

Generates the JSON ("old experience") ontology definition documented on Microsoft
Learn, "Ontology (old) definition": ``definition.json``, ``.platform``,
``EntityTypes/{id}/definition.json`` with ``DataBindings/{guid}.json``, and
``RelationshipTypes/{id}/definition.json`` with ``Contextualizations/{guid}.json``.
The old experience still accepts REST-created items but retires on 2027-01-31;
the new TMDL experience is not generated here.

Everything is keyed by names. Workspace and lakehouse ids are passed in at
deploy time, so no id ever lives in the repository. Ids inside the definition are
deterministic (hash-derived) so a re-run updates the same entities.
"""

from __future__ import annotations

import json
import uuid
from dataclasses import dataclass, field
from typing import Any

ONTOLOGY_NAME = "va_mission_ontology"
ONTOLOGY_DESCRIPTION = (
    "VA knowledge graph over synthetic gold tables: networks, facilities, processing "
    "centers, provider networks, budget accounts and cemeteries. All data is synthetic."
)
NAMESPACE = "usertypes"
GOLD_LAKEHOUSE = "lh_gold"
_NS = uuid.UUID("5d0f3b7e-6a41-4c2a-9a55-0b6a5e1c7a10")  # fixed namespace for uuid5 ids

ENTITY_BASE = 8_100_000_000_000
PROPERTY_BASE = 8_200_000_000_000
RELATIONSHIP_BASE = 8_300_000_000_000


@dataclass(frozen=True)
class EntitySpec:
    name: str
    workspace: str
    table: str
    key: str
    properties: tuple[tuple[str, str], ...]  # (column, valueType)
    description: str


@dataclass(frozen=True)
class RelationshipSpec:
    name: str
    source: str
    target: str
    workspace: str  # workspace of the table holding both keys
    table: str
    source_column: str
    target_column: str
    description: str


@dataclass
class Plan:
    entities: list[EntitySpec] = field(default_factory=list)
    relationships: list[RelationshipSpec] = field(default_factory=list)


HEALTH_ACCESS = "VA - Health Access"
BENEFITS = "VA - Benefits"
ENTERPRISE = "VA - Enterprise"
MEMORIAL = "VA - Memorial"

ENTITIES: tuple[EntitySpec, ...] = (
    EntitySpec(
        "Network",
        HEALTH_ACCESS,
        "gold_va_access_network_summary",
        "network_id",
        (("network_id", "String"),),
        "A synthetic VA health care network (one of 18).",
    ),
    EntitySpec(
        "Facility",
        HEALTH_ACCESS,
        "gold_va_access_facility_map",
        "facility_id",
        (
            ("facility_id", "String"),
            ("facility_name", "String"),
            ("facility_type", "String"),
            ("network_id", "String"),
            ("state", "String"),
            ("city", "String"),
            ("latitude", "Double"),
            ("longitude", "Double"),
        ),
        "A synthetic facility with access and wait time measures.",
    ),
    EntitySpec(
        "ProviderNetwork",
        HEALTH_ACCESS,
        "gold_va_ccare_provider_timeliness",
        "provider_network",
        (("provider_network", "String"),),
        "A synthetic community care provider network.",
    ),
    EntitySpec(
        "ProcessingCenter",
        BENEFITS,
        "gold_va_claims_center_scorecard",
        "center_id",
        (
            ("center_id", "String"),
            ("center_name", "String"),
            ("primary_state", "String"),
            ("network_id", "String"),
            ("backlog_pct", "Double"),
        ),
        "An invented regional processing center for disability claims.",
    ),
    EntitySpec(
        "BudgetAccount",
        ENTERPRISE,
        "gold_va_budget_execution_kpis",
        "account_id",
        (
            ("account_id", "String"),
            ("account_title", "String"),
            ("administration", "String"),
        ),
        "An invented appropriation account.",
    ),
    EntitySpec(
        "Cemetery",
        MEMORIAL,
        "gold_va_cemetery_capacity",
        "cemetery_id",
        (
            ("cemetery_id", "String"),
            ("cemetery_name", "String"),
            ("state", "String"),
            ("total_plots", "BigInt"),
            ("latitude", "Double"),
            ("longitude", "Double"),
        ),
        "A synthetic national cemetery with plot capacity.",
    ),
)

RELATIONSHIPS: tuple[RelationshipSpec, ...] = (
    RelationshipSpec(
        "facilityInNetwork",
        "Facility",
        "Network",
        HEALTH_ACCESS,
        "gold_va_access_facility_map",
        "facility_id",
        "network_id",
        "A facility belongs to one network.",
    ),
    RelationshipSpec(
        "centerInNetwork",
        "ProcessingCenter",
        "Network",
        BENEFITS,
        "gold_va_claims_center_scorecard",
        "center_id",
        "network_id",
        "A processing center is aligned to the network of its primary state.",
    ),
)

# No gold table carries both facility_id and provider_network, so the
# Facility -> ProviderNetwork (via referrals) relationship cannot be keyed yet.
SKIPPED_RELATIONSHIPS = (
    "Facility -> ProviderNetwork (via referrals): gold_va_ccare_referral_kpis has "
    "facility_id but no provider_network, and gold_va_ccare_provider_timeliness has "
    "provider_network but no facility_id.",
)

SCOPE_ALL = "all"
SCOPE_ONE = "health-access"  # every binding in one workspace and lakehouse


def plan(scope: str = SCOPE_ALL) -> Plan:
    """Entities and relationships for the scope (``all`` or one-lakehouse ``health-access``)."""
    if scope == SCOPE_ONE:
        ents = [e for e in ENTITIES if e.workspace == HEALTH_ACCESS]
        names = {e.name for e in ents}
        rels = [
            r
            for r in RELATIONSHIPS
            if r.workspace == HEALTH_ACCESS and {r.source, r.target} <= names
        ]
        return Plan(ents, rels)
    return Plan(list(ENTITIES), list(RELATIONSHIPS))


def entity_id(name: str) -> int:
    index = [e.name for e in ENTITIES].index(name)
    return ENTITY_BASE + (index + 1) * 1000


def property_id(entity: str, column: str) -> int:
    ent = next(e for e in ENTITIES if e.name == entity)
    return (
        entity_id(entity)
        + PROPERTY_BASE
        - ENTITY_BASE
        + [c for c, _ in ent.properties].index(column)
        + 1
    )


def relationship_id(name: str) -> int:
    return RELATIONSHIP_BASE + [r.name for r in RELATIONSHIPS].index(name) + 1


def _guid(*parts: str) -> str:
    return str(uuid.uuid5(_NS, "|".join(parts)))


def entity_definition(spec: EntitySpec) -> dict[str, Any]:
    key_id = str(property_id(spec.name, spec.key))
    return {
        "id": str(entity_id(spec.name)),
        "namespace": NAMESPACE,
        "baseEntityTypeId": None,
        "name": spec.name,
        "entityIdParts": [key_id],
        "displayNamePropertyId": key_id,
        "namespaceType": "Custom",
        "visibility": "Visible",
        "semanticEnrichment": {"description": spec.description},
        "properties": [
            {
                "id": str(property_id(spec.name, col)),
                "name": col,
                "redefines": None,
                "baseTypeNamespaceType": None,
                "valueType": vtype,
            }
            for col, vtype in spec.properties
        ],
    }


def source_table(
    spec_workspace: str, table: str, ids: dict[str, dict[str, str]]
) -> dict[str, str]:
    return {
        "sourceType": "LakehouseTable",
        "workspaceId": ids[spec_workspace]["workspace"],
        "itemId": ids[spec_workspace]["lakehouse"],
        "sourceTableName": table,
        "sourceSchema": "dbo",
    }


def data_binding(spec: EntitySpec, ids: dict[str, dict[str, str]]) -> dict[str, Any]:
    return {
        "id": _guid("binding", spec.name),
        "dataBindingConfiguration": {
            "dataBindingType": "NonTimeSeries",
            "propertyBindings": [
                {
                    "sourceColumnName": col,
                    "targetPropertyId": str(property_id(spec.name, col)),
                }
                for col, _ in spec.properties
            ],
            "sourceTableProperties": source_table(spec.workspace, spec.table, ids),
        },
    }


def relationship_definition(rel: RelationshipSpec) -> dict[str, Any]:
    return {
        "namespace": NAMESPACE,
        "id": str(relationship_id(rel.name)),
        "name": rel.name,
        "namespaceType": "Custom",
        "source": {"entityTypeId": str(entity_id(rel.source))},
        "target": {"entityTypeId": str(entity_id(rel.target))},
        "semanticEnrichment": {"description": rel.description},
    }


def contextualization(
    rel: RelationshipSpec, ids: dict[str, dict[str, str]]
) -> dict[str, Any]:
    return {
        "id": _guid("context", rel.name),
        "dataBindingTable": source_table(rel.workspace, rel.table, ids),
        "sourceKeyRefBindings": [
            {
                "sourceColumnName": rel.source_column,
                "targetPropertyId": str(property_id(rel.source, rel.source_column)),
            }
        ],
        "targetKeyRefBindings": [
            {
                "sourceColumnName": rel.target_column,
                "targetPropertyId": str(property_id(rel.target, rel.target_column)),
            }
        ],
    }


def build_files(
    ids: dict[str, dict[str, str]], scope: str = SCOPE_ALL
) -> dict[str, str]:
    """``{definition path: JSON text}``. ``ids`` maps workspace name -> workspace/lakehouse ids."""
    chosen = plan(scope)
    files: dict[str, str] = {
        ".platform": json.dumps(
            {"metadata": {"type": "Ontology", "displayName": ONTOLOGY_NAME}}, indent=2
        ),
        "definition.json": "{}",
    }
    for spec in chosen.entities:
        base = f"EntityTypes/{entity_id(spec.name)}"
        files[f"{base}/definition.json"] = json.dumps(entity_definition(spec), indent=2)
        binding = data_binding(spec, ids)
        files[f"{base}/DataBindings/{binding['id']}.json"] = json.dumps(
            binding, indent=2
        )
    for rel in chosen.relationships:
        base = f"RelationshipTypes/{relationship_id(rel.name)}"
        files[f"{base}/definition.json"] = json.dumps(
            relationship_definition(rel), indent=2
        )
        ctx = contextualization(rel, ids)
        files[f"{base}/Contextualizations/{ctx['id']}.json"] = json.dumps(ctx, indent=2)
    return files


def workspaces_needed(scope: str = SCOPE_ALL) -> list[str]:
    chosen = plan(scope)
    names = {e.workspace for e in chosen.entities} | {
        r.workspace for r in chosen.relationships
    }
    return sorted(names)
