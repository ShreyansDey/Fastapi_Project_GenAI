"""alter_document_chunks_embedding_to_768

Revision ID: 5f0f77c31ced
Revises: 6cebd79b8cfc
Create Date: 2026-12-08 09:06:17.784969

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '5f0f77c31ced'
down_revision: Union[str, Sequence[str], None] = '6cebd79b8cfc'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema to vector(768) for local Ollama nomic-embed-text embeddings."""
    op.execute("TRUNCATE TABLE document_chunks CASCADE;")
    op.execute("DROP INDEX IF EXISTS ix_document_chunks_embedding_hnsw;")
    op.execute("ALTER TABLE document_chunks ALTER COLUMN embedding TYPE vector(768);")
    op.execute(
        "CREATE INDEX ix_document_chunks_embedding_hnsw ON document_chunks "
        "USING hnsw (embedding vector_cosine_ops);"
    )


def downgrade() -> None:
    """Downgrade schema back to vector(1536)."""
    op.execute("TRUNCATE TABLE document_chunks CASCADE;")
    op.execute("DROP INDEX IF EXISTS ix_document_chunks_embedding_hnsw;")
    op.execute("ALTER TABLE document_chunks ALTER COLUMN embedding TYPE vector(1536);")
    op.execute(
        "CREATE INDEX ix_document_chunks_embedding_hnsw ON document_chunks "
        "USING hnsw (embedding vector_cosine_ops);"
    )
