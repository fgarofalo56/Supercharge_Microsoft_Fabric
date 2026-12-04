"""Regression tests for synthetic pipeline dependency sampling."""

from data_generation.generators.migration.synapse_workload_inventory import (
    SynapseWorkloadInventoryGenerator,
)


def test_empty_table_pool() -> None:
    generator = SynapseWorkloadInventoryGenerator(seed=42)
    pipelines = generator._build_pipelines(10, [])
    assert len(pipelines) == 10
    assert pipelines[0].dependencies == []
    previous_names: set[str] = set()
    for pipeline in pipelines:
        assert set(pipeline.dependencies) <= previous_names
        previous_names.add(pipeline.name)


def test_seeded_dependencies_reference_existing_items() -> None:
    def build() -> tuple[list[str], list[tuple[str, list[str]]]]:
        generator = SynapseWorkloadInventoryGenerator(seed=42)
        tables = generator._build_tables(30)
        pipelines = generator._build_pipelines(10, tables)
        return [table.fqn for table in tables], [
            (pipeline.name, pipeline.dependencies) for pipeline in pipelines
        ]

    table_names, pipelines = build()
    assert (table_names, pipelines) == build()
    available = set(table_names)
    for name, dependencies in pipelines:
        assert dependencies
        assert all(isinstance(dependency, str) for dependency in dependencies)
        assert len(dependencies) == len(set(dependencies))
        assert set(dependencies) <= available
        available.add(name)
