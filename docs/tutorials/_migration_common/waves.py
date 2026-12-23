"""Plan migration waves in dependency order, under one or two limits per wave."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from .cli import CliError
from .outputs import generated_line, write_markdown

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence
    from datetime import datetime
    from pathlib import Path

_TOLERANCE = 1e-9


@dataclass(frozen=True)
class WaveItem:
    """One thing to migrate.

    ``stage`` indexes the caller's wave labels (0 is the first). ``load`` is the
    optional second measure, for example egress in TB.
    """

    item_id: str
    effort_days: float
    depends_on: tuple[str, ...] = ()
    stage: int = 0
    load: float = 0.0


@dataclass
class Wave:
    number: int
    label: str
    items: list[str] = field(default_factory=list)
    effort_days: float = 0.0
    load: float = 0.0
    notes: list[str] = field(default_factory=list)


@dataclass
class _Group:
    """One item, or all the items of one dependency cycle."""

    members: list[WaveItem]
    stage: int = 0
    level: int = 0
    notes: list[str] = field(default_factory=list)


def _cycle_groups(graph: dict[str, list[str]]) -> list[list[str]]:
    """Strongly connected components, dependencies first (iterative Tarjan)."""
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    result: list[list[str]] = []
    for root in graph:
        if root in index:
            continue
        work = [(root, iter(graph[root]))]
        index[root] = low[root] = len(index)
        stack.append(root)
        on_stack.add(root)
        while work:
            node, edges = work[-1]
            child = next(edges, None)
            if child is None:
                work.pop()
                if work:
                    parent = work[-1][0]
                    low[parent] = min(low[parent], low[node])
                if low[node] == index[node]:
                    members: list[str] = []
                    while True:
                        member = stack.pop()
                        on_stack.discard(member)
                        members.append(member)
                        if member == node:
                            break
                    result.append(sorted(members))
            elif child not in index:
                index[child] = low[child] = len(index)
                stack.append(child)
                on_stack.add(child)
                work.append((child, iter(graph[child])))
            elif child in on_stack:
                low[node] = min(low[node], index[child])
    return result


def _build_groups(by_id: dict[str, WaveItem], labels: Sequence[str]) -> list[_Group]:
    graph = {
        item_id: sorted(d for d in by_id[item_id].depends_on if d in by_id)
        for item_id in sorted(by_id)
    }
    groups: list[_Group] = []
    owner: dict[str, _Group] = {}
    for member_ids in _cycle_groups(graph):
        members = [by_id[m] for m in member_ids]
        group = _Group(members=members)
        if len(members) > 1 or member_ids[0] in graph[member_ids[0]]:
            group.notes.append(
                "Dependency cycle, migrate together: " + ", ".join(member_ids)
            )
        needed = [owner[d] for m in member_ids for d in graph[m] if d in owner]
        group.stage = max([m.stage for m in members] + [n.stage for n in needed])
        group.level = 1 + max(
            (n.level for n in needed if n.stage == group.stage), default=0
        )
        for member in members:
            owner[member.item_id] = group
            if labels and group.stage != member.stage:
                group.notes.append(
                    f"{member.item_id} moved from '{labels[member.stage]}' to "
                    f"'{labels[group.stage]}' because of its dependencies"
                )
            group.notes.extend(
                f"{member.item_id} depends on external object `{dep}`"
                for dep in member.depends_on
                if dep not in by_id
            )
        groups.append(group)
    return sorted(groups, key=lambda g: (g.stage, g.level, g.members[0].item_id))


def plan_waves(
    items: Iterable[WaveItem],
    *,
    max_effort_days: float,
    labels: Sequence[str] = (),
    max_load: float | None = None,
    load_name: str = "load",
) -> list[Wave]:
    """Pack items into numbered waves. No item is ever dropped.

    With ``labels``, waves follow the labels in order, a label can span several
    waves when a limit is reached, and a label with no items still gets one empty
    wave. An item's dependencies always land in an earlier wave, except inside a
    dependency cycle: the cycle is kept in one wave and noted. A group over a
    limit gets its own wave and a note.
    """
    if max_effort_days <= 0 or (max_load is not None and max_load <= 0):
        raise CliError("Wave limits must be greater than zero.")
    by_id: dict[str, WaveItem] = {}
    for item in items:
        if item.item_id in by_id:
            raise CliError(f"Duplicate inventory item: {item.item_id}")
        if item.effort_days < 0 or item.load < 0:
            raise CliError(f"Negative effort or load on {item.item_id}")
        if not 0 <= item.stage < max(len(labels), 1):
            raise CliError(f"{item.item_id} has stage {item.stage}, with no label")
        by_id[item.item_id] = item

    groups = _build_groups(by_id, labels)
    waves: list[Wave] = []
    for stage, label in enumerate(labels or ("",)):
        current: Wave | None = None
        for group in (g for g in groups if g.stage == stage):
            ids = [m.item_id for m in group.members]
            effort = sum(m.effort_days for m in group.members)
            load = sum(m.load for m in group.members)
            over: list[str] = []
            if effort > max_effort_days + _TOLERANCE:
                over.append(f"effort {effort:g} days > {max_effort_days:g}")
            if max_load is not None and load > max_load + _TOLERANCE:
                over.append(f"{load_name} {load:g} > {max_load:g}")
            if current is not None and (
                over
                or any(d in current.items for m in group.members for d in m.depends_on)
                or current.effort_days + effort > max_effort_days + _TOLERANCE
                or (
                    max_load is not None and current.load + load > max_load + _TOLERANCE
                )
            ):
                current = None
            if current is None:
                current = Wave(number=len(waves) + 1, label=label)
                waves.append(current)
            current.items.extend(ids)
            current.effort_days = round(current.effort_days + effort, 6)
            current.load = round(current.load + load, 6)
            current.notes.extend(group.notes)
            if over:
                current.notes.append(
                    f"Over the per-wave limit ({'; '.join(over)}): " + ", ".join(ids)
                )
                current = None
        if labels and not any(g.stage == stage for g in groups):
            waves.append(Wave(number=len(waves) + 1, label=label))
    return waves


def write_waves_md(
    path: str | Path,
    waves: Sequence[Wave],
    *,
    script: str,
    load_label: str | None = None,
    now: datetime | None = None,
) -> Path:
    """Write ``migration-waves.md``. ``load_label`` also prints the second measure."""
    total = sum(w.effort_days for w in waves)
    lines = [
        "# Migration Wave Plan",
        "",
        f"_{generated_line(now)} by {script}_",
        "",
        f"**Total waves:** {len(waves)}",
        f"**Total estimated effort:** {total:.1f} person-days",
    ]
    if load_label:
        lines.append(f"**Total {load_label}:** {sum(w.load for w in waves):.2f}")
    for wave in waves:
        title = f"## Wave {wave.number}"
        lines += ["", f"{title}: {wave.label}" if wave.label else title, ""]
        lines.append(f"- **Items:** {len(wave.items)}")
        lines.append(f"- **Estimated effort:** {wave.effort_days:g} person-days")
        if load_label:
            lines.append(f"- **{load_label}:** {wave.load:g}")
        if wave.items:
            lines += ["", "### Items", ""]
            lines += [f"- `{item}`" for item in wave.items]
        if wave.notes:
            lines += ["", "### Blockers and notes", ""]
            lines += [f"- WARNING: {note}" for note in wave.notes]
    return write_markdown(path, lines)
