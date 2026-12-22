"""Reusable material defaults. Existing inventory stays untouched."""
from alembic import op
import sqlalchemy as sa

revision = '0036_material_presets'
down_revision = '0035_workshop_history'
branch_labels = depends_on = None


def upgrade():
    op.create_table('inventory_material_preset',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('name', sa.String(160), nullable=False),
        sa.Column('normalized', sa.String(500), nullable=False, unique=True),
        sa.Column('version', sa.Integer(), nullable=False),
        sa.Column('active', sa.Boolean(), nullable=False),
        sa.Column('defaults', sa.JSON(), nullable=False))


def downgrade():
    if op.get_bind().scalar(sa.text('SELECT 1 FROM inventory_material_preset LIMIT 1')):
        raise RuntimeError('Restore a pre-upgrade backup to preserve material presets.')
    op.drop_table('inventory_material_preset')
