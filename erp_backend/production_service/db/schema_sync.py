from sqlalchemy import text

from db.session import engine
from logger import get_logger

logger = get_logger(__name__)


def _rename_column(table: str, old: str, new: str) -> str:
    """Idempotent RENAME COLUMN when old exists and new does not."""
    return f"""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = '{table}'
                  AND column_name = '{old}'
            ) AND NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = '{table}'
                  AND column_name = '{new}'
            ) THEN
                ALTER TABLE {table} RENAME COLUMN {old} TO {new};
            END IF;
        END $$;
    """


_MIGRATIONS = [
    (
        "intermediary_products.raw_material_id",
        _rename_column("intermediary_products", "raw_material", "raw_material_id"),
    ),
    (
        "intermediary_products.unit_cost",
        _rename_column("intermediary_products", "producing_cost", "unit_cost"),
    ),
    (
        "intermediary_products.created_at",
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'intermediary_products'
                  AND column_name = 'created_at'
            ) THEN
                ALTER TABLE intermediary_products
                ADD COLUMN created_at TIMESTAMPTZ NOT NULL DEFAULT NOW();
            END IF;
        END $$;
        """,
    ),
    (
        "final_products.raw_material_id",
        _rename_column("final_products", "raw_material", "raw_material_id"),
    ),
    (
        "final_products.unit_cost",
        _rename_column("final_products", "producing_cost", "unit_cost"),
    ),
    (
        "final_products.created_at",
        """
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name = 'final_products'
                  AND column_name = 'created_at'
            ) THEN
                ALTER TABLE final_products
                ADD COLUMN created_at TIMESTAMPTZ NOT NULL DEFAULT NOW();
            END IF;
        END $$;
        """,
    ),
    (
        "intermediary_history.occurred_at",
        _rename_column("intermediary_history", "exit_quantity_date", "occurred_at"),
    ),
    (
        "final_history.occurred_at",
        _rename_column("final_history", "exit_quantity_date", "occurred_at"),
    ),
    (
        "waste.intermediary_product_id",
        _rename_column("waste", "intermediary_waste", "intermediary_product_id"),
    ),
    (
        "waste.final_product_id",
        _rename_column("waste", "final_waste", "final_product_id"),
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


_HARDENING_MIGRATIONS = [
    ("intermediary.inventory_quantity_numeric", """ALTER TABLE intermediary_products ALTER COLUMN inventory_quantity TYPE NUMERIC(18,4) USING inventory_quantity::numeric"""),
    ("intermediary.intermediary_product_quantity_numeric", """ALTER TABLE intermediary_products ALTER COLUMN intermediary_product_quantity TYPE NUMERIC(18,4) USING intermediary_product_quantity::numeric"""),
    ("intermediary.unit_cost_numeric", """ALTER TABLE intermediary_products ALTER COLUMN unit_cost TYPE NUMERIC(18,2) USING unit_cost::numeric"""),
    ("intermediary.total_cost_numeric", """ALTER TABLE intermediary_products ALTER COLUMN total_cost TYPE NUMERIC(18,2) USING total_cost::numeric"""),
    ("final.inventory_quantity_numeric", """ALTER TABLE final_products ALTER COLUMN inventory_quantity TYPE NUMERIC(18,4) USING inventory_quantity::numeric"""),
    ("final.final_product_quantity_numeric", """ALTER TABLE final_products ALTER COLUMN final_product_quantity TYPE NUMERIC(18,4) USING final_product_quantity::numeric"""),
    ("final.unit_cost_numeric", """ALTER TABLE final_products ALTER COLUMN unit_cost TYPE NUMERIC(18,2) USING unit_cost::numeric"""),
    ("final.total_cost_numeric", """ALTER TABLE final_products ALTER COLUMN total_cost TYPE NUMERIC(18,2) USING total_cost::numeric"""),
    ("intermediary_history.exit_quantity_numeric", """ALTER TABLE intermediary_history ALTER COLUMN exit_quantity TYPE NUMERIC(18,4) USING exit_quantity::numeric"""),
    ("intermediary_history.current_quantity_numeric", """ALTER TABLE intermediary_history ALTER COLUMN current_quantity TYPE NUMERIC(18,4) USING current_quantity::numeric"""),
    ("intermediary_history.previous_quantity_numeric", """ALTER TABLE intermediary_history ALTER COLUMN previous_quantity TYPE NUMERIC(18,4) USING previous_quantity::numeric"""),
    ("final_history.exit_quantity_numeric", """ALTER TABLE final_history ALTER COLUMN exit_quantity TYPE NUMERIC(18,4) USING exit_quantity::numeric"""),
    ("final_history.current_quantity_numeric", """ALTER TABLE final_history ALTER COLUMN current_quantity TYPE NUMERIC(18,4) USING current_quantity::numeric"""),
    ("final_history.previous_quantity_numeric", """ALTER TABLE final_history ALTER COLUMN previous_quantity TYPE NUMERIC(18,4) USING previous_quantity::numeric"""),
    ("waste.quantity_numeric", """ALTER TABLE waste ALTER COLUMN quantity TYPE NUMERIC(18,4) USING quantity::numeric"""),
    ("waste.price_numeric", """ALTER TABLE waste ALTER COLUMN price TYPE NUMERIC(18,2) USING price::numeric"""),
    ("waste.created_at", """ALTER TABLE waste ADD COLUMN IF NOT EXISTS created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
    ("waste.updated_at", """ALTER TABLE waste ADD COLUMN IF NOT EXISTS updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()"""),
    ("waste.xor", """DO $$ BEGIN ALTER TABLE waste ADD CONSTRAINT ck_waste_xor_source CHECK (
        (intermediary_product_id IS NOT NULL AND final_product_id IS NULL) OR
        (intermediary_product_id IS NULL AND final_product_id IS NOT NULL)
    ); EXCEPTION WHEN duplicate_object THEN NULL; END $$"""),
]


def ensure_schema() -> None:
    """Apply idempotent schema fixes on startup."""
    for name, ddl in _MIGRATIONS:
        _run_ddl(name, ddl)
    for name, ddl in _HARDENING_MIGRATIONS:
        _run_ddl(name, ddl)
    logger.info("production_service schema sync complete")
