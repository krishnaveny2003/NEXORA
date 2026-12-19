"""baseline — current schema managed via schema_sync + create_all

Revision ID: 0001_baseline
Revises:
Create Date: 2026-10-15
"""
from typing import Sequence, Union

revision: str = "0001_baseline"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

def upgrade() -> None:
    """No-op baseline; stamp after first deploy: alembic stamp head"""
    pass

def downgrade() -> None:
    pass
