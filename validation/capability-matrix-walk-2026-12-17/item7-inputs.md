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

## From Items 3 and 4, read on Learn 2026-12-17

- `dm-database-hub`: the Learn overview says the hub is generally available and Database Agents is in preview. The Fabric September 2026 post says preview, the 2026 review post says GA, and the SQL database in Fabric article still says preview. Decision: GA, from the Learn overview.
- `ops-extensibility-toolkit`: Learn states no stage. The Fabric March 2026 post says "Extensibility (Generally Available)". Learn is the authority here, so the row stays `unconfirmed` and the note names the post.
- `analytics-graphql-api` is `ga` because there is no preview label. The page says so.
- `ops-workspace-cmk-eventhouse-and-byok`: the preview case on Learn is a workspace on a BYOK capacity. The row title names Eventhouse: reword it.
- Not opened: the article behind `dm-database-hub-sql-activator-alerts`.

## From Items 5 and 6, read on Learn 2026-12-17

- New pages for nav and the features index: `docs/features/semantic-model-premium-features.md`, `docs/features/notebook-and-spark-features.md`.
- All seven Premium semantic-model rows are `ga` with no stage stated on Learn. The backup and restore, AAS migration and automatic aggregations articles do not name F SKUs.
- `analytics-spark-autotune`: the article says Runtime 1.2 only. Put that in the row's restriction text.
- `analytics-spark-vscode-extension`: the Docker and web articles were read as search excerpts only.
- `analytics-spark-monitoring-diagnostics`: the overview states no stage, the diagnostic emitter is GA. The advisor, run series, history server and monitoring API articles were not read.
- Blog headings with no row: "Spark Operations Skill (Preview)" and "Fabric Spark Workspace Monitoring (Preview)".
- `docs/features/notebook-resources-environments.md` may still carry an older note that the 100-file limit is unconfirmed. Learn now states 500 MB per folder, 100 MB per file and 100 items.
