-- Synthetic VA appeals data built in Azure Databricks (demo). Not an official VA system and not endorsed by VA.
-- Run in a Databricks SQL editor or notebook on a Unity Catalog workspace.
-- If the metastore has no default storage root, CREATE CATALOG fails: create catalog va_showcase in
-- Catalog Explorer on an external location instead, then run the rest of this file.
CREATE CATALOG IF NOT EXISTS va_showcase COMMENT 'Synthetic VA showcase data (demo). Not an official VA system and not endorsed by VA.';
CREATE SCHEMA IF NOT EXISTS va_showcase.appeals COMMENT 'Synthetic appeals pipeline run in Databricks; mirrored into Microsoft Fabric with no copy.';

CREATE OR REPLACE TABLE va_showcase.appeals.offices AS
SELECT * FROM VALUES
  ('RO-01','Bayvale Regional Office','AR','Network 18'),
  ('RO-02','Birchbrook Regional Office','MS','Network 07'),
  ('RO-03','Cranefield Regional Office','WY','Network 07'),
  ('RO-04','Dunecrest Regional Office','NC','Network 04'),
  ('RO-05','Hartcrest Regional Office','AK','Network 14'),
  ('RO-06','Ironhaven Regional Office','OR','Network 03'),
  ('RO-07','Ironridge Regional Office','IN','Network 03'),
  ('RO-08','Maplevale Regional Office','MD','Network 12'),
  ('RO-09','Oakford Regional Office','WI','Network 02'),
  ('RO-10','Ravenford Regional Office','NY','Network 03'),
  ('RO-11','Ravenhaven Regional Office','PA','Network 09'),
  ('RO-12','Ravenvale Regional Office','NJ','Network 05')
AS t(office_id, office_name, state, network_id);

CREATE OR REPLACE TABLE va_showcase.appeals.appeals AS
WITH base AS (
  SELECT id,
    pmod(hash(id, 11), 12) + 1 AS o,
    pmod(hash(id, 13), 100) AS d,
    pmod(hash(id, 17), 100) AS i,
    pmod(hash(id, 19), 100) AS e,
    pmod(hash(id, 23), 100) AS r,
    pmod(hash(id, 29), 1050) AS f,
    pmod(hash(id, 31), 260) AS jitter
  FROM range(24000)
), shaped AS (
  SELECT id,
    concat('RO-', lpad(CAST(o AS STRING), 2, '0')) AS office_id,
    CASE WHEN d < 45 THEN 'Direct Review' WHEN d < 75 THEN 'Evidence Submission' ELSE 'Hearing' END AS docket,
    CASE WHEN i < 38 THEN 'Service connection' WHEN i < 63 THEN 'Increased rating' WHEN i < 75 THEN 'Effective date'
         WHEN i < 85 THEN 'Individual unemployability' WHEN i < 93 THEN 'Pension' ELSE 'Education' END AS issue_type,
    CASE WHEN e < 46 THEN 'Post-9/11' WHEN e < 66 THEN 'Gulf War' WHEN e < 88 THEN 'Vietnam' WHEN e < 95 THEN 'Peacetime' ELSE 'Korea' END AS service_era,
    date_add(DATE'2023-10-01', f) AS filed_date,
    r, jitter, o
  FROM base
), timed AS (
  SELECT *,
    CAST(CASE docket WHEN 'Direct Review' THEN 260 WHEN 'Evidence Submission' THEN 380 ELSE 560 END
         + jitter - 90 + CASE WHEN o IN (8, 11) THEN 140 ELSE 0 END AS INT) AS days_needed
  FROM shaped
)
SELECT
  concat('APL-', lpad(CAST(id AS STRING), 6, '0')) AS appeal_id,
  office_id, docket, issue_type, service_era, filed_date,
  CASE WHEN date_add(filed_date, days_needed) <= DATE'2026-11-30' THEN date_add(filed_date, days_needed) END AS decision_date,
  CASE WHEN date_add(filed_date, days_needed) <= DATE'2026-11-30' THEN 'Decided' ELSE 'Pending' END AS status,
  CASE WHEN date_add(filed_date, days_needed) > DATE'2026-11-30' THEN NULL
       WHEN r < CASE docket WHEN 'Hearing' THEN 44 WHEN 'Evidence Submission' THEN 38 ELSE 31 END THEN 'Granted'
       WHEN r < CASE docket WHEN 'Hearing' THEN 66 WHEN 'Evidence Submission' THEN 64 ELSE 52 END THEN 'Remanded'
       ELSE 'Denied' END AS outcome,
  CASE WHEN date_add(filed_date, days_needed) <= DATE'2026-11-30' THEN days_needed
       ELSE datediff(DATE'2026-11-30', filed_date) END AS days_open,
  docket = 'Hearing' AS hearing_requested,
  'SYNTHETIC' AS data_label
FROM timed;

CREATE OR REPLACE TABLE va_showcase.appeals.gold_appeals_office_scorecard AS
SELECT o.office_id, o.office_name, o.state, o.network_id,
  count(*) AS appeals_filed,
  sum(CASE WHEN a.status = 'Pending' THEN 1 ELSE 0 END) AS appeals_pending,
  sum(CASE WHEN a.status = 'Decided' THEN 1 ELSE 0 END) AS appeals_decided,
  sum(CASE WHEN a.outcome = 'Granted' THEN 1 ELSE 0 END) AS granted,
  sum(CASE WHEN a.outcome = 'Remanded' THEN 1 ELSE 0 END) AS remanded,
  round(avg(CASE WHEN a.status = 'Decided' THEN a.days_open END), 1) AS avg_days_to_decision,
  'SYNTHETIC' AS data_label
FROM va_showcase.appeals.appeals a JOIN va_showcase.appeals.offices o USING (office_id)
GROUP BY o.office_id, o.office_name, o.state, o.network_id;

CREATE OR REPLACE TABLE va_showcase.appeals.gold_appeals_monthly AS
SELECT date_trunc('MONTH', decision_date) AS decision_month, docket,
  count(*) AS decisions,
  sum(CASE WHEN outcome = 'Granted' THEN 1 ELSE 0 END) AS granted,
  sum(CASE WHEN outcome = 'Remanded' THEN 1 ELSE 0 END) AS remanded,
  round(avg(days_open), 1) AS avg_days_to_decision,
  'SYNTHETIC' AS data_label
FROM va_showcase.appeals.appeals
WHERE status = 'Decided'
GROUP BY date_trunc('MONTH', decision_date), docket;

-- Fabric mirroring reads the tables through the identity on the Fabric connection.
-- Replace <fabric-connection-principal> with that user or service principal.
GRANT EXTERNAL USE SCHEMA ON SCHEMA va_showcase.appeals TO `<fabric-connection-principal>`;

SELECT office_name, appeals_pending, appeals_decided, round(100 * granted / appeals_decided, 1) AS grant_pct, avg_days_to_decision
FROM va_showcase.appeals.gold_appeals_office_scorecard ORDER BY avg_days_to_decision DESC;
