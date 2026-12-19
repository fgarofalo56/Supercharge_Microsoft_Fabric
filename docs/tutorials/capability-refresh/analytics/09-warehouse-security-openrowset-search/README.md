# Analytics 09: Warehouse security, OPENROWSET and search

!!! warning "Not executed in Fabric (as of 2026-12-19)"
    Nothing on this page was run in Fabric. The local steps run a **simulation** in plain Python over synthetic files. A pass there says the demo's rules are consistent. It does not show that Fabric behaves this way. One part of the group, reading OneLake paths with OPENROWSET, is in **public preview**.

> **Bundle:** [Analytics](../index.md) | **Rows covered:** 3 (1 public preview) | **Verified against official docs:** 2026-12-19 | **Execution evidence:** not-executed-in-fabric

---

## Business use case

A fictional retailer keeps an accounts table in a Fabric warehouse. Two regional analysts query it and should see only their own region. One of them may read e-mail addresses in clear, the other may not. A third analyst has no grant on the card number column. The retailer also lands weekly sales files in a lakehouse and wants to browse them before loading them, and it runs a small help-center search that mixes vector and keyword matching. All data is synthetic: invented people, `example.com` addresses and 555 phone numbers.

The group lets you read the result of each rule next to the rule, before you touch a tenant.

## Capabilities covered

