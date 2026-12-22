"""Append-only purchase changes and equipment trials."""
from alembic import op
import sqlalchemy as sa

revision = '0035_workshop_history'
down_revision = '0034_workshop_library'
branch_labels = depends_on = None


def upgrade():
    op.create_table('inventory_workshop_history',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('item_id', sa.Integer(), sa.ForeignKey('inventory_item.id'), nullable=False),
        sa.Column('kind', sa.String(16), nullable=False),
        sa.Column('recorded', sa.DateTime(), nullable=False),
        sa.Column('details', sa.JSON(), nullable=False),
        sa.Column('request_key', sa.String(32), nullable=False, unique=True))
    op.create_index('ix_workshop_item_history', 'inventory_workshop_history', ['item_id', 'id'])
    for action in ('UPDATE', 'DELETE'):
        op.execute(f"""CREATE TRIGGER inventory_workshop_no_{action.lower()}
            BEFORE {action} ON inventory_workshop_history
            BEGIN SELECT RAISE(ABORT, 'Workshop history is permanent'); END""")


def downgrade():
    if op.get_bind().scalar(sa.text('SELECT 1 FROM inventory_workshop_history LIMIT 1')):
        raise RuntimeError('Restore the pre-upgrade backup to preserve trial and price history.')
    op.drop_table('inventory_workshop_history')
