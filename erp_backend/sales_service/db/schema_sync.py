from sqlalchemy import text

from db.session import engine
from logger import get_logger

logger = get_logger(__name__)

_MIGRATIONS = [
    (
        "rename_products_product_label_to_sku",
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'products'
                  AND column_name = 'product_label'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'products'
                  AND column_name = 'sku'
            ) THEN
                ALTER TABLE products RENAME COLUMN product_label TO sku;
            END IF;
        END $$;
        """,
    ),
    (
        "products.final_product_id",
        "ALTER TABLE products ADD COLUMN IF NOT EXISTS final_product_id UUID",
    ),
    (
        "rename_product_prices_id_to_product_price_id",
        """
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'product_prices'
                  AND column_name = 'id'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'product_prices'
                  AND column_name = 'product_price_id'
            ) THEN
                ALTER TABLE product_prices RENAME COLUMN id TO product_price_id;
            END IF;
        END $$;
        """,
    ),
    (
        "product_prices.created_at",
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'product_prices'
                  AND column_name = 'created_at'
            ) THEN
                ALTER TABLE product_prices
                ADD COLUMN created_at TIMESTAMPTZ NOT NULL DEFAULT NOW();
            END IF;
        END $$;
        """,
    ),
    (
        "sale_status_enum",
        """
        DO $$ BEGIN
            CREATE TYPE sale_status_enum AS ENUM ('recorded', 'voided');
        EXCEPTION
            WHEN duplicate_object THEN NULL;
        END $$
        """,
    ),
    (
        "sales.status",
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'sales'
                  AND column_name = 'status'
            ) THEN
                ALTER TABLE sales
                ADD COLUMN status sale_status_enum NOT NULL DEFAULT 'recorded';
            END IF;
        END $$;
        """,
    ),
]

_NOTIFY_TRIGGER = (
    "notify_sales_trigger",
    """
    CREATE OR REPLACE FUNCTION notify_sales_change() RETURNS TRIGGER AS $$
    BEGIN
      PERFORM pg_notify(
        'sales_events',
        json_build_object(
          'operation_id', NEW.operation_id::text,
          'product_id',   NEW.product_id::text,
          'quantity',     NEW.quantity,
          'price',        NEW.price,
          'total_price',  NEW.total_price,
          'status',       NEW.status::text,
          'event_type',   LOWER(TG_OP)
        )::text
      );
      RETURN NEW;
    END;
    $$ LANGUAGE plpgsql;

    DROP TRIGGER IF EXISTS trg_sales_notify ON sales;
    CREATE TRIGGER trg_sales_notify
      AFTER INSERT OR UPDATE ON sales
      FOR EACH ROW EXECUTE FUNCTION notify_sales_change();
    """,
)


def _run_ddl(name: str, ddl: str) -> None:
    try:
        with engine.begin() as conn:
            conn.execute(text(ddl))
        logger.debug("Schema step ok: %s", name)
    except Exception as exc:
        logger.warning("Schema step %s failed: %s", name, exc)


_HARDENING_MIGRATIONS = [
    ("sales.quantity_numeric", """ALTER TABLE sales ALTER COLUMN quantity TYPE NUMERIC(18,4) USING quantity::numeric"""),
    ("sales.price_numeric", """ALTER TABLE sales ALTER COLUMN price TYPE NUMERIC(18,2) USING price::numeric"""),
    ("sales.total_price_numeric", """ALTER TABLE sales ALTER COLUMN total_price TYPE NUMERIC(18,2) USING total_price::numeric"""),
    ("products.is_active", """ALTER TABLE products ADD COLUMN IF NOT EXISTS is_active BOOLEAN NOT NULL DEFAULT TRUE"""),
    ("products.created_at", """ALTER TABLE products ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
    ("products.updated_at", """ALTER TABLE products ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
    ("products.deleted_at", """ALTER TABLE products ADD COLUMN IF NOT EXISTS deleted_at TIMESTAMPTZ"""),
    ("sales.created_by", """ALTER TABLE sales ADD COLUMN IF NOT EXISTS created_by UUID"""),
    ("sales.created_at", """ALTER TABLE sales ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
    ("sales.updated_at", """ALTER TABLE sales ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
]


def ensure_schema() -> None:
    """Apply idempotent schema fixes on startup."""
    for name, ddl in _MIGRATIONS:
        _run_ddl(name, ddl)
    for name, ddl in _HARDENING_MIGRATIONS:
        _run_ddl(name, ddl)
    _run_ddl(*_NOTIFY_TRIGGER)
    logger.info("sales_service schema sync complete")
