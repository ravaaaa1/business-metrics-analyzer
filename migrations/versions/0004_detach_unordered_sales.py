"""Preserve deals without orders when deleting a manager."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"

MANAGER_FK = "fk_sales_manager_id_users"
MANAGER_CHECK = "ck_sales_orders_have_manager"
NAMING = {"fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s"}


def upgrade():
    foreign_keys = sa.inspect(op.get_bind()).get_foreign_keys("sales")
    previous_fk = next(fk for fk in foreign_keys if fk["constrained_columns"] == ["manager_id"])
    with op.batch_alter_table("sales", naming_convention=NAMING) as batch:
        batch.drop_constraint(previous_fk["name"] or MANAGER_FK, type_="foreignkey")
        batch.alter_column("manager_id", existing_type=sa.Integer(), nullable=True)
        batch.create_foreign_key(MANAGER_FK, "users", ["manager_id"], ["id"], ondelete="SET NULL")
        batch.create_check_constraint(MANAGER_CHECK, "orders_count = 0 OR manager_id IS NOT NULL")


def downgrade():
    sales = sa.table("sales", sa.column("id"), sa.column("manager_id"))
    detached = sa.select(sales.c.id).where(sales.c.manager_id.is_(None)).limit(1)
    if op.get_bind().scalar(detached) is not None:
        raise RuntimeError("Назначьте менеджеров сделкам без менеджера перед откатом миграции 0004")
    with op.batch_alter_table("sales", naming_convention=NAMING) as batch:
        batch.drop_constraint(MANAGER_CHECK, type_="check")
        batch.drop_constraint(MANAGER_FK, type_="foreignkey")
        batch.alter_column("manager_id", existing_type=sa.Integer(), nullable=False)
        batch.create_foreign_key(MANAGER_FK, "users", ["manager_id"], ["id"])
