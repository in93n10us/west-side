"""Revision ID: ${up_revision}
Revises: ${down_revision | comma,n}
Create Date: ${create_date}

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
${imports if imports else ""}

# revision identifiers, used by Alembic.
revision: str = ${repr(up_revision)}
down_revision: Union[str, None] = ${repr(down_revision)}
branch_labels: Union[str, Sequence[str], None] = ${repr(branch_labels)}
depends_on: Union[str, Sequence[str], None] = ${repr(depends_on)}


def upgrade() -> None:
    """Apply migration changes to upgrade the database schema.
    
    This function contains the forward migration logic that will be executed
    when running 'alembic upgrade'. Add your schema changes here using
    Alembic operations (op.create_table, op.add_column, etc.).
    
    Example:
        op.create_table(
            'users',
            sa.Column('id', sa.Integer(), nullable=False),
            sa.Column('name', sa.String(length=100), nullable=False),
            sa.Column('email', sa.String(length=255), nullable=False),
            sa.Column('created_at', sa.DateTime(), nullable=False),
            sa.PrimaryKeyConstraint('id'),
            sa.UniqueConstraint('email')
        )
    """
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    """Revert migration changes to downgrade the database schema.
    
    This function contains the reverse migration logic that will be executed
    when running 'alembic downgrade'. Add operations here that undo the
    changes made in upgrade().
    
    Example:
        op.drop_table('users')
    """
    ${downgrades if downgrades else "pass"}