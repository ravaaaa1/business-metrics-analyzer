from uuid import uuid4
from src.models import Sale
from src.schemas.sale import SaleRead
from src.domain.exceptions import NotFoundError, ValidationError


class SaleService:
    def __init__(self, uow):
        self.uow = uow

    def create(self, data):
        with self.uow as u:
            if u.products.get(data.product_id) is None:
                raise ValidationError("Товар не найден", "product_id")
            user = u.users.get(data.manager_id)
            if user is None or user.role != "manager":
                raise ValidationError("Менеджер не найден", "manager_id")
            sale = Sale(**data.model_dump(exclude={"month"}), deal_id=uuid4().hex, status="won")
            u.sales.add(sale)
            u.session.flush()
            return SaleRead.model_validate(sale)

    def _require(self, sale_id):
        sale = self.uow.sales.require(sale_id)
        if sale.status != "won":
            raise NotFoundError("Продажа не завершена")
        return sale

    def get(self, sale_id):
        with self.uow:
            return SaleRead.model_validate(self._require(sale_id))

    def list_by_month(self, month):
        with self.uow as u:
            return [SaleRead.model_validate(sale) for sale in u.sales.list_by_month(month)]

    def update(self, sale_id, data):
        with self.uow:
            sale = self._require(sale_id)
            for field, value in data.model_dump(exclude_unset=True).items():
                setattr(sale, field, value)
            return SaleRead.model_validate(sale)

    def delete(self, sale_id):
        with self.uow as u:
            self._require(sale_id)
            u.sales.delete(sale_id)
