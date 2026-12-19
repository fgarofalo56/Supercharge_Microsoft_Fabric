"""Rule engines for the event triggers and schema checks demo (data-movement group 09).

LOCAL SIMULATION - not executed in Fabric. Three small engines over CloudEvents-shaped
events: a pipeline event trigger, an Activator rule for a job event, and a schema-aware
eventstream (PREVIEW). Every rule here is either documented on Microsoft Learn (read
2026-12-19, cited next to the constant) or a demo assumption (marked ASSUMPTION). Learn
does not publish the matching code of Fabric, so a result here is a statement about this
demo's rules and not about Fabric.

Standard library only. No network, no clock, no randomness.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from pathlib import Path

PIPELINE_ENGINE = "pipeline-trigger"
ACTIVATOR_ENGINE = "activator-rule"
EVENTSTREAM_ENGINE = "schema-aware-eventstream (preview)"
ENGINES = (PIPELINE_ENGINE, ACTIVATOR_ENGINE, EVENTSTREAM_ENGINE)

FIRED = "fired"
NOT_FIRED = "not fired"
ACCEPTED = "accepted"
DROPPED = "dropped"
UNTYPED = "untyped pass-through"
MALFORMED = "malformed"
OUTCOMES = (FIRED, NOT_FIRED, ACCEPTED, DROPPED, UNTYPED, MALFORMED)

# ASSUMPTION: the four attributes that every event must carry. They are the required
# attributes of the CloudEvents specification (cloudevents.io), not a statement from Learn.
# Learn only says that events use the CloudEvents format.
REQUIRED_ATTRIBUTES = ("specversion", "id", "source", "type")

# --- Pipeline trigger rule -----------------------------------------------------------
# Learn (data-factory/pipeline-runs, read 2026-12-19): a storage event trigger filters on
# the Subject field by folder name, file name, file type and container. The event type
# Microsoft.Storage.BlobCreated and the Subject shape come from the event table on that page.
# ASSUMPTION: exact prefix match on the folder and exact suffix match on the file type.
# Learn does not say which operators the filter offers.
PT_RULE_ID = "PT-RULE-1"
PT_EVENT_TYPE = "Microsoft.Storage.BlobCreated"
PT_CONTAINER = "landing"
PT_FOLDER_PREFIX = "claims/"
PT_FILE_SUFFIX = ".csv"
PT_SUBJECT_ROOT = "/blobServices/default/containers/"

# --- Activator rule ------------------------------------------------------------------
# Learn (data-activator/create-manage-rules-onelake, read 2026-12-19): the template for a
# failed process listens to Job events and selects Microsoft.Fabric.JobEvents.ItemJobFailed
# for one item. The event consumer must be in the same region as the event source.
# ASSUMPTION: the event carries the item id and its region in data.itemId and
# data.sourceRegion. Learn does not show the event payload.
AR_RULE_ID = "AR-RULE-1"
AR_EVENT_TYPE = "Microsoft.Fabric.JobEvents.ItemJobFailed"
AR_ITEM_ID = "00000000-0000-0000-0000-0000000000a1"
AR_REGION = "westus2"

# --- Schema-aware eventstream (PREVIEW) ----------------------------------------------
# Learn (schema-sets/use-event-schemas, read 2026-12-19): when a source is associated with
# an event schema set, every event must conform to one of the schemas; nonconforming events
# are dropped and the validation errors appear in the runtime logs. A source without a
# schema set stays untyped and flows through. The ce-type header names the registered type.
# ASSUMPTION: the ce-type header is read from the CloudEvents ``type`` attribute.
# ASSUMPTION: the schema is written as the JSON shape below (field name, type, required).
# Learn does not show the schema language. Extra fields are not checked.
# ASSUMPTION: the destination for each schema is chosen here. Learn only says that the
# destinations Eventhouse, Lakehouse, custom endpoint and derived stream support schema
# selection.
SCHEMA_SET = "claims-set"
SCHEMA_SOURCE = "/sources/claims-app"
SCHEMAS: dict[str, dict[str, Any]] = {
    "northwind.claims.ClaimSubmitted.v1": {
        "name": "ClaimSubmitted",
        "destination": "Eventhouse eh-claims",
        "fields": {
            "claimId": {"type": "string", "required": True},
            "amount": {"type": "number", "required": True},
            "currency": {"type": "string", "required": False},
        },
    },
    "northwind.claims.ClaimAdjusted.v1": {
        "name": "ClaimAdjusted",
        "destination": "Lakehouse lh-adjustments",
        "fields": {
            "claimId": {"type": "string", "required": True},
            "delta": {"type": "number", "required": True},
        },
    },
}


@dataclass(frozen=True)
class Result:
    """One evaluated event."""

    case: str
    engine: str
    rule: str
    outcome: str
    reason: str
    route: str = ""


def missing_attributes(event: dict[str, Any]) -> list[str]:
    """Required attributes that are absent or empty."""
    return [a for a in REQUIRED_ATTRIBUTES if not event.get(a)]


def parse_blob_subject(subject: str) -> tuple[str, str, str] | None:
    """Split a blob Subject into (container, folder, file name), or None."""
    if not subject.startswith(PT_SUBJECT_ROOT):
        return None
    rest = subject[len(PT_SUBJECT_ROOT) :]
    container, sep, tail = rest.partition("/blobs/")
    if not sep or not container or not tail:
        return None
    folder, _, name = tail.rpartition("/")
    return container, folder, name


def evaluate_pipeline_trigger(case: str, event: dict[str, Any]) -> Result:
    """Decide whether the demo pipeline trigger starts a run."""
    absent = missing_attributes(event)
    if absent:
        return Result(
            case,
            PIPELINE_ENGINE,
            "none",
            MALFORMED,
            f"missing required CloudEvents attribute: {', '.join(absent)}",
        )

    def no(reason: str) -> Result:
        return Result(case, PIPELINE_ENGINE, "none", NOT_FIRED, reason)

    if event["type"] != PT_EVENT_TYPE:
        return no(f"event type {event['type']} is not {PT_EVENT_TYPE}")
    parts = parse_blob_subject(str(event.get("subject", "")))
    if parts is None:
        return no("subject is not a blob path")
    container, folder, name = parts
    if container != PT_CONTAINER:
        return no(f"container {container} is not {PT_CONTAINER}")
    if not (folder + "/").startswith(PT_FOLDER_PREFIX):
        return no(f"folder {folder} does not start with {PT_FOLDER_PREFIX}")
    if not name.endswith(PT_FILE_SUFFIX):
        suffix = "." + name.rpartition(".")[2] if "." in name else "(none)"
        return no(f"file type {suffix} is not {PT_FILE_SUFFIX}")
    return Result(
        case,
        PIPELINE_ENGINE,
        PT_RULE_ID,
        FIRED,
        f"type, container, folder and file type match; FileName={name} FolderName={folder}",
    )


def evaluate_activator_rule(case: str, event: dict[str, Any]) -> Result:
    """Decide whether the demo Activator rule for a failed pipeline run fires."""
    absent = missing_attributes(event)
    if absent:
        return Result(
            case,
            ACTIVATOR_ENGINE,
            "none",
            MALFORMED,
            f"missing required CloudEvents attribute: {', '.join(absent)}",
        )

    def no(reason: str) -> Result:
        return Result(case, ACTIVATOR_ENGINE, "none", NOT_FIRED, reason)

    data = event.get("data") or {}
    if event["type"] != AR_EVENT_TYPE:
        return no(f"event type {event['type']} is not {AR_EVENT_TYPE}")
    region = data.get("sourceRegion")
    if region != AR_REGION:
        return no(
            f"event source region {region} is not the rule region {AR_REGION}; "
            "cross-region event configuration is not supported"
        )
    if data.get("itemId") != AR_ITEM_ID:
        return no("event is for a different item than the rule item")
    return Result(
        case,
        ACTIVATOR_ENGINE,
        AR_RULE_ID,
        FIRED,
        "event type, region and item match",
    )


def _is_type(value: Any, kind: str) -> bool:
    if kind == "string":
        return isinstance(value, str)
    if kind == "number":
        return isinstance(value, (int, float)) and not isinstance(value, bool)
    return False


def evaluate_eventstream(case: str, event: dict[str, Any]) -> Result:
    """Validate one event against the schema set of its source (PREVIEW feature)."""
    absent = missing_attributes(event)
    if absent:
        return Result(
            case,
            EVENTSTREAM_ENGINE,
            "none",
            MALFORMED,
            f"missing required CloudEvents attribute: {', '.join(absent)}",
        )
    if event["source"] != SCHEMA_SOURCE:
        return Result(
            case,
            EVENTSTREAM_ENGINE,
            "none",
            UNTYPED,
            "source has no schema set, so the event stays untyped and flows through",
        )
    ce_type = event["type"]
    schema = SCHEMAS.get(ce_type)
    if schema is None:
        return Result(
            case,
            EVENTSTREAM_ENGINE,
            "none",
            DROPPED,
            f"ce-type {ce_type} is not one of the schemas in {SCHEMA_SET}",
        )
    data = event.get("data") or {}
    for field in sorted(schema["fields"]):
        spec = schema["fields"][field]
        if field not in data:
            if spec["required"]:
                return Result(
                    case,
                    EVENTSTREAM_ENGINE,
                    schema["name"],
                    DROPPED,
                    f"required field {field} is missing",
                )
            continue
        if not _is_type(data[field], spec["type"]):
            value = data[field]
            actual = "string" if isinstance(value, str) else type(value).__name__
            return Result(
                case,
                EVENTSTREAM_ENGINE,
                schema["name"],
                DROPPED,
                f"field {field} is {actual}, schema says {spec['type']}",
            )
    return Result(
        case,
        EVENTSTREAM_ENGINE,
        schema["name"],
        ACCEPTED,
        f"event conforms to {schema['name']}",
        route=schema["destination"],
    )


EVALUATORS = {
    PIPELINE_ENGINE: evaluate_pipeline_trigger,
    ACTIVATOR_ENGINE: evaluate_activator_rule,
    EVENTSTREAM_ENGINE: evaluate_eventstream,
}


def load_cases(path: Path) -> list[dict[str, Any]]:
    """Read the JSON-lines fixture: one {case, engine, event} object per line."""
    cases = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.strip():
            cases.append(json.loads(line))
    return cases


def evaluate(case: dict[str, Any]) -> Result:
    """Run one fixture line through the engine it names."""
    return EVALUATORS[case["engine"]](case["case"], case["event"])


def rules_document() -> dict[str, Any]:
    """The demo rules as data, written next to the generated inputs."""
    return {
        "pipeline_trigger": {
            "id": PT_RULE_ID,
            "event_type": PT_EVENT_TYPE,
            "container": PT_CONTAINER,
            "folder_prefix": PT_FOLDER_PREFIX,
            "file_suffix": PT_FILE_SUFFIX,
        },
        "activator_rule": {
            "id": AR_RULE_ID,
            "event_type": AR_EVENT_TYPE,
            "item_id": AR_ITEM_ID,
            "region": AR_REGION,
        },
        "schema_aware_eventstream_preview": {
            "schema_set": SCHEMA_SET,
            "source": SCHEMA_SOURCE,
            "schemas": SCHEMAS,
        },
    }


def format_row(result: Result) -> str:
    """One printable line for a result."""
    route = f" route={result.route}" if result.route else ""
    return (
        f"{result.case:<6} {result.engine:<35} rule={result.rule:<14} "
        f"outcome={result.outcome:<21} reason={result.reason}{route}"
    )
