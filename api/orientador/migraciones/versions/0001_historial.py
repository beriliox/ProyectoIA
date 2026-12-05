"""historial por alias y sus consultas (RF-08)

Revision ID: 0001
Revises:
"""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "historiales",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("alias", sa.String(50), nullable=False),
        sa.Column("codigo_huella", sa.String(64), nullable=False, unique=True),
        sa.Column("consentimiento_en", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "consultas",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("historial_id", sa.Integer(), sa.ForeignKey("historiales.id", ondelete="CASCADE"), nullable=False),
        sa.Column("pregunta", sa.Text(), nullable=False),
        sa.Column("respuesta", sa.Text(), nullable=False),
        sa.Column("fuentes", sa.JSON(), nullable=False),
        sa.Column("creada_en", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_consultas_historial_id", "consultas", ["historial_id"])


def downgrade():
    op.drop_table("consultas")
    op.drop_table("historiales")
