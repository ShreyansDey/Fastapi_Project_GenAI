"""add document_tables

Revision ID: 4cc1843070b7
Revises: 5f0f77c31ced
Create Date: 2026-12-13 09:00:41.830035

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '4cc1843070b7'
down_revision: Union[str, Sequence[str], None] = '5f0f77c31ced'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        'document_tables',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('document_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('table_index', sa.Integer(), nullable=False),
        sa.Column('title', sa.Text(), nullable=True),
        sa.Column('units', sa.String(length=120), nullable=True),
        sa.Column('markdown', sa.Text(), nullable=False),
        sa.Column('table_data', postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.ForeignKeyConstraint(['document_id'], ['source_documents.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('document_id', 'table_index', name='uq_document_table_index'),
    )
    op.create_index(op.f('ix_document_tables_document_id'), 'document_tables', ['document_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_document_tables_document_id'), table_name='document_tables')
    op.drop_table('document_tables')