| Row id | Capability | Availability (2026-12-19) | Official source |
|---|---|---|---|
| `analytics-warehouse-granular-security` | Row-level security, column-level security and dynamic data masking in the warehouse | GA | [Row-level](https://learn.microsoft.com/fabric/data-warehouse/row-level-security), [column-level](https://learn.microsoft.com/fabric/data-warehouse/column-level-security), [masking](https://learn.microsoft.com/fabric/data-warehouse/dynamic-data-masking) |
| `analytics-warehouse-openrowset-onelake` | OPENROWSET over files, including OneLake paths | **Public preview** for OneLake paths | [Learn](https://learn.microsoft.com/fabric/data-warehouse/browse-file-content-with-openrowset) |
| `dm-cosmosdb-search-vector-fulltext-hybrid` | Cosmos DB in Fabric: vector, full-text and hybrid search | GA in the matrix; see the stage note in P-03 | [Full text](https://learn.microsoft.com/fabric/database/cosmos-db/full-text-indexing), [vector](https://learn.microsoft.com/fabric/database/cosmos-db/index-vector-data), [hybrid](https://learn.microsoft.com/fabric/database/cosmos-db/hybrid-search) |

## Prerequisites

| Item | Requirement |
|---|---|
| Capacity / SKU | None for Part A. Part B needs a sandbox warehouse, a lakehouse and a Cosmos DB database in Fabric on a running capacity. |
| Region | Any region that offers the three items. |
| Permissions | Part A needs none. Part B needs the workspace Admin role to create the table, policy and masks, plus two test identities with Viewer access and the grants in P-01. Learn lists Administrator, Member and Contributor as roles that see unmasked data, so test the analysts as users without those roles. |
| Tenant settings | None changed by this demo. |
| Local tools | Python 3.10 or later. The scripts use the standard library only. |

## How this walkthrough is organised

1. Part A runs the local simulation and prints the three result sets.
2. Part B gives the portal steps, one section per row id, with the expected result for each.
3. Part C is the dry-run cloud script. It makes no network call and changes nothing.

There is no mutating cloud step. `--execute` in `cloud_smoke.py` only refuses.

---

## Part A: Local simulation (no Fabric, no network)

Working directory: the repository root. Use any output folder, for example `temp/analytics-09`.

```bash
python scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/generate_sample_inputs.py --out temp/analytics-09
python scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/local_validation.py --inputs temp/analytics-09
```

Expected: the first line is `LOCAL SIMULATION - not executed in Fabric (as of 2026-12-19)`, then three sections, the list of demo assumptions, the table "What Microsoft Learn does not say", three `PASS` lines, `PASS  README mentions all 3 row ids` and exit code 0. The output is identical on every run.

### A1: Security, one query as three people (GA)

The query is `SELECT AccountID, Region, OwnerName, Email, Phone, CreditLimit, OpenedOn, RiskBand FROM sales.Accounts`.

| Who | Rows | What the masked columns show |
|---|---|---|
| North analyst | accounts 1, 2 and 6 (region North) | `XXXX` for the owner, `mXXX@XXXX.com`, `5XXXXXXX`, `0` and `1900-01-01` |
| South analyst, with UNMASK on Email | accounts 3, 4 and 7 (region South) | the same masks, except the e-mail address is clear |
| Workspace Admin | all eight rows | clear values |

The masks equal the examples in the Learn article, and the script asserts each of them: `default()` gives `XXXX`, `0` and `1900-01-01`; `email()` gives `aXXX@XXXX.com`; `partial(1,"XXXXXXX",0)` turns `555.123.1234` into `5XXXXXXX`; `partial(5,"XXXXXXX",0)` gives `555.1XXXXXXX`. The `RiskBand` column uses `random(1, 5)`. The script asserts only that the value is between 1 and 5.

A fourth analyst, with SELECT on every column except `CardNumber`, runs `SELECT *`. The warehouse does not drop the column. It returns an error, and the error is the same for `SELECT CardNumber, AccountID`:

```text
Msg 230, Level 14, State 1, Line 1
The SELECT permission was denied on the column 'CardNumber' of the object 'Accounts', database 'DemoWarehouse', schema 'sales'.
```

The text follows the Learn example. The line number is the demo's.

The predicate lets the Admin see every row because the demo writes it that way. Learn says a security policy applies to all users, including dbo, and that members of Administrator, Member or Contributor see all rows only if the policy allows it.

#### Two documented leaks

Both leaks are on Learn's pages and both are shown here as a warning, with output.

1. A crafted expression that raises an error. The North analyst runs `SELECT 1/(CreditLimit - 31000) FROM sales.Accounts WHERE OwnerName = 'Zed Quillfeather'`. That account is in South. The query fails with a divide-by-zero error, which tells the analyst that a hidden row has a credit limit of exactly 31000. With 30000 the query returns no rows. Learn gives the leak with `1/(SALARY-100000)` and does not say in what order the engine runs the expression and the filter. The demo assumes the expression runs first.
2. A range filter on a masked column. The North analyst filters `CreditLimit > 19999 AND CreditLimit < 20001`. The row for account 2 comes back with `CreditLimit` shown as `0`, and its presence confirms the real value.

Masking limits accidental exposure. It does not stop a user who can run queries from guessing values.

OneLake security works differently. It hides a column from a user who has no access, so the query runs without it. Warehouse column-level security raises Msg 230 instead. For the OneLake side, see [OneLake data security](../../operations/03-onelake-data-security/README.md).

### A2: OPENROWSET over drifting files (public preview on OneLake paths)

!!! warning "Public preview"
    Reading files from OneLake storage with OPENROWSET is in **public preview** (Learn, read 2026-12-19). Reading from Azure Blob Storage or Azure Data Lake Storage is not labelled as preview on the same page. The simulation output repeats this label.

Three CSV files sit in a lakehouse. `sales_2026_03.csv` adds a `promo_code` column, and its `store_code` column changes from whole numbers (`101`) to codes (`N-204`).

Learn says OPENROWSET estimates column types from a sample, that an unrepresentative sample gives unexpected types, and that a `WITH` clause sets the types. It does not give the sample size. The demo takes the first 5 data rows of the first file.

| Step | What the simulation prints |
|---|---|
| Infer from the sample | `store_code` is `int` and `unit_price` is `float` |
| Read files 1 and 2 with that schema | 6 and 4 rows, no error |
| Read file 3 with that schema | fails: `Error converting data type varchar to int in column 'store_code': 'N-204'`; `promo_code` is not returned |
| Read all three with an explicit `WITH` schema | 6, 4 and 4 rows; `promo_code` is `NULL` where a file lacks it |

Learn does not say what happens to a column that is missing from some files or present in only one. The two outcomes above are demo assumptions. The conversion error wording is also the demo's.

The T-SQL that matches the fix:

```sql
SELECT TOP 10 *
FROM OPENROWSET(BULK 'https://onelake.dfs.fabric.microsoft.com/<workspaceId>/<lakehouseId>/Files/latest/sales_2026_03.csv',
                FORMAT = 'CSV',
                HEADER_ROW = TRUE)
WITH (sale_id int,
      region varchar(16),
      units int,
      unit_price decimal(9,2),
      sold_on date,
      store_code varchar(16),
      promo_code varchar(16)
) AS data
```

The Learn example writes `AS data` before `WITH` as well as after it. The form above has one alias, at the end. Check it in a sandbox. The page shows one file path per query, and this walkthrough reads the three files one at a time.

### A3: Vector, full-text and fused ranks (stage: see P-03)

Ten short documents with three-number vectors. The query vector is `[0.9, 0.3, 0.1]` and the terms are `mountain` and `bike`. The simulation prints one table per weighting with the vector rank, the full-text rank and the fused rank side by side.

| Document | Vector rank | Full-text rank | Fused rank, default weights | Fused rank, weights `[2, 1]` |
|---|---|---|---|---|
| d01 | 2 | 1 | 1 | 1 |
| d02 | 4 | 4 | 2 | 4 |
| d03 | 3 | 6 | 3 | 3 |
| d06 | 1 | 9 | 4 | 2 |
| d09 | 8 | 2 | 5 | 5 |
| d05 | 10 | 3 | 6 | 9 |

Document d06 moves from fourth to second place because the vector list now counts double and d06 is first in it. Document d02 moves the other way. In the Learn syntax the weights come last: `RRF(VECTORDISTANCE(...), FULLTEXTSCORE(...), [2, 1])`. The article says that setting `[2, 1]` makes the vector score twice as important as BM25.

The BM25 parameters (k1 = 1.2, b = 0.75), the word-level tokenizer, the fusion formula `weight / (60 + rank)` and its constant are demo assumptions. The constant 60 is the value in the original RRF paper. Learn gives none of them. RRF works only in `ORDER BY RANK` and cannot be projected, so the scores in the table come from the simulation. Fabric would not return them.

Related pages: [Cosmos DB in Fabric](../../../../features/cosmos-db-in-fabric.md) and [RAG patterns](../../../../features/rag-patterns-deep-dive.md), which has its own RRF example.

### What Microsoft Learn does not say

| Topic | Status in the demo |
|---|---|
| OPENROWSET sample size and which files are sampled | Demo assumption: first 5 rows of the first file |
| OPENROWSET type inference rules | Demo assumption: `int`, `float`, `date`, `varchar(8000)` |
| OPENROWSET with a column in only some files | Demo assumption: extra columns are not returned, missing ones read as `NULL` |
| Order of a crafted expression and the row filter | Demo assumption: the expression runs first |
| `random()` values | Seeded in the demo; only the range is asserted |
| BM25 parameters and tokenizing | Demo assumption: k1 = 1.2, b = 0.75, lower-case words |
| RRF formula, constant and default weights | Demo assumption: `weight / (60 + rank)`, 60, equal weights |
| Rank of a document with no keyword match | Demo assumption: after the matches, ties by id |
| Stage of vector and hybrid search | Not stated on the articles; see P-03 |

---

## Part B: Fabric portal walkthrough (manual, not executed)

### P-01. Warehouse granular security (`analytics-warehouse-granular-security`)

**Availability:** GA, checked 2026-12-19. **Execution:** not executed in Fabric. **Minimum role:** workspace Admin to set up, then the two analyst identities.

Learn says the three features apply to the warehouse and the SQL analytics endpoint, that column-level security works only with Microsoft Entra authentication, and that Direct Lake queries on a warehouse fall back to DirectQuery so the rules apply.

**Steps** (sandbox warehouse):

1. Create the table, the mapping table, the predicate function, the security policy and the grants. The simulation prints the same script as `tsql_setup()` in `security_rules.py`:

```sql
CREATE TABLE sales.Accounts (
    AccountID int,
    Region varchar(16),
    OwnerName varchar(100) MASKED WITH (FUNCTION = 'default()'),
    Email varchar(100) MASKED WITH (FUNCTION = 'email()'),
    Phone varchar(12) MASKED WITH (FUNCTION = 'partial(1,"XXXXXXX",0)'),
    CreditLimit int MASKED WITH (FUNCTION = 'default()'),
    OpenedOn date MASKED WITH (FUNCTION = 'default()'),
    RiskBand int MASKED WITH (FUNCTION = 'random(1, 5)'),
    CardNumber char(16) MASKED WITH (FUNCTION = 'default()')
);
GO
CREATE TABLE Security.UserRegion (UserName varchar(100), Region varchar(16));
GO
CREATE FUNCTION Security.tvf_region(@Region AS varchar(16))
    RETURNS TABLE WITH SCHEMABINDING AS
    RETURN SELECT 1 AS ok
    FROM Security.UserRegion AS u
    WHERE u.UserName = USER_NAME() AND u.Region = @Region
       OR USER_NAME() = 'ada.admin@example.com';
GO
CREATE SECURITY POLICY RegionFilter
    ADD FILTER PREDICATE Security.tvf_region(Region) ON sales.Accounts
    WITH (STATE = ON);
GO
-- one GRANT per analyst: every column except CardNumber
GRANT SELECT ON sales.Accounts(AccountID, Region, OwnerName, Email, Phone, CreditLimit, OpenedOn, RiskBand)
    TO [nora.north@example.com];
-- UNMASK on the column is the permission Learn names; confirm this GRANT syntax in the T-SQL reference
GRANT UNMASK ON sales.Accounts(Email) TO [sam.south@example.com];
```

2. Insert the rows from `accounts.csv` and `user_region.csv`. Create the `Security` schema first.
4. Run the query from A1 as each identity.
5. Run `SELECT *` as an analyst without a grant on `CardNumber`.

**Expected observations:** the same as A1. Learn does not give the random mask output, so only its range is comparable.

**Rollback:** drop the security policy, the function, the mapping table and the sandbox table.

### P-02. OPENROWSET over OneLake files (`analytics-warehouse-openrowset-onelake`)

**Availability:** public preview for OneLake paths. **Execution:** not executed in Fabric. **Minimum role:** Contributor on the workspace.

**Steps:**

1. Generate the sample inputs and upload the three files from `openrowset/` to the `Files` section of a sandbox lakehouse.
2. Run the first query from A2 without a `WITH` clause on each file. Run `sp_describe_first_result_set` on a `TOP 0` query to see the estimated types.
3. Run the query with the `WITH` clause on the third file.

**Expected observations:** the estimated types depend on how Fabric samples. The simulation's sample is an assumption, so note what Fabric reports and where it differs.

**Rollback:** delete the uploaded files.

### P-03. Cosmos DB search (`dm-cosmosdb-search-vector-fulltext-hybrid`)

**Availability:** GA in the matrix. **Stage note, read 2026-12-19:** the full-text article states that full text search is generally available. The vector and hybrid articles show no stage label, and neither does the RRF reference. A search index listed the hybrid title with "(Preview)". The article title reads "Hybrid Search in Cosmos DB Database - Microsoft Fabric", without a label. The full-text article marks multi-language support and fuzzy search as early preview. For the stage of hybrid search, treat Learn as not stating it, and confirm it with Microsoft before you quote a stage. The RRF reference also says the function needs enrollment in the Azure Cosmos DB NoSQL full text and vector search features. It does not say whether that applies to Cosmos DB in Fabric. **Execution:** not executed in Fabric.

**Steps:** create a container with a full-text index on `/text` and a vector index on `/vector`, load `search_documents.jsonl`, and run the three queries printed in A3 (vector only, full text only, and RRF with and without `[2, 1]`).

**Expected observations:** the order of documents under the two weightings differs, as in A3. Fabric's exact order may differ because the simulation's scoring is an assumption.

**Rollback:** delete the container.

---

## Part C: Cloud smoke test (dry run only)

Not executed in Fabric. Working directory: the repository root.

1. `python scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/preflight.py` exits 0 only when `FABRIC_TENANT_ID` and `FABRIC_WORKSPACE_ID` are set to GUIDs. It makes no network call.
2. `python scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/cloud_smoke.py` prints the plan and exits 0.
3. `cloud_smoke.py --execute` needs `--scope-file`, and then refuses, because the group has no mutating operation.

### Error recovery

| Symptom | Likely cause | Recovery |
|---|---|---|
| `PREFLIGHT FAILED` | Missing or malformed variable | Set the named variable. Nothing was contacted. |
| `ERROR: missing inputs` (exit 2) | The generator was not run | Run `generate_sample_inputs.py --out <dir>`. |
| Msg 230 for an analyst you meant to allow | A column is missing from the GRANT list | Add the column to the grant. |
| An analyst sees clear values | The identity is an Admin, Member or Contributor, or holds UNMASK or CONTROL | Test with a Viewer who has only SELECT. |

### Cost bounds

The local steps cost nothing. Part B uses a sandbox warehouse, lakehouse and Cosmos DB database on a running capacity for as long as you test.

### Cleanup

Delete the output folder under `temp/`. In Fabric, remove the sandbox objects listed under each rollback.

## Sample inputs

See `scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/sample_inputs/README.md`. Fixtures are in `fixtures/security_cases.json` and `fixtures/search_expected.json`.

## Related

- [Analytics bundle index](../index.md) | [Test plan](TEST_PLAN.md)
- [Warehouse development and recovery](../06-warehouse-development-recovery/README.md)
- [OneLake data security](../../operations/03-onelake-data-security/README.md)
- Scripts: `scripts/demos/fabric-capability-refresh/analytics/warehouse-security-openrowset-search/`
- Coverage matrix: [`fabric-capability-coverage.yaml`](../../../../validation/fabric-capability-coverage.yaml)
