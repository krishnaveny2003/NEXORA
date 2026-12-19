from sqlalchemy import text

from db.session import engine
from logger import get_logger

logger = get_logger(__name__)

# DDL statements run once at startup via CREATE IF NOT EXISTS / ADD COLUMN IF NOT EXISTS.
# Safe to re-run on every boot — idempotent by design.
_MIGRATIONS = [
    # Unique indexes on raw_materials
    (
        "uq_raw_materials_label",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_raw_materials_label "
        "ON raw_materials (raw_material_label)",
    ),
    (
        "uq_raw_materials_name",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_raw_materials_name "
        "ON raw_materials (raw_material_name)",
    ),
    # Composite unique on provider name pair (first+last must be unique together)
    (
        "uq_providers_name_pair",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_providers_name_pair "
        "ON providers (first_name, last_name)",
    ),
    # Optional unique indexes on fiscal fields when present
    (
        "uq_providers_vat_number",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_providers_vat_number "
        "ON providers (vat_number) WHERE vat_number IS NOT NULL",
    ),
    (
        "uq_providers_iban",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_providers_iban "
        "ON providers (iban) WHERE iban IS NOT NULL",
    ),
    (
        "uq_providers_email",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_providers_email "
        "ON providers (email) WHERE email IS NOT NULL",
    ),
    (
        "uq_purchasers_name_pair",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_purchasers_name_pair "
        "ON purchasers (first_name, last_name)",
    ),
    # Index on purchasing status for fast dashboard queries
    (
        "idx_purchasing_status",
        "CREATE INDEX IF NOT EXISTS idx_purchasing_status ON purchasing (status)",
    ),
    # Index on purchasing created_at for date-range streaming
    (
        "idx_purchasing_created_at",
        "CREATE INDEX IF NOT EXISTS idx_purchasing_created_at ON purchasing (created_at DESC)",
    ),
    (
        "uq_raw_materials_barcode",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_raw_materials_barcode "
        "ON raw_materials (barcode)",
    ),
]

_TABLE_CREATIONS = [
    (
        "purchase_invoices",
        """
        CREATE TABLE IF NOT EXISTS purchase_invoices (
            purchase_invoice_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            purchase_invoice_image BYTEA
        )
        """,
    ),
    (
        "purchasers",
        """
        CREATE TABLE IF NOT EXISTS purchasers (
            purchaser_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            first_name VARCHAR(255) NOT NULL,
            last_name VARCHAR(255) NOT NULL
        )
        """,
    ),
]

