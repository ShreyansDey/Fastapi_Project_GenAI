"""add parent child chunking

Revision ID: 4dee182c09a8
Revises: b762a8a9c060
Create Date: 2026-12-13 09:43:48.394797

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision: str = '4dee182c09a8'
down_revision: Union[str, Sequence[str], None] = 'b762a8a9c060'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add parent_chunk_id and chunk_level columns to document_chunks."""
    op.add_column(
        "document_chunks",
        sa.Column("parent_chunk_id", postgresql.UUID(as_uuid=True), nullable=True),
    )
    op.add_column(
        "document_chunks",
        sa.Column("chunk_level", sa.String(length=16), server_default="child", nullable=False),
    )
    op.create_foreign_key(
        "fk_document_chunks_parent_chunk_id",
        "document_chunks",
        "document_chunks",
        ["parent_chunk_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_index(
        op.f("ix_document_chunks_parent_chunk_id"),
        "document_chunks",
        ["parent_chunk_id"],
        unique=False,
    )


def downgrade() -> None:
    """Remove parent_chunk_id and chunk_level columns from document_chunks."""
    op.drop_index(op.f("ix_document_chunks_parent_chunk_id"), table_name="document_chunks")
    op.drop_constraint("fk_document_chunks_parent_chunk_id", "document_chunks", type_="foreignkey")
    op.drop_column("document_chunks", "chunk_level")
    op.drop_column("document_chunks", "parent_chunk_id")
