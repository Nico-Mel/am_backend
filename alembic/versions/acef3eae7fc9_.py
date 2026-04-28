"""empty message

Revision ID: acef3eae7fc9
Revises: 6ee87d787837
Create Date: 2026-04-27 23:26:47.887730

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'acef3eae7fc9'
down_revision: Union[str, None] = '6ee87d787837'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
