-- VA claims supervisor worklist (Act from the report).
-- Demo built with synthetic data. Not an official U.S. Department of Veterans
-- Affairs system and not endorsed by VA. veteran_ref is a synthetic token, not a name.
-- Batches are separated by lines containing only GO; every batch is idempotent.

IF OBJECT_ID('dbo.claim_worklist', 'U') IS NULL
CREATE TABLE dbo.claim_worklist (
    claim_id        varchar(20)   NOT NULL PRIMARY KEY,
    veteran_ref     varchar(24)   NOT NULL,
    center_name     varchar(100)  NOT NULL,
    network_id      varchar(20)   NOT NULL,
    claim_type      varchar(20)   NOT NULL,
    received_date   date          NOT NULL,
    days_pending    int           NOT NULL,
    priority        varchar(20)   NOT NULL,
    status          varchar(20)   NOT NULL DEFAULT 'Pending',
    assigned_to     varchar(100)  NULL,
    last_action_at  datetime2(0)  NULL
);
GO

IF OBJECT_ID('dbo.claim_actions', 'U') IS NULL
CREATE TABLE dbo.claim_actions (
    action_id      int IDENTITY(1,1) NOT NULL PRIMARY KEY,
    claim_id       varchar(20)    NOT NULL,
    action         varchar(20)    NOT NULL
        CONSTRAINT ck_claim_actions_action CHECK (action IN ('escalate', 'reassign', 'note')),
    detail         nvarchar(1000) NULL,
    target_center  varchar(100)   NULL,
    actor          nvarchar(256)  NULL,
    action_at      datetime2(0)   NOT NULL CONSTRAINT df_claim_actions_at DEFAULT SYSUTCDATETIME()
);
GO

CREATE OR ALTER VIEW dbo.v_worklist AS
SELECT
    w.claim_id,
    w.veteran_ref,
    w.center_name,
    w.network_id,
    w.claim_type,
    w.received_date,
    w.days_pending,
    w.priority,
    w.status,
    w.assigned_to,
    w.last_action_at,
    a.action        AS latest_action,
    a.detail        AS latest_detail,
    a.target_center AS latest_target_center,
    a.actor         AS latest_actor,
    a.action_at     AS latest_action_at
FROM dbo.claim_worklist AS w
OUTER APPLY (
    SELECT TOP (1) x.action, x.detail, x.target_center, x.actor, x.action_at
    FROM dbo.claim_actions AS x
    WHERE x.claim_id = w.claim_id
    ORDER BY x.action_at DESC, x.action_id DESC
) AS a;
GO
