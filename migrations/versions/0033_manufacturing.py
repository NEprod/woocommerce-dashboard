"""Optional manufacturing configurations and frozen run details."""
from alembic import op
import sqlalchemy as sa

revision = '0033_manufacturing'
down_revision = '0032_inventory_item_corrections'
branch_labels = depends_on = None


def upgrade():
    op.create_table('inventory_manufacturing',
                    sa.Column('item_id', sa.Integer(), sa.ForeignKey('inventory_item.id'), primary_key=True),
                    sa.Column('manufacturing', sa.JSON(), nullable=False))
    op.add_column('inventory_production_batch', sa.Column('run_snapshot', sa.JSON()))

    op.execute('''CREATE TRIGGER inventory_run_snapshot_no_update
        BEFORE UPDATE OF run_snapshot ON inventory_production_batch
        WHEN NEW.run_snapshot IS NOT OLD.run_snapshot
        BEGIN SELECT RAISE(ABORT, 'Planned production details are permanent'); END''')


def downgrade():
    for table, field in [('inventory_production_batch', 'run_snapshot'), ('inventory_manufacturing', 'manufacturing')]:
        if op.get_bind().execute(sa.text(f'SELECT 1 FROM {table} WHERE {field} IS NOT NULL LIMIT 1')).first():
            raise RuntimeError('Restore the pre-upgrade backup to avoid losing manufacturing data.')
    op.execute('DROP TRIGGER inventory_run_snapshot_no_update')
    op.drop_column('inventory_production_batch', 'run_snapshot')
    op.drop_table('inventory_manufacturing')