_COLUMN_ADDITIONS = [
    # Provider fiscal fields — added after initial schema was created
    ("providers", "company_name", "ALTER TABLE providers ADD COLUMN IF NOT EXISTS company_name VARCHAR(255)"),
    ("providers", "email", "ALTER TABLE providers ADD COLUMN IF NOT EXISTS email VARCHAR(255)"),
    ("providers", "phone", "ALTER TABLE providers ADD COLUMN IF NOT EXISTS phone VARCHAR(50)"),
    ("providers", "address", "ALTER TABLE providers ADD COLUMN IF NOT EXISTS address VARCHAR(500)"),
    ("providers", "vat_number", "ALTER TABLE providers ADD COLUMN IF NOT EXISTS vat_number VARCHAR(50)"),
    ("providers", "iban", "ALTER TABLE providers ADD COLUMN IF NOT EXISTS iban VARCHAR(50)"),
    # Purchasing lifecycle fields
    ("purchasing", "notes", "ALTER TABLE purchasing ADD COLUMN IF NOT EXISTS notes VARCHAR(1000)"),
    (
        "purchasing",
        "updated_at",
        "ALTER TABLE purchasing ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ DEFAULT NOW()",
    ),
    (
        "purchasing",
        "status_enum",
        """
        DO $$ BEGIN
            CREATE TYPE purchase_status_enum AS ENUM (
                'pending', 'confirmed', 'received', 'paid', 'cancelled'
            );
        EXCEPTION
            WHEN duplicate_object THEN NULL;
        END $$
        """,
    ),
    (
        "purchasing",
        "status",
        "ALTER TABLE purchasing ADD COLUMN IF NOT EXISTS status purchase_status_enum "
        "NOT NULL DEFAULT 'pending'",
    ),
    (
        "raw_materials",
        "barcode",
        "ALTER TABLE raw_materials ADD COLUMN IF NOT EXISTS barcode VARCHAR(80)",
    ),
    (
        "raw_materials",
        "expiration_date",
        "ALTER TABLE raw_materials ADD COLUMN IF NOT EXISTS expiration_date TIMESTAMPTZ",
    ),
    (
        "purchasing",
        "purchase_invoice_id",
        "ALTER TABLE purchasing ADD COLUMN IF NOT EXISTS purchase_invoice_id UUID "
        "REFERENCES purchase_invoices (purchase_invoice_id)",
    ),
    (
        "purchasing",
        "inventory_notification_id",
        "ALTER TABLE purchasing ADD COLUMN IF NOT EXISTS inventory_notification_id UUID",
    ),
    (
        "purchasing",
        "inventory_notification_status",
        "ALTER TABLE purchasing ADD COLUMN IF NOT EXISTS inventory_notification_status VARCHAR(64)",
    ),
    (
        "purchasing",
        "inventory_id",
        "ALTER TABLE purchasing ADD COLUMN IF NOT EXISTS inventory_id UUID",
    ),
    (
        "purchasing",
        "inventory_lot_id_rename",
        """
        DO $$ BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'purchasing'
                  AND column_name = 'inventory_lot_id'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'purchasing'
                  AND column_name = 'inventory_id'
            ) THEN
                ALTER TABLE purchasing RENAME COLUMN inventory_lot_id TO inventory_id;
            ELSIF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'purchasing'
                  AND column_name = 'inventory_lot_id'
            ) THEN
                UPDATE purchasing
                SET inventory_id = inventory_lot_id
                WHERE inventory_id IS NULL AND inventory_lot_id IS NOT NULL;
                ALTER TABLE purchasing DROP COLUMN inventory_lot_id;
            END IF;
        END $$
        """,
    ),
    (
        "purchasing",
        "purchased_by",
        "ALTER TABLE purchasing ADD COLUMN IF NOT EXISTS purchased_by VARCHAR(255)",
    ),
    (
        "purchasing",
        "created_by",
        "ALTER TABLE purchasing ADD COLUMN IF NOT EXISTS created_by VARCHAR(255)",
    ),
    (
        "purchasing",
        "purchased_by_uuid_to_varchar",
        """
        DO $$ BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'purchasing'
                  AND column_name = 'purchased_by'
                  AND udt_name = 'uuid'
            ) THEN
                ALTER TABLE purchasing
                ALTER COLUMN purchased_by TYPE VARCHAR(255) USING purchased_by::text;
            END IF;
        END $$
        """,
    ),
    (
        "purchasing",
        "created_by_uuid_to_varchar",
        """
        DO $$ BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'purchasing'
                  AND column_name = 'created_by'
                  AND udt_name = 'uuid'
            ) THEN
                ALTER TABLE purchasing
                ALTER COLUMN created_by TYPE VARCHAR(255) USING created_by::text;
            END IF;
        END $$
        """,
    ),
    (
        "purchasing",
        "purchased_by_nullable",
        "ALTER TABLE purchasing ALTER COLUMN purchased_by DROP NOT NULL",
    ),
    (
        "purchasing",
        "created_by_nullable",
        "ALTER TABLE purchasing ALTER COLUMN created_by DROP NOT NULL",
    ),
    (
        "purchasing",
        "expiration_date",
        "ALTER TABLE purchasing ADD COLUMN IF NOT EXISTS expiration_date TIMESTAMPTZ",
    ),
    (
        "purchasing",
        "purchaser_id",
        "ALTER TABLE purchasing ADD COLUMN IF NOT EXISTS purchaser_id UUID "
        "REFERENCES purchasers (purchaser_id)",
    ),
    (
        "purchasing",
        "raw_material_rename",
        """
        DO $$ BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'purchasing'
                  AND column_name = 'raw_material'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'purchasing'
                  AND column_name = 'raw_material_id'
            ) THEN
                ALTER TABLE purchasing RENAME COLUMN raw_material TO raw_material_id;
            END IF;
        END $$
        """,
    ),
    (
        "purchasing",
        "provider_rename",
        """
        DO $$ BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'purchasing'
                  AND column_name = 'provider'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'purchasing'
                  AND column_name = 'provider_id'
            ) THEN
                ALTER TABLE purchasing RENAME COLUMN provider TO provider_id;
            END IF;
        END $$
        """,
    ),
    (
        "purchasing",
        "purchaser_rename",
        """
        DO $$ BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'purchasing'
                  AND column_name = 'purchaser'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'purchasing'
                  AND column_name = 'purchaser_id'
            ) THEN
                ALTER TABLE purchasing RENAME COLUMN purchaser TO purchaser_id;
            ELSIF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'purchasing'
                  AND column_name = 'purchaser'
            ) THEN
                UPDATE purchasing
                SET purchaser_id = purchaser
                WHERE purchaser_id IS NULL AND purchaser IS NOT NULL;
                ALTER TABLE purchasing DROP COLUMN purchaser;
            END IF;
        END $$
        """,
    ),
    (
        "purchasing",
        "drop_purchased_by_varchar",
        """
        DO $$ BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = current_schema()
                  AND table_name = 'purchasing'
                  AND column_name = 'purchased_by'
            ) THEN
                ALTER TABLE purchasing DROP COLUMN purchased_by;
            END IF;
        END $$
        """,
    ),
    (
        "integration_outbox",
        "outbox_status_enum",
        """
        DO $$ BEGIN
            CREATE TYPE outbox_status_enum AS ENUM ('pending', 'sent', 'failed');
        EXCEPTION
            WHEN duplicate_object THEN NULL;
        END $$
        """,
    ),
]

