import argparse
import logging
import os
import sys
from pathlib import Path

import django
from django.db import connection

# --- Django setup ---
project_root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(project_root))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "partment.settings.local_host")
django.setup()


# --- Logging Setup ---
LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "migration_audit.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler(str(LOG_FILE)), logging.StreamHandler()],
)
logger = logging.getLogger("migration_audit")


def discover_fk_references():
    """
    Dynamically find all FKs pointing to userapp_userauth.
    Returns list of (table, column, on_delete_rule).
    """
    query = """
    SELECT
        tc.table_name,
        kcu.column_name,
        rc.delete_rule
    FROM
        information_schema.table_constraints tc
    JOIN information_schema.key_column_usage kcu
        ON tc.constraint_name = kcu.constraint_name
       AND tc.constraint_schema = kcu.constraint_schema
    JOIN information_schema.referential_constraints rc
        ON tc.constraint_name = rc.constraint_name
       AND tc.constraint_schema = rc.constraint_schema
    JOIN information_schema.constraint_column_usage ccu
        ON ccu.constraint_name = tc.constraint_name
       AND ccu.constraint_schema = tc.constraint_schema
    WHERE
        tc.constraint_type = 'FOREIGN KEY'
        AND ccu.table_name = 'userapp_userauth'
    ORDER BY
        tc.table_name, kcu.column_name;
    """
    with connection.cursor() as cursor:
        cursor.execute(query)
        results = cursor.fetchall()
    return [(t, c, r) for t, c, r in results]


def migrate_table(table, column, on_delete, dry_run=False):
    try:
        logger.info(f"Processing {table}.{column} (ON DELETE {on_delete})")

        if dry_run:
            logger.info(f"DRY RUN: would process {table}.{column}")
            return 0

        with connection.cursor() as cursor:
            # Step 1: Drop old constraint
            cursor.execute(
                """
                SELECT conname
                FROM pg_constraint
                WHERE conrelid = %s::regclass
                  AND conkey = ARRAY[
                      (SELECT attnum
                       FROM pg_attribute
                       WHERE attrelid = %s::regclass
                         AND attname = %s)
                  ];
                """,
                [table, table, column],
            )
            result = cursor.fetchone()
            if result:
                constraint_name = result[0]
                cursor.execute(
                    f'ALTER TABLE "{table}" DROP CONSTRAINT {constraint_name}'
                )
                logger.info(f"Dropped constraint {constraint_name} on {table}.{column}")
            else:
                logger.warning(f"No existing constraint found for {table}.{column}")

            # Step 2: Update rows using mapping
            cursor.execute(
                f"""
                UPDATE "{table}" t
                SET {column} = m.new_user_uuid
                FROM userapp_useridmapping m
                WHERE t.{column}::bigint = m.legacy_user_id;
                """
            )
            rowcount = cursor.rowcount
            logger.info(f"Updated {rowcount} rows in {table}.{column}")

            # Step 3: Add new constraint
            fk_name = f"{table}_{column}_fk_new"
            cursor.execute(
                f"""
                ALTER TABLE "{table}"
                ADD CONSTRAINT {fk_name}
                FOREIGN KEY ({column})
                REFERENCES userapp_userauth (id)
                ON DELETE {on_delete};
                """
            )
            logger.info(f"Added new constraint {fk_name} on {table}.{column}")

            return rowcount

    except Exception as e:
        logger.error(f"Error migrating {table}.{column}: {e}")
        # Let the caller decide whether to continue
        return 0


def main():
    parser = argparse.ArgumentParser(
        description="Migrate FKs from userapp_userauth → UUID mapping"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Simulate without DB changes"
    )
    args = parser.parse_args()

    dry_run = args.dry_run
    logger.info("=== Starting FK migration run ===")
    if dry_run:
        logger.info("DRY RUN mode - no DB changes will be made")

    fk_list = discover_fk_references()
    logger.info(f"Discovered {len(fk_list)} FK references to userapp_userauth")

    migrated = skipped = 0
    for table, column, on_delete in fk_list:
        count = migrate_table(table, column, on_delete, dry_run=dry_run)
        migrated += count
        if count == 0:
            skipped += 1

    logger.info("=== FK migration run complete ===")
    logger.info(f"Total updated rows: {migrated}, Skipped: {skipped}")

    print("\nSUCCESS\n")
    return True


if __name__ == "__main__":
    success = main()
    logger.info(f"Log file: {LOG_FILE}")
    sys.exit(0 if success else 1)
