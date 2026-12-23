"""Two private PDF slots per purchased component or filament preset."""
from alembic import op
import sqlalchemy as sa

revision = '0038_workshop_attachments'
down_revision = '0037_machine_profiles'
branch_labels = depends_on = None


def upgrade():
    op.create_table('inventory_attachment',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('item_id', sa.Integer(), sa.ForeignKey('inventory_item.id')),
        sa.Column('preset_id', sa.Integer(), sa.ForeignKey('inventory_material_preset.id')),
        sa.Column('slot', sa.Integer(), nullable=False),
        sa.Column('filename', sa.String(160), nullable=False),
        sa.Column('content', sa.LargeBinary(), nullable=False),
        sa.CheckConstraint('(item_id IS NULL) != (preset_id IS NULL)'),
        sa.CheckConstraint('slot IN (1, 2)'),
        sa.UniqueConstraint('item_id', 'slot'),
        sa.UniqueConstraint('preset_id', 'slot'))


def downgrade():
    if op.get_bind().scalar(sa.text('SELECT 1 FROM inventory_attachment LIMIT 1')):
        raise RuntimeError('Restore a pre-upgrade backup to preserve attached PDFs.')
    op.drop_table('inventory_attachment')
