from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"

FORMULAS = {"cost": "SUM(cost)", "revenue": "SUM(revenue)",
            "avg_check": "SUM(revenue)/SUM(orders_count)",
            "profitability": "100*(SUM(revenue)-SUM(cost))/SUM(revenue)"}


def upgrade():
    with op.batch_alter_table("sales") as batch:
        batch.create_check_constraint("ck_won_positive_revenue", "status <> 'won' OR revenue > 0")
    settings = sa.table("metric_settings", sa.column("metric_name"), sa.column("formula"))
    conn = op.get_bind()
    for name, formula in FORMULAS.items():
        if conn.scalar(sa.select(settings.c.metric_name).where(settings.c.metric_name == name)) is None:
            conn.execute(settings.insert().values(metric_name=name, formula=formula))


def downgrade():
    with op.batch_alter_table("sales") as batch:
        batch.drop_constraint("ck_won_positive_revenue", type_="check")
