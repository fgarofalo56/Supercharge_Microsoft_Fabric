# Inputs for Item 7, collected while Items 1 to 6 merged

## From Item 1 (data agents), read on Learn 2026-12-17

- `intel-data-agent-agent-365-observability` is `ga`, but the article states no stage.
- `intel-data-agent-runtime-standard-and-preview` covers two runtimes. The standard runtime is GA and the preview runtime holds the preview features: split the row or say so in it.
- `intel-data-agent-topics-nl2sql-rows` is `public-preview`. Learn says NL2SQL and topics are GA on the standard runtime, and the Fabric November 2026 post says Advanced NL2SQL is GA. The same post still lists topics for SQL sources as preview.
- `docs/features/data-agents.md` has a "Matrix agrees" column in the table under "Capabilities read on 2026-12-17". Remove that column once the rows are updated.

## From Item 2 (Eventhouse), read on Learn 2026-12-17

- New page for nav and the features index: `docs/features/eventhouse-shortcuts-and-storage.md`.
- Learn states no stage for `intel-eventhouse-capacity-planner-scheduler`, `-onelake-availability`, `-database-and-onelake-shortcuts`, `-query-acceleration-onelake-shortcuts` and `-hot-windows-cold-data`. The rows are `ga` because there is no preview label. No row needs a stage change.
- Update policies on accelerated shortcuts: What's new on Learn says GA (July 2026). The Fabric September 2026 post says preview, and the query acceleration overview says they are not supported. Record this in the conflicts.
