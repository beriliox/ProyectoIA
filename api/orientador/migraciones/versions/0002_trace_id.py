"""trace_id en las consultas: une el historial con las trazas

Revision ID: 0002
Revises: 0001
"""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("consultas", sa.Column("trace_id", sa.String(30), nullable=True))


def downgrade():
    op.drop_column("consultas", "trace_id")
