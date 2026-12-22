"""Optional item profiles and reusable workshop vocabulary. No inference or backfill."""
from alembic import op
import sqlalchemy as sa

revision = "0034_workshop_library"
down_revision = "0033_manufacturing"
branch_labels = depends_on = None


def upgrade():
    op.add_column('inventory_item', sa.Column('profile', sa.JSON(none_as_null=True)))
    op.create_table(
        'inventory_choice',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('field', sa.String(40), nullable=False),
        sa.Column('label', sa.String(100), nullable=False),
        sa.Column('normalized', sa.String(300), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.UniqueConstraint('field', 'normalized', name='uq_inventory_choice'),
    )


def downgrade():
    connection = op.get_bind()
    if connection.scalar(sa.text('SELECT 1 FROM inventory_choice LIMIT 1')) or connection.scalar(
            sa.text('SELECT 1 FROM inventory_item WHERE profile IS NOT NULL LIMIT 1')):
        raise RuntimeError('Restore the pre-upgrade backup to preserve workshop profiles.')
    op.drop_table('inventory_choice')
    op.drop_column('inventory_item', 'profile')
