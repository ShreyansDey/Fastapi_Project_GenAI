"""enable rls policies

Revision ID: b762a8a9c060
Revises: 4cc1843070b7
Create Date: 2026-12-13 09:24:48.670829

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b762a8a9c060'
down_revision: Union[str, Sequence[str], None] = '4cc1843070b7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Enable Row Level Security (RLS) and create tenant-isolation policies."""
    tables = [
        "users",
        "chat_threads",
        "chat_messages",
        "message_citations",
        "source_documents",
        "document_chunks",
        "document_tables",
    ]
    for tbl in tables:
        op.execute(f"ALTER TABLE {tbl} ENABLE ROW LEVEL SECURITY;")

    # users: only see/update own row
    op.execute(
        """
        CREATE POLICY users_own_row ON users
        FOR ALL
        USING (auth.uid() = id)
        WITH CHECK (auth.uid() = id);
        """
    )

    # chat_threads: only owner
    op.execute(
        """
        CREATE POLICY chat_threads_owner ON chat_threads
        FOR ALL
        USING (auth.uid() = user_id)
        WITH CHECK (auth.uid() = user_id);
        """
    )

    # chat_messages: only owner of parent thread
    op.execute(
        """
        CREATE POLICY chat_messages_owner ON chat_messages
        FOR ALL
        USING (
            EXISTS (
                SELECT 1 FROM chat_threads
                WHERE chat_threads.id = chat_messages.thread_id
                  AND chat_threads.user_id = auth.uid()
            )
        )
        WITH CHECK (
            EXISTS (
                SELECT 1 FROM chat_threads
                WHERE chat_threads.id = chat_messages.thread_id
                  AND chat_threads.user_id = auth.uid()
            )
        );
        """
    )

    # message_citations: only owner of parent message's thread
    op.execute(
        """
        CREATE POLICY message_citations_owner ON message_citations
        FOR ALL
        USING (
            EXISTS (
                SELECT 1 FROM chat_messages
                JOIN chat_threads ON chat_threads.id = chat_messages.thread_id
                WHERE chat_messages.id = message_citations.message_id
                  AND chat_threads.user_id = auth.uid()
            )
        )
        WITH CHECK (
            EXISTS (
                SELECT 1 FROM chat_messages
                JOIN chat_threads ON chat_threads.id = chat_messages.thread_id
                WHERE chat_messages.id = message_citations.message_id
                  AND chat_threads.user_id = auth.uid()
            )
        );
        """
    )

    # Corpus tables: authenticated users can SELECT; writes are service-role only
    for corpus_tbl in ("source_documents", "document_chunks", "document_tables"):
        op.execute(
            f"""
            CREATE POLICY {corpus_tbl}_authenticated_read ON {corpus_tbl}
            FOR SELECT
            TO authenticated
            USING (true);
            """
        )


def downgrade() -> None:
    """Drop RLS policies and disable RLS."""
    op.execute("DROP POLICY IF EXISTS users_own_row ON users;")
    op.execute("DROP POLICY IF EXISTS chat_threads_owner ON chat_threads;")
    op.execute("DROP POLICY IF EXISTS chat_messages_owner ON chat_messages;")
    op.execute("DROP POLICY IF EXISTS message_citations_owner ON message_citations;")
    for corpus_tbl in ("source_documents", "document_chunks", "document_tables"):
        op.execute(f"DROP POLICY IF EXISTS {corpus_tbl}_authenticated_read ON {corpus_tbl};")

    for tbl in (
        "users",
        "chat_threads",
        "chat_messages",
        "message_citations",
        "source_documents",
        "document_chunks",
        "document_tables",
    ):
        op.execute(f"ALTER TABLE {tbl} DISABLE ROW LEVEL SECURITY;")
