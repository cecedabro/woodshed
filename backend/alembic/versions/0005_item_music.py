"""item: link to the music library (Navidrome song id) and when the album was requested

Revision ID: 0005_item_music
Revises: 2cc9eaa2517d
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0005_item_music"
down_revision: str | None = "2cc9eaa2517d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("item", sa.Column("navidrome_id", sa.String(), nullable=True))
    op.add_column(
        "item", sa.Column("music_requested_at", sa.DateTime(timezone=True), nullable=True)
    )


def downgrade() -> None:
    op.drop_column("item", "music_requested_at")
    op.drop_column("item", "navidrome_id")
