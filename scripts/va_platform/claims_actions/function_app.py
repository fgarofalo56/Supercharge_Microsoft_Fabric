"""Fabric user data functions for the claims supervisor worklist.

Demo built with synthetic data. Not an official U.S. Department of Veterans
Affairs system and not endorsed by VA.

Three actions a claims supervisor can take from a Power BI report button:
escalate a claim, reassign it to another processing center, or add a note.
Every function returns a string (required for data function buttons), validates
its inputs with ``fn.UserThrownError``, and uses parameterized SQL only.
The SQL database connection alias ``vaclaimsops`` is wired to the
``sqldb_va_claims_ops`` item by the deploy script.
"""

# ruff: noqa: N802, N803
# camelCase function and parameter names are what the Power BI button shows.

import logging
import re

import fabric.functions as fn

udf = fn.UserDataFunctions()

CLAIM_ID_PATTERN = re.compile(r"^CLM-\d{4,12}$")
MAX_TEXT = 500


def _clean_claim_id(claimId: str) -> str:
    value = (claimId or "").strip().upper()
    if not CLAIM_ID_PATTERN.match(value):
        raise fn.UserThrownError(
            "Pick a claim first: the claim id looks like CLM-100000.",
            {"claimId": claimId},
        )
    return value


def _clean_text(value: str, label: str, required: bool = True) -> str:
    text = (value or "").strip()
    if required and not text:
        raise fn.UserThrownError(f"{label} is required.")
    if len(text) > MAX_TEXT:
        raise fn.UserThrownError(f"{label} must be {MAX_TEXT} characters or fewer.")
    return text


def _actor(ctx) -> str:
    """Name of the signed-in user, or a neutral label when unavailable."""
    try:
        return str(ctx.executing_user.get("PreferredUsername") or "report user")
    except Exception:
        return "report user"


def _claim_exists(cursor, claim_id: str) -> bool:
    cursor.execute("SELECT 1 FROM dbo.claim_worklist WHERE claim_id = ?", (claim_id,))
    return cursor.fetchone() is not None


@udf.connection(argName="sqlDB", alias="vaclaimsops")
@udf.context(argName="ctx")
@udf.function()
def escalateClaim(
    sqlDB: fn.FabricSqlConnection,
    ctx: fn.UserDataFunctionContext,
    claimId: str,
    reason: str,
) -> str:
    """Escalate a pending claim to the next review level."""
    claim_id = _clean_claim_id(claimId)
    why = _clean_text(reason, "A reason")
    try:
        conn = sqlDB.connect()
        cursor = conn.cursor()
        if not _claim_exists(cursor, claim_id):
            raise fn.UserThrownError(f"Claim {claim_id} was not found on the worklist.")
        cursor.execute(
            "INSERT INTO dbo.claim_actions (claim_id, action, detail, actor) "
            "VALUES (?, 'escalate', ?, ?)",
            (claim_id, why, _actor(ctx)),
        )
        cursor.execute(
            "UPDATE dbo.claim_worklist SET status = 'Escalated', "
            "last_action_at = SYSUTCDATETIME() WHERE claim_id = ?",
            (claim_id,),
        )
        conn.commit()
        cursor.close()
        conn.close()
        return f"Claim {claim_id} was escalated. Reason recorded: {why}"
    except fn.UserThrownError:
        raise
    except Exception:
        logging.exception("escalateClaim failed")
        return (
            "The escalation could not be saved right now. Please try again in a moment."
        )


@udf.connection(argName="sqlDB", alias="vaclaimsops")
@udf.context(argName="ctx")
@udf.function()
def reassignClaim(
    sqlDB: fn.FabricSqlConnection,
    ctx: fn.UserDataFunctionContext,
    claimId: str,
    targetCenter: str,
    note: str,
) -> str:
    """Move a pending claim to another processing center."""
    claim_id = _clean_claim_id(claimId)
    center = _clean_text(targetCenter, "A target center")
    detail = _clean_text(note, "A note", required=False)
    try:
        conn = sqlDB.connect()
        cursor = conn.cursor()
        if not _claim_exists(cursor, claim_id):
            raise fn.UserThrownError(f"Claim {claim_id} was not found on the worklist.")
        cursor.execute(
            "SELECT TOP (1) network_id FROM dbo.claim_worklist WHERE center_name = ?",
            (center,),
        )
        row = cursor.fetchone()
        if row is None:
            raise fn.UserThrownError(
                f"'{center}' is not a processing center on this worklist."
            )
        cursor.execute(
            "INSERT INTO dbo.claim_actions (claim_id, action, detail, target_center, actor) "
            "VALUES (?, 'reassign', ?, ?, ?)",
            (claim_id, detail, center, _actor(ctx)),
        )
        cursor.execute(
            "UPDATE dbo.claim_worklist SET center_name = ?, network_id = ?, "
            "status = 'Reassigned', last_action_at = SYSUTCDATETIME() WHERE claim_id = ?",
            (center, row[0], claim_id),
        )
        conn.commit()
        cursor.close()
        conn.close()
        return f"Claim {claim_id} was reassigned to {center}."
    except fn.UserThrownError:
        raise
    except Exception:
        logging.exception("reassignClaim failed")
        return "The reassignment could not be saved right now. Please try again in a moment."


@udf.connection(argName="sqlDB", alias="vaclaimsops")
@udf.context(argName="ctx")
@udf.function()
def addNote(
    sqlDB: fn.FabricSqlConnection,
    ctx: fn.UserDataFunctionContext,
    claimId: str,
    note: str,
) -> str:
    """Add a free-text note to a claim without changing its status."""
    claim_id = _clean_claim_id(claimId)
    text = _clean_text(note, "A note")
    try:
        conn = sqlDB.connect()
        cursor = conn.cursor()
        if not _claim_exists(cursor, claim_id):
            raise fn.UserThrownError(f"Claim {claim_id} was not found on the worklist.")
        cursor.execute(
            "INSERT INTO dbo.claim_actions (claim_id, action, detail, actor) "
            "VALUES (?, 'note', ?, ?)",
            (claim_id, text, _actor(ctx)),
        )
        cursor.execute(
            "UPDATE dbo.claim_worklist SET last_action_at = SYSUTCDATETIME() "
            "WHERE claim_id = ?",
            (claim_id,),
        )
        conn.commit()
        cursor.close()
        conn.close()
        return f"Note added to claim {claim_id}."
    except fn.UserThrownError:
        raise
    except Exception:
        logging.exception("addNote failed")
        return "The note could not be saved right now. Please try again in a moment."