_TABLE_CREATIONS_EXTRA = [
    (
        "integration_outbox",
        """
        CREATE TABLE IF NOT EXISTS integration_outbox (
            outbox_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            event_type VARCHAR(64) NOT NULL,
            aggregate_id UUID NOT NULL,
            payload JSONB NOT NULL,
            status outbox_status_enum NOT NULL DEFAULT 'pending',
            attempts INTEGER NOT NULL DEFAULT 0,
            last_error TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            next_retry_at TIMESTAMPTZ
        )
        """,
    ),
]


def _run_ddl(name: str, ddl: str) -> None:
    """Execute one DDL in its own transaction so a later failure cannot roll back earlier steps."""
    try:
        with engine.begin() as conn:
            conn.execute(text(ddl))
        logger.debug("Ensured schema step: %s", name)
    except Exception as exc:
        logger.warning("Schema step %s failed: %s", name, exc)


def _backfill_raw_material_barcodes() -> None:
    """Set barcode from name for rows created before the column existed."""
    from api.barcode import generate_unique_barcode
    from db.session import SessionLocal
    from models import orm

    session = SessionLocal()
    try:
        rows = (
            session.query(orm.RawMaterial)
            .filter(
                (orm.RawMaterial.barcode.is_(None)) | (orm.RawMaterial.barcode == "")
            )
            .all()
        )
        for row in rows:
            row.barcode = generate_unique_barcode(
                session,
                row.raw_material_name,
                exclude_id=row.raw_material_id,
            )
        if rows:
            session.commit()
            logger.info("Backfilled barcode for %s raw material(s)", len(rows))
    except Exception as exc:
        session.rollback()
        logger.warning("Raw material barcode backfill failed: %s", exc)
    finally:
        session.close()


_NOTIFY_TRIGGER = (
    "notify_purchase_trigger",
    """
    CREATE OR REPLACE FUNCTION notify_purchase_change() RETURNS TRIGGER AS $$
    BEGIN
      PERFORM pg_notify(
        'purchase_events',
        json_build_object(
          'operation_id',     NEW.operation_id::text,
          'raw_material_id',  NEW.raw_material_id::text,
          'unit_price',       NEW.unit_price,
          'quantity',         NEW.quantity,
          'status',           NEW.status::text,
          'event_type',       LOWER(TG_OP)
        )::text
      );
      RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;

    DROP TRIGGER IF EXISTS trg_purchase_notify ON purchasing;
    CREATE TRIGGER trg_purchase_notify
      AFTER INSERT OR UPDATE ON purchasing
      FOR EACH ROW EXECUTE FUNCTION notify_purchase_change();
    """,
)


_HARDENING_MIGRATIONS = [
    ("purchasing.quantity_numeric", """ALTER TABLE purchasing ALTER COLUMN quantity TYPE NUMERIC(18,4) USING quantity::numeric"""),
    ("purchasing.unit_price_numeric", """ALTER TABLE purchasing ALTER COLUMN unit_price TYPE NUMERIC(18,2) USING unit_price::numeric"""),
    ("purchasing.qty_nonneg", """DO $$ BEGIN ALTER TABLE purchasing ADD CONSTRAINT ck_purchasing_qty_nonneg CHECK (quantity >= 0); EXCEPTION WHEN duplicate_object THEN NULL; END $$"""),
    ("raw_materials.is_active", """ALTER TABLE raw_materials ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE"""),
    ("raw_materials.created_at", """ALTER TABLE raw_materials ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
    ("raw_materials.updated_at", """ALTER TABLE raw_materials ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
    ("raw_materials.deleted_at", """ALTER TABLE raw_materials ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ"""),
    ("providers.is_active", """ALTER TABLE providers ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE"""),
    ("providers.created_at", """ALTER TABLE providers ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
    ("providers.updated_at", """ALTER TABLE providers ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
    ("providers.deleted_at", """ALTER TABLE providers ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ"""),
    ("purchasers.is_active", """ALTER TABLE purchasers ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE"""),
    ("purchasers.created_at", """ALTER TABLE purchasers ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
    ("purchasers.updated_at", """ALTER TABLE purchasers ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
    ("purchasers.deleted_at", """ALTER TABLE purchasers ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ"""),
]


def ensure_schema() -> None:
    """Apply column additions and unique indexes idempotently on every startup."""
    for name, ddl in _TABLE_CREATIONS:
        _run_ddl(name, ddl)

    # Drop notify trigger before column renames so the old function body
    # (NEW.raw_material) does not block ALTER TABLE RENAME/DROP.
    _run_ddl(
        "drop_purchase_notify_trigger",
        "DROP TRIGGER IF EXISTS trg_purchase_notify ON purchasing",
    )

    for table, column, ddl in _COLUMN_ADDITIONS:
        _run_ddl(f"{table}.{column}", ddl)

    # Outbox table depends on outbox_status_enum created in _COLUMN_ADDITIONS.
    for name, ddl in _TABLE_CREATIONS_EXTRA:
        _run_ddl(name, ddl)

    for name, ddl in _MIGRATIONS:
        _run_ddl(name, ddl)

    for name, ddl in _HARDENING_MIGRATIONS:
        _run_ddl(name, ddl)

    _backfill_raw_material_barcodes()
    _run_ddl(*_NOTIFY_TRIGGER)
