"""use nomic-embed-text's 768-dimensional embeddings

Revision ID: 0002
Revises: 0001
"""

from collections.abc import Sequence

from alembic import op

revision: str = "0002"
down_revision: str | None = "0001"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Existing local databases were created for bge-m3 (1024 dimensions).
    # Drop old vectors because vectors from different embedding models must not be mixed.
    op.execute("TRUNCATE TABLE memory_episodes, memory_facts")
    op.execute(
        "ALTER TABLE memory_episodes ALTER COLUMN embedding TYPE vector(768) "
        "USING embedding::vector(768)"
    )
    op.execute(
        "ALTER TABLE memory_facts ALTER COLUMN embedding TYPE vector(768) "
        "USING embedding::vector(768)"
    )


def downgrade() -> None:
    op.execute("TRUNCATE TABLE memory_episodes, memory_facts")
    op.execute("ALTER TABLE memory_episodes ALTER COLUMN embedding TYPE vector(1024)")
    op.execute("ALTER TABLE memory_facts ALTER COLUMN embedding TYPE vector(1024)")
