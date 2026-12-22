"""Small, additive migrations for existing local SQLite installations."""

from sqlalchemy import inspect
from sqlalchemy.engine import Engine


SQLITE_ADDITIONS = {
    "follow_ups": {
        "attendance_status": "VARCHAR(32) NOT NULL DEFAULT 'PENDING'",
        "checked_in_at": "DATETIME NULL",
        "checked_in_by_user_id": "VARCHAR(36) NULL",
    },
    "message_logs": {
        "is_offline_queued": "BOOLEAN NOT NULL DEFAULT 0",
        "queue_reason": "VARCHAR(64) NULL",
        "retry_count": "INTEGER NOT NULL DEFAULT 0",
        "next_retry_at": "DATETIME NULL",
        "created_at": "DATETIME NOT NULL DEFAULT '1970-01-01 00:00:00'",
        "delivered_at": "DATETIME NULL",
    },
}


def upgrade_schema(engine: Engine) -> list[str]:
    """Add columns introduced after an existing SQLite database was created.

    This intentionally only adds nullable or defaulted columns. Existing rows
    and their identifiers are preserved. ``create_all`` does not alter tables
    that already exist, which otherwise leaves old hospital databases stale.
    """
    if engine.dialect.name != "sqlite":
        return []

    applied: list[str] = []
    with engine.begin() as connection:
        tables = set(inspect(connection).get_table_names())
        for table_name, additions in SQLITE_ADDITIONS.items():
            if table_name not in tables:
                continue
            existing = {column["name"] for column in inspect(connection).get_columns(table_name)}
            for column_name, definition in additions.items():
                if column_name in existing:
                    continue
                connection.exec_driver_sql(
                    f'ALTER TABLE "{table_name}" ADD COLUMN "{column_name}" {definition}'
                )
                applied.append(f"{table_name}.{column_name}")

            # Retain the closest available timestamp for rows that predate
            # created_at; new ORM inserts supply the real creation time.
            if "created_at" in additions and "created_at" not in existing:
                connection.exec_driver_sql(
                    "UPDATE message_logs SET created_at = COALESCE(sent_at, CURRENT_TIMESTAMP) "
                    "WHERE created_at = '1970-01-01 00:00:00'"
                )

    return applied
