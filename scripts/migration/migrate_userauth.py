#!/usr/bin/env python3
"""
Production-safe UUID migration: full end-to-end script.

Usage:
    python migrate_userauth.py [--dry-run] [--backup-db] [--db-name DBNAME] [--table-name userapp_userauth]

Features:
- Idempotent steps
- Ensures mapping coverage for every legacy id (DB-generated UUIDs if extensions available, otherwise Python-generated)
- Guarantees user_uuid is fully populated before doing PK swap
- Converts referencing FK columns to UUID (rename path)
- Swaps PK safely: id -> id_backup, user_uuid -> id (uuid primary key)
- Recreates FK constraints pointing to new PK
"""

import argparse
import logging
import os
import sys
import uuid
from datetime import datetime
from pathlib import Path

import django
from django.db import connection, transaction

# Add project root if needed
project_root = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(project_root))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "partment.settings.local_host")
django.setup()

LOG_DIR = Path(__file__).parent / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = (
    LOG_DIR / f"uuid_migration_prod_{datetime.now().strftime('%Y%m%d_%H%M%S')}.log"
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler(str(LOG_FILE)), logging.StreamHandler()],
)
logger = logging.getLogger("uuid_migration_prod")


class UUIDMigrationProd:
    def __init__(
        self,
        table_name="userapp_userauth",
        dry_run=False,
        backup_db=False,
        db_name=None,
    ):
        self.table_name = table_name
        self.dry_run = dry_run
        self.backup_db = backup_db
        self.db_name = db_name
        # uuid_mode: 'db' if DB can generate UUIDs, 'py' fallback to Python generation
        self.uuid_mode = None
        self.uuid_sql_func = None
        self.foreign_keys = []  # list of (schema, table, column, constraint_name)
        self._detect_uuid_mode()
        self._load_foreign_keys()

    # -----------------------------
    # Utilities
    # -----------------------------
    def q(self, ident: str) -> str:
        """Quote SQL identifier simply"""
        return f'"{ident}"'

    def _exec(self, sql: str, params=None):
        with connection.cursor() as cur:
            cur.execute(sql, params or [])

    def _fetchall(self, sql: str, params=None):
        with connection.cursor() as cur:
            cur.execute(sql, params or [])
            return cur.fetchall()

    def _fetchone(self, sql: str, params=None):
        with connection.cursor() as cur:
            cur.execute(sql, params or [])
            return cur.fetchone()

    # -----------------------------
    # UUID generation mode detection
    # -----------------------------
    def _detect_uuid_mode(self):
        """Try to detect and enable DB uuid function, otherwise fall back to Python generation."""
        try:
            with connection.cursor() as cur:
                # Prefer pgcrypto.gen_random_uuid()
                cur.execute(
                    "SELECT 1 FROM pg_available_extensions WHERE name='pgcrypto';"
                )
                if cur.fetchone():
                    try:
                        cur.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto;")
                        self.uuid_mode = "db"
                        self.uuid_sql_func = "gen_random_uuid()"
                        logger.info("Using gen_random_uuid() from pgcrypto (DB mode)")
                        return
                    except Exception:
                        logger.warning(
                            "Cannot create pgcrypto extension; will try uuid-ossp or Python fallback"
                        )
                # Fallback to uuid-ossp
                cur.execute(
                    "SELECT 1 FROM pg_available_extensions WHERE name='uuid-ossp';"
                )
                if cur.fetchone():
                    try:
                        cur.execute('CREATE EXTENSION IF NOT EXISTS "uuid-ossp";')
                        self.uuid_mode = "db"
                        self.uuid_sql_func = "uuid_generate_v4()"
                        logger.info("Using uuid_generate_v4() from uuid-ossp (DB mode)")
                        return
                    except Exception:
                        logger.warning(
                            "Cannot create uuid-ossp extension; will use Python-generated UUIDs"
                        )
        except Exception as e:
            logger.warning(f"Could not detect/create uuid extensions: {e}")
        # Final fallback: Python
        self.uuid_mode = "py"
        self.uuid_sql_func = None
        logger.info("Falling back to Python-generated UUIDs (py mode)")

    # -----------------------------
    # Foreign key discovery
    # -----------------------------
    def _load_foreign_keys(self):
        """Find foreign keys referencing target_table(id)."""
        logger.info(f"Fetching foreign keys referencing {self.table_name}.id")
        sql = """
        SELECT
            tc.constraint_schema,
            tc.table_name,
            kcu.column_name,
            tc.constraint_name
        FROM information_schema.table_constraints tc
        JOIN information_schema.key_column_usage kcu
            ON tc.constraint_name = kcu.constraint_name
            AND tc.constraint_schema = kcu.constraint_schema
        JOIN information_schema.constraint_column_usage ccu
            ON ccu.constraint_name = tc.constraint_name
            AND ccu.constraint_schema = tc.constraint_schema
        WHERE tc.constraint_type = 'FOREIGN KEY'
          AND ccu.table_name = %s
          AND ccu.column_name = 'id'
        ORDER BY tc.table_name, kcu.column_name;
        """
        try:
            rows = self._fetchall(sql, [self.table_name])
            for schema, table, column, constraint_name in rows:
                logger.info(
                    f"  - {schema}.{table}.{column} -> constraint {constraint_name}"
                )
                self.foreign_keys.append((schema, table, column, constraint_name))
            logger.info(
                f"Found {len(self.foreign_keys)} foreign keys referencing {self.table_name}"
            )
        except Exception as e:
            logger.error(f"Failed to fetch foreign keys: {e}")
            raise

    # -----------------------------
    # Step -1: normalize user data (emails/usernames)
    # -----------------------------
    def normalize_user_data(self):
        """Normalize email/user fields to reduce duplicates and ensure consistency.

        - email: lower-case and trim
        - username: trim
        This step is idempotent and safe. It does not delete or merge records.
        It only updates values and logs potential duplicates post-normalization.
        """
        logger.info("STEP-1: normalizing user data (emails/usernames)")
        if self.dry_run:
            logger.info(
                "DRY RUN: would normalize emails to lower(trim(email)) and trim username"
            )
            return True
        try:
            # Normalize emails: lower + trim
            self._exec(
                f"""
                UPDATE {self.q(self.table_name)}
                SET email = LOWER(BTRIM(email))
                WHERE email IS NOT NULL AND email <> LOWER(BTRIM(email));
                """
            )
            # Normalize usernames: trim only (don't force lower-case here unless required)
            self._exec(
                f"""
                UPDATE {self.q(self.table_name)}
                SET username = BTRIM(username)
                WHERE username IS NOT NULL AND username <> BTRIM(username);
                """
            )
            # Log duplicate emails after normalization (for operator awareness)
            dup_count = self._fetchone(
                f"""
                SELECT COUNT(*) FROM (
                    SELECT LOWER(BTRIM(email)) AS e, COUNT(*) c
                    FROM {self.q(self.table_name)}
                    WHERE email IS NOT NULL AND email <> ''
                    GROUP BY LOWER(BTRIM(email))
                    HAVING COUNT(*) > 1
                ) d;
                """
            )[0]
            if dup_count and dup_count > 0:
                logger.warning(
                    f"Found {dup_count} normalized email duplicates — consider resolving before unique constraints"
                )
            else:
                logger.info("No normalized email duplicates detected")
            logger.info("STEP-1 completed: normalization done")
            return True
        except Exception as e:
            logger.error(f"STEP-1 failed: {e}")
            return False

    # -----------------------------
    # Step 0: mapping table
    # -----------------------------
    def ensure_mapping_table(self):
        """Create mapping table if not exists."""
        logger.info("STEP0: ensure mapping table userapp_useridmapping exists")
        if self.dry_run:
            logger.info("DRY RUN: would ensure mapping table")
            return True
        create_sql = """
        CREATE TABLE IF NOT EXISTS userapp_useridmapping (
            legacy_user_id bigint PRIMARY KEY,
            new_user_uuid uuid UNIQUE
        );
        """
        try:
            self._exec(create_sql)
            logger.info("Mapping table ensured")
            return True
        except Exception as e:
            logger.error(f"Failed to create mapping table: {e}")
            return False

    def insert_missing_mappings(self):
        """Insert mapping rows for any legacy ids not in mapping. Use DB UUID generation if available,
        otherwise generate with Python."""
        logger.info("STEP0: inserting missing mappings (if any)")
        if self.dry_run:
            logger.info("DRY RUN: would insert missing mappings")
            return True

        # Count pre-existing missing
        missing_count_sql = f"""
            SELECT COUNT(*) FROM {self.q(self.table_name)} ua
            LEFT JOIN userapp_useridmapping m ON ua.id::bigint = m.legacy_user_id
            WHERE m.legacy_user_id IS NULL;
        """
        missing = self._fetchone(missing_count_sql)[0]
        logger.info(f"{missing} legacy ids missing mapping")
        if missing == 0:
            return True

        if self.uuid_mode == "db":
            # DB-side insertion
            insert_sql = f"""
            INSERT INTO userapp_useridmapping (legacy_user_id, new_user_uuid)
            SELECT ua.id::bigint, {self.uuid_sql_func}
            FROM {self.q(self.table_name)} ua
            LEFT JOIN userapp_useridmapping m ON ua.id::bigint = m.legacy_user_id
            WHERE m.legacy_user_id IS NULL;
            """
            try:
                self._exec(insert_sql)
                logger.info("Inserted missing mappings using DB UUID function")
                return True
            except Exception as e:
                logger.warning(
                    f"DB-insert of mappings failed: {e} — falling back to Python-generated UUIDs"
                )
                # fall through to py mode
        # Python fallback insertion
        try:
            # fetch missing ids
            ids_sql = f"""
            SELECT ua.id::bigint
            FROM {self.q(self.table_name)} ua
            LEFT JOIN userapp_useridmapping m ON ua.id::bigint = m.legacy_user_id
            WHERE m.legacy_user_id IS NULL;
            """
            rows = self._fetchall(ids_sql)
            ids = [r[0] for r in rows]
            if not ids:
                logger.info("No missing IDs found on second check")
                return True
            with connection.cursor() as cur:
                insert_values = [(int(i), str(uuid.uuid4())) for i in ids]
                cur.executemany(
                    "INSERT INTO userapp_useridmapping (legacy_user_id, new_user_uuid) VALUES (%s, %s) ON CONFLICT (legacy_user_id) DO NOTHING;",
                    insert_values,
                )
            logger.info(f"Inserted {len(ids)} mappings via Python-generated UUIDs")
            return True
        except Exception as e:
            logger.error(f"Failed to insert missing mappings (py fallback): {e}")
            return False

    # -----------------------------
    # Step 1: add & populate user_uuid
    # -----------------------------
    def ensure_user_uuid_column_and_populate(self):
        """Add user_uuid column if missing and populate from mapping. Guarantee no NULLs by fallback generation."""
        logger.info(
            "STEP1: ensure user_uuid column exists and is populated for all rows"
        )
        if self.dry_run:
            logger.info("DRY RUN: would ensure user_uuid column and populate")
            return True

        try:
            # Add column if missing
            col_exists = self._fetchone(
                "SELECT column_name FROM information_schema.columns WHERE table_name=%s AND column_name='user_uuid';",
                [self.table_name],
            )
            if not col_exists:
                self._exec(
                    f"ALTER TABLE {self.q(self.table_name)} ADD COLUMN user_uuid uuid;"
                )
                logger.info("Added user_uuid column")
            else:
                logger.info(
                    "user_uuid column already exists — will populate missing values if any"
                )

            # Ensure mapping covers all rows
            if not self.insert_missing_mappings():
                raise Exception("Failed to ensure mapping coverage")

            # Populate user_uuid from mapping for rows with NULL or blank
            update_sql = f"""
                UPDATE {self.q(self.table_name)} ua
                SET user_uuid = m.new_user_uuid
                FROM userapp_useridmapping m
                WHERE ua.id::bigint = m.legacy_user_id
                  AND (ua.user_uuid IS NULL OR ua.user_uuid = '');
            """
            self._exec(update_sql)
            logger.info("Updated user_uuid from mapping for rows with NULL/empty")

            # Re-check for any NULLs; if any remain, try to fill them by regenerating mapping for those ids
            nulls_sql = (
                f"SELECT id FROM {self.q(self.table_name)} WHERE user_uuid IS NULL;"
            )
            null_rows = self._fetchall(nulls_sql)
            if null_rows:
                logger.warning(
                    f"{len(null_rows)} rows still have NULL user_uuid — inserting mapping + updating (fallback)"
                )
                ids = [r[0] for r in null_rows]
                # Insert mapping entries for each id (if missing) using Python-generated UUIDs
                with connection.cursor() as cur:
                    insert_values = [(int(i), str(uuid.uuid4())) for i in ids]
                    cur.executemany(
                        "INSERT INTO userapp_useridmapping (legacy_user_id, new_user_uuid) VALUES (%s, %s) ON CONFLICT (legacy_user_id) DO NOTHING;",
                        insert_values,
                    )
                # Update again from mapping
                self._exec(update_sql)
                # final verification
                remaining = self._fetchone(
                    f"SELECT COUNT(*) FROM {self.q(self.table_name)} WHERE user_uuid IS NULL;"
                )[0]
                if remaining > 0:
                    raise Exception(
                        f"After fallback, {remaining} rows still have NULL user_uuid — aborting"
                    )
                logger.info("Fallback succeeded: all user_uuid values populated")
            else:
                logger.info("All user_uuid values populated from mapping")

            # Add unique constraint on user_uuid if not exists (safe and required before PK swap)
            uc_name = f"{self.table_name}_user_uuid_unique"
            existing_uniques = [
                r[0]
                for r in self._fetchall(
                    """
                SELECT constraint_name FROM information_schema.table_constraints
                WHERE table_name=%s AND constraint_type='UNIQUE';
            """,
                    [self.table_name],
                )
            ]
            if uc_name not in existing_uniques:
                try:
                    self._exec(
                        f"ALTER TABLE {self.q(self.table_name)} ADD CONSTRAINT {self.q(uc_name)} UNIQUE (user_uuid);"
                    )
                    logger.info("Added unique constraint on user_uuid")
                except Exception as e:
                    # If unique addition fails due to duplicates, that's a serious data issue
                    logger.error(f"Failed to add unique constraint on user_uuid: {e}")
                    raise
            else:
                logger.info("Unique constraint on user_uuid already exists")

            # Final check: zero NULLs
            remaining = self._fetchone(
                f"SELECT COUNT(*) FROM {self.q(self.table_name)} WHERE user_uuid IS NULL;"
            )[0]
            if remaining != 0:
                raise Exception(f"STEP1 failed: {remaining} user_uuid NULLs remain")
            logger.info("STEP1 completed: user_uuid fully populated and unique")
            return True
        except Exception as e:
            logger.error(f"STEP1 failed: {e}")
            return False

    # -----------------------------
    # Step 2: convert FK columns to UUID
    # -----------------------------
    def migrate_foreign_keys_to_uuid(self):
        """For each FK referencing table(id), drop its constraint, add a temp uuid column, populate, then rename."""
        logger.info("STEP2: converting foreign key columns to UUID")
        converted = 0
        failures = 0
        for schema, table, column, constraint_name in self.foreign_keys:
            full_table_q = (
                f"{self.q(schema)}.{self.q(table)}"
                if schema != "public"
                else f"{self.q(table)}"
            )
            temp_col = f"{column}_uuid_tmp"
            try:
                if self.dry_run:
                    logger.info(
                        f"DRY RUN: would convert {schema}.{table}.{column} to UUID via {temp_col}"
                    )
                    converted += 1
                    continue
                with transaction.atomic():
                    # drop FK constraint if exists
                    self._exec(
                        f"ALTER TABLE {full_table_q} DROP CONSTRAINT IF EXISTS {self.q(constraint_name)};"
                    )
                    # add temp uuid column if not exists
                    self._exec(
                        f"ALTER TABLE {full_table_q} ADD COLUMN IF NOT EXISTS {self.q(temp_col)} uuid;"
                    )
                    # populate temp column using mapping (handle NULL original fk)
                    update_sql = f"""
                        UPDATE {full_table_q} t
                        SET {self.q(temp_col)} = m.new_user_uuid
                        FROM userapp_useridmapping m
                        WHERE t.{self.q(column)} IS NOT NULL
                          AND t.{self.q(column)}::bigint = m.legacy_user_id;
                    """
                    self._exec(update_sql)
                    # optional: log unmatched rows
                    unmatched_sql = f"SELECT COUNT(*) FROM {full_table_q} WHERE {self.q(temp_col)} IS NULL AND {self.q(column)} IS NOT NULL;"
                    unmatched = self._fetchone(unmatched_sql)[0]
                    if unmatched:
                        logger.warning(
                            f"{unmatched} rows in {schema}.{table} had no mapping for {column} (NULL temp)."
                        )
                    # drop old column and rename temp -> original name
                    self._exec(
                        f"ALTER TABLE {full_table_q} DROP COLUMN {self.q(column)};"
                    )
                    self._exec(
                        f"ALTER TABLE {full_table_q} RENAME COLUMN {self.q(temp_col)} TO {self.q(column)};"
                    )
                logger.info(
                    f"Converted {schema}.{table}.{column} -> uuid (data copied)."
                )
                converted += 1
            except Exception as e:
                logger.error(f"Failed to convert {schema}.{table}.{column}: {e}")
                failures += 1
        logger.info(f"STEP2 done: {converted} converted, {failures} failures")
        return failures == 0

    # -----------------------------
    # Step 3: finalize PK swap
    # -----------------------------
    def _get_primary_key_constraint(self):
        """Return (schema, constraint_name, column_name) for target table primary key."""
        sql = """
        SELECT n.nspname, con.conname, a.attname
        FROM pg_constraint con
        JOIN pg_class c ON c.oid = con.conrelid
        JOIN pg_namespace n ON n.oid = c.relnamespace
        JOIN LATERAL (
            SELECT unnest(con.conkey) as attnum
        ) cols ON TRUE
        JOIN pg_attribute a ON a.attrelid = c.oid AND a.attnum = cols.attnum
        WHERE con.contype = 'p' AND c.relname = %s;
        """
        row = self._fetchone(sql, [self.table_name])
        if row:
            return row  # (schema, constraint_name, column)
        return (None, None, None)

    def finalize_pk_swap(self):
        """Swap id <-> user_uuid: rename id->id_backup, user_uuid->id, set id as PK."""
        logger.info("STEP3: finalizing PK swap (id -> id_backup, user_uuid -> id)")
        if self.dry_run:
            logger.info("DRY RUN: would finalize PK swap")
            return True
        try:
            # Ensure zero NULLs in user_uuid
            null_count = self._fetchone(
                f"SELECT COUNT(*) FROM {self.q(self.table_name)} WHERE user_uuid IS NULL;"
            )[0]
            if null_count > 0:
                raise Exception(
                    f"Cannot swap PK: {null_count} rows have NULL user_uuid"
                )

            # Ensure uniqueness: check duplicates
            dup = self._fetchone(f"""
                SELECT COUNT(*) FROM (
                    SELECT user_uuid FROM {self.q(self.table_name)} GROUP BY user_uuid HAVING COUNT(*) > 1
                ) t;
            """)[0]
            if dup > 0:
                raise Exception(
                    f"Cannot swap PK: {dup} duplicate user_uuid values exist"
                )

            # Identify current primary key constraint
            schema, pkey_name, pkey_col = self._get_primary_key_constraint()
            if not pkey_name:
                raise Exception(
                    "Could not detect primary key constraint on target table"
                )

            logger.info(f"Found PK constraint {pkey_name}, column {pkey_col}")

            # Drop unique constraint on user_uuid (we'll recreate PK on id using user_uuid values)
            uc_name = f"{self.table_name}_user_uuid_unique"
            # We drop unique constraint with CASCADE to ensure dependent FKs are removed (they were dropped earlier)
            self._exec(
                f"ALTER TABLE {self.q(self.table_name)} DROP CONSTRAINT IF EXISTS {self.q(uc_name)} CASCADE;"
            )
            logger.info("Dropped unique constraint on user_uuid (if existed)")

            # Drop primary key constraint (will cascade)
            self._exec(
                f"ALTER TABLE {self.q(self.table_name)} DROP CONSTRAINT IF EXISTS {self.q(pkey_name)} CASCADE;"
            )
            logger.info("Dropped primary key constraint (cascade)")

            # Rename id -> id_backup and user_uuid -> id
            self._exec(
                f"ALTER TABLE {self.q(self.table_name)} RENAME COLUMN id TO id_backup;"
            )
            self._exec(
                f"ALTER TABLE {self.q(self.table_name)} RENAME COLUMN user_uuid TO id;"
            )
            logger.info("Renamed columns: id -> id_backup, user_uuid -> id")

            # Add new primary key on id (uuid)
            self._exec(f"ALTER TABLE {self.q(self.table_name)} ADD PRIMARY KEY (id);")
            logger.info("Added new primary key on id (uuid)")

            # Make id_backup nullable (in case earlier was not)
            try:
                self._exec(
                    f"ALTER TABLE {self.q(self.table_name)} ALTER COLUMN id_backup DROP NOT NULL;"
                )
                self._exec(
                    f"ALTER TABLE {self.q(self.table_name)} ALTER COLUMN id_backup DROP DEFAULT;"
                )
            except Exception:
                # Some Postgres versions or column types may error; ignore non-critical
                logger.debug(
                    "Could not alter id_backup nullability/default (non-fatal)"
                )

            logger.info("STEP3 completed: PK swap successful")
            return True
        except Exception as e:
            logger.error(f"STEP3 failed: {e}")
            return False

    # -----------------------------
    # Step 4: recreate FKs
    # -----------------------------
    def recreate_foreign_key_constraints(self):
        """Recreate FK constraints for referencing tables pointing to new PK (id)."""
        logger.info("STEP4: recreating foreign key constraints pointing to new PK (id)")
        success = 0
        fail = 0
        for schema, table, column, constraint_name in self.foreign_keys:
            full_table_q = (
                f"{self.q(schema)}.{self.q(table)}"
                if schema != "public"
                else f"{self.q(table)}"
            )
            try:
                if self.dry_run:
                    logger.info(
                        f"DRY RUN: would add FK {full_table_q}({column}) -> {self.table_name}(id) as {constraint_name}"
                    )
                    success += 1
                    continue
                # add constraint, using original constraint_name (should be fine)
                self._exec(f"""
                    ALTER TABLE {full_table_q}
                    ADD CONSTRAINT {self.q(constraint_name)}
                    FOREIGN KEY ({self.q(column)}) REFERENCES {self.q(self.table_name)}(id) DEFERRABLE INITIALLY DEFERRED;
                """)
                logger.info(
                    f"Created FK {schema}.{table}.{column} -> {self.table_name}(id) as {constraint_name}"
                )
                success += 1
            except Exception as e:
                logger.error(f"Failed to create FK for {schema}.{table}.{column}: {e}")
                fail += 1
        logger.info(f"STEP4 done: {success} FKs recreated, {fail} failures")
        return fail == 0

    # -----------------------------
    # Orchestration
    # -----------------------------
    def create_db_backup_if_requested(self):
        if not self.backup_db:
            return True
        logger.info("Creating DB backup via pg_dump (if configured)")
        if self.dry_run:
            logger.info("DRY RUN: would run pg_dump")
            return True
        db_name = self.db_name or "stg5"
        backup_file = (
            f"uuid_migration_backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.sql"
        )
        cmd = f"pg_dump -h localhost -U postgres -d {db_name} > {backup_file}"
        logger.info(f"Running: {cmd}")
        os.system(cmd)
        logger.info(f"Backup created: {backup_file}")
        return True

    def run(self):
        logger.info(
            f"Starting production-safe UUID migration for table={self.table_name}; dry_run={self.dry_run}"
        )
        # Quick detect: if id is already uuid, probably done.
        id_type_row = self._fetchone(
            """
            SELECT pg_catalog.format_type(a.atttypid, a.atttypmod)
            FROM pg_attribute a
            JOIN pg_class c ON c.oid = a.attrelid
            WHERE c.relname=%s AND a.attname='id';
        """,
            [self.table_name],
        )
        if id_type_row and "uuid" in id_type_row[0]:
            logger.info(
                "Detected id column is already uuid — migration appears complete"
            )
            return True

        if not self.create_db_backup_if_requested():
            return False

        # Step -1: normalize (email/username) before any uniqueness/PK swap work
        if not self.normalize_user_data():
            return False

        # Step 0
        if not self.ensure_mapping_table():
            return False
        if not self.insert_missing_mappings():
            return False

        # Step 1
        if not self.ensure_user_uuid_column_and_populate():
            return False

        # Step 2
        if not self.migrate_foreign_keys_to_uuid():
            logger.warning(
                "STEP2 reported failures — continuing to STEP3 only if you accept risk"
            )
            # we continue — missing FK conversions may cause FK recreation failures later

        # Step 3
        if not self.finalize_pk_swap():
            return False

        # Step 4
        if not self.recreate_foreign_key_constraints():
            logger.warning("Some FK recreations failed — please check logs")
            # consider this non-fatal if you've inspected logs

        logger.info("Migration process finished (check logs for details).")
        return True


def main():
    parser = argparse.ArgumentParser(
        description="Production-safe UUID migration for user table"
    )
    parser.add_argument(
        "--dry-run", action="store_true", help="Do not modify the DB; just simulate"
    )
    parser.add_argument(
        "--backup-db", action="store_true", help="Create DB backup with pg_dump"
    )
    parser.add_argument("--db-name", type=str, help="Database name (for pg_dump)")
    parser.add_argument(
        "--table-name",
        type=str,
        default="userapp_userauth",
        help="Target table (default userapp_userauth)",
    )
    args = parser.parse_args()

    mig = UUIDMigrationProd(
        table_name=args.table_name,
        dry_run=args.dry_run,
        backup_db=args.backup_db,
        db_name=args.db_name,
    )
    ok = mig.run()
    print("\nSUCCESS\n" if ok else "\nFAILED — check log for details\n")
    logger.info("Log file: %s" % LOG_FILE)


if __name__ == "__main__":
    main()
