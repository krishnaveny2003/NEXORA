from sqlalchemy import text

from db.session import engine
from logger import get_logger

logger = get_logger(__name__)

# Idempotent DDL — safe on every container start.
_MIGRATIONS = [
    (
        "rename_exit_operation_date_to_exit_quantity_date",
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'inventory_history'
                  AND column_name = 'exit_operation_date'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'inventory_history'
                  AND column_name = 'exit_quantity_date'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'inventory_history'
                  AND column_name = 'occurred_at'
            ) THEN
                ALTER TABLE inventory_history
                RENAME COLUMN exit_operation_date TO exit_quantity_date;
            END IF;
        END $$;
        """,
    ),
    (
        "rename_exit_quantity_date_to_occurred_at",
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'inventory_history'
                  AND column_name = 'exit_quantity_date'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'inventory_history'
                  AND column_name = 'occurred_at'
            ) THEN
                ALTER TABLE inventory_history
                RENAME COLUMN exit_quantity_date TO occurred_at;
            END IF;
        END $$;
        """,
    ),
    (
        "rename_inventory_raw_material_to_raw_material_id",
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'inventory'
                  AND column_name = 'raw_material'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'inventory'
                  AND column_name = 'raw_material_id'
            ) THEN
                ALTER TABLE inventory
                RENAME COLUMN raw_material TO raw_material_id;
            END IF;
        END $$;
        """,
    ),
    (
        "rename_notifications_raw_material_to_raw_material_id",
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'inventory_notifications'
                  AND column_name = 'raw_material'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'inventory_notifications'
                  AND column_name = 'raw_material_id'
            ) THEN
                ALTER TABLE inventory_notifications
                RENAME COLUMN raw_material TO raw_material_id;
            END IF;
        END $$;
        """,
    ),
    (
        "inventory_history.reference_type",
        "ALTER TABLE inventory_history ADD COLUMN IF NOT EXISTS reference_type VARCHAR(64)",
    ),
    (
        "inventory_history.reference_id",
        "ALTER TABLE inventory_history ADD COLUMN IF NOT EXISTS reference_id UUID",
    ),
    (
        "idx_inventory_entry_date",
        "CREATE INDEX IF NOT EXISTS idx_inventory_entry_date ON inventory (entry_date)",
    ),
    (
        "idx_inventory_history_occurred_at",
        "CREATE INDEX IF NOT EXISTS idx_inventory_history_occurred_at "
        "ON inventory_history (occurred_at)",
    ),
    (
        "inventory_status_enum_recreate_if_wrong",
        """
        DO $$
        DECLARE
            wrong_values TEXT[] := ARRAY['Draft','Waiting','Ready','In Progress','Done','Cancelled'];
            existing_values TEXT[];
        BEGIN
            IF EXISTS (SELECT 1 FROM pg_type WHERE typname = 'inventory_status_enum') THEN
                SELECT array_agg(enumlabel ORDER BY enumsortorder)
                INTO existing_values
                FROM pg_enum
                JOIN pg_type ON pg_enum.enumtypid = pg_type.oid
                WHERE pg_type.typname = 'inventory_status_enum';

                IF existing_values && wrong_values THEN
                    ALTER TYPE inventory_status_enum RENAME TO inventory_status_enum_old;
                    CREATE TYPE inventory_status_enum AS ENUM (
                        'quarantine', 'released', 'in_use', 'consumed', 'expired', 'rejected'
                    );
                    IF EXISTS (
                        SELECT 1 FROM information_schema.columns
                        WHERE table_schema = 'public'
                          AND table_name = 'inventory'
                          AND column_name = 'status'
                    ) THEN
                        ALTER TABLE inventory
                            ALTER COLUMN status DROP DEFAULT,
                            ALTER COLUMN status TYPE inventory_status_enum
                                USING 'quarantine'::inventory_status_enum;
                        ALTER TABLE inventory
                            ALTER COLUMN status SET DEFAULT 'quarantine';
                    END IF;
                    DROP TYPE inventory_status_enum_old;
                END IF;
            ELSE
                CREATE TYPE inventory_status_enum AS ENUM (
                    'quarantine', 'released', 'in_use', 'consumed', 'expired', 'rejected'
                );
            END IF;
        END $$;
        """,
    ),
    (
        "inventory_status_column",
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'inventory'
                  AND column_name = 'status'
            ) THEN
                ALTER TABLE inventory
                ADD COLUMN status inventory_status_enum NOT NULL DEFAULT 'quarantine';
            END IF;
        END $$;
        """,
    ),
    (
        "idx_inventory_status",
        "CREATE INDEX IF NOT EXISTS idx_inventory_status ON inventory (status)",
    ),
    (
        "inventory.source_purchase_operation_id",
        "ALTER TABLE inventory ADD COLUMN IF NOT EXISTS source_purchase_operation_id UUID",
    ),
    (
        "uq_inventory_source_purchase_operation_id",
        "CREATE UNIQUE INDEX IF NOT EXISTS uq_inventory_source_purchase_operation_id "
        "ON inventory (source_purchase_operation_id) WHERE source_purchase_operation_id IS NOT NULL",
    ),
    (
        "inventory_notification_status_enum",
        """
        DO $$ BEGIN
            CREATE TYPE inventory_notification_status_enum AS ENUM (
                'pending_validation', 'approved', 'rejected', 'cancelled'
            );
        EXCEPTION
            WHEN duplicate_object THEN NULL;
        END $$
        """,
    ),
    (
        "inventory_notifications_table",
        """
        CREATE TABLE IF NOT EXISTS inventory_notifications (
            notification_id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            purchase_operation_id UUID NOT NULL UNIQUE,
            raw_material_id UUID NOT NULL,
            quantity_claimed NUMERIC(18,4) NOT NULL,
            provider_id UUID NULL,
            unit_price NUMERIC(18,2) NULL,
            purchase_notes TEXT NULL,
            received_at TIMESTAMPTZ NOT NULL,
            status inventory_notification_status_enum NOT NULL DEFAULT 'pending_validation',
            validated_by_user_id UUID NULL,
            validated_at TIMESTAMPTZ NULL,
            rejection_reason TEXT NULL,
            inventory_id UUID NULL REFERENCES inventory(id),
            quantity_accepted NUMERIC(18,4) NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
            updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
        """,
    ),
    (
        "idx_inventory_notifications_status",
        "CREATE INDEX IF NOT EXISTS idx_inventory_notifications_status "
        "ON inventory_notifications (status)",
    ),
    (
        "idx_inventory_notifications_created_at",
        "CREATE INDEX IF NOT EXISTS idx_inventory_notifications_created_at "
        "ON inventory_notifications (created_at DESC)",
    ),
    (
        "inventory_notifications.expiration_date",
        "ALTER TABLE inventory_notifications ADD COLUMN IF NOT EXISTS expiration_date TIMESTAMPTZ",
    ),
]


def _run_ddl(name: str, ddl: str) -> None:
    """Execute one DDL step in its own transaction."""
    try:
        with engine.begin() as conn:
            conn.execute(text(ddl))
        logger.debug("Schema step ok: %s", name)
    except Exception as exc:
        logger.warning("Schema step %s failed: %s", name, exc)


_NOTIFY_TRIGGER = (
    "notify_inventory_trigger",
    """
    CREATE OR REPLACE FUNCTION notify_inventory_change() RETURNS TRIGGER AS $$
    BEGIN
      PERFORM pg_notify(
        'inventory_events',
        json_build_object(
          'inventory_id',    NEW.id::text,
          'raw_material_id', NEW.raw_material_id::text,
          'quantity',        NEW.quantity,
          'status',          NEW.status::text,
          'event_type',      LOWER(TG_OP)
        )::text
      );
      RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;

    DROP TRIGGER IF EXISTS trg_inventory_notify ON inventory;
    CREATE TRIGGER trg_inventory_notify
      AFTER INSERT OR UPDATE ON inventory
      FOR EACH ROW EXECUTE FUNCTION notify_inventory_change();
    """,
)


_HARDENING_MIGRATIONS = [
    ("inventory.quantity_numeric", """ALTER TABLE inventory ALTER COLUMN quantity TYPE NUMERIC(18,4) USING quantity::numeric"""),
    ("inventory_history.exit_quantity_numeric", """ALTER TABLE inventory_history ALTER COLUMN exit_quantity TYPE NUMERIC(18,4) USING exit_quantity::numeric"""),
    ("inventory_history.current_quantity_numeric", """ALTER TABLE inventory_history ALTER COLUMN current_quantity TYPE NUMERIC(18,4) USING current_quantity::numeric"""),
    ("inventory_history.previous_quantity_numeric", """ALTER TABLE inventory_history ALTER COLUMN previous_quantity TYPE NUMERIC(18,4) USING previous_quantity::numeric"""),
    ("inventory_notifications.quantity_claimed_numeric", """ALTER TABLE inventory_notifications ALTER COLUMN quantity_claimed TYPE NUMERIC(18,4) USING quantity_claimed::numeric"""),
    ("inventory_notifications.unit_price_numeric", """ALTER TABLE inventory_notifications ALTER COLUMN unit_price TYPE NUMERIC(18,2) USING unit_price::numeric"""),
    ("inventory_notifications.quantity_accepted_numeric", """ALTER TABLE inventory_notifications ALTER COLUMN quantity_accepted TYPE NUMERIC(18,4) USING quantity_accepted::numeric"""),
    ("inventory.created_at", """ALTER TABLE inventory ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
    ("inventory.updated_at", """ALTER TABLE inventory ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
    ("inventory.qty_nonneg", """DO $$ BEGIN ALTER TABLE inventory ADD CONSTRAINT ck_inventory_qty_nonneg CHECK (quantity >= 0); EXCEPTION WHEN duplicate_object THEN NULL; END $$"""),
]


def ensure_schema() -> None:
    """Apply idempotent schema fixes on startup."""
    for name, ddl in _MIGRATIONS:
        _run_ddl(name, ddl)
    for name, ddl in _HARDENING_MIGRATIONS:
        _run_ddl(name, ddl)
    _run_ddl(*_NOTIFY_TRIGGER)
    logger.info("inventory_service schema sync complete")
