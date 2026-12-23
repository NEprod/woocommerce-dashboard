"""Optional machine grouping and manually recorded maintenance readings."""
from alembic import op
import sqlalchemy as sa

revision = '0037_machine_profiles'
down_revision = '0036_material_presets'
branch_labels = depends_on = None


def upgrade():
    for name in ('asset_code', 'nozzle_mm', 'hourly_rate'):
        op.add_column('inventory_equipment', sa.Column(name, sa.String(32)))
    op.create_table('inventory_machine_log',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('asset_code', sa.String(32), nullable=False, index=True),
        sa.Column('recorded', sa.DateTime(), nullable=False),
        sa.Column('hours', sa.String(32)),
        sa.Column('note', sa.Text(), nullable=False))


def downgrade():
    connection = op.get_bind()
    if (connection.scalar(sa.text('SELECT 1 FROM inventory_machine_log LIMIT 1')) or
            connection.scalar(sa.text('SELECT 1 FROM inventory_equipment WHERE asset_code IS NOT NULL '
                                      'OR nozzle_mm IS NOT NULL OR hourly_rate IS NOT NULL LIMIT 1'))):
        raise RuntimeError('Restore a pre-upgrade backup to preserve machine profiles and service history.')
    op.drop_table('inventory_machine_log')
    for name in ('hourly_rate', 'nozzle_mm', 'asset_code'):
        op.drop_column('inventory_equipment', name)
