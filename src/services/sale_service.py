from uuid import uuid4
from src.models import Sale
from src.schemas.sale import SaleImportItem, SaleImportRead, SaleRead
from src.domain.exceptions import ConflictError, NotFoundError, ValidationError


class SaleService:
    def __init__(self, uow):
        self.uow = uow

    def create(self, data):
        with self.uow as u:
            self._validate_references(u, data)
            sale = Sale(**data.model_dump(exclude={"month"}), deal_id=uuid4().hex, status="won")
            u.sales.add(sale)
            u.session.flush()
            return SaleRead.model_validate(sale)

    def import_month(self, month: str, items: list[SaleImportItem]) -> list[SaleImportRead]:
        keyed_items = {item.external_id: item for item in items}
        if len(keyed_items) != len(items):
            raise ValidationError("В пакете повторяется внешний ID", "external_id")
        if any(item.month != month for item in items):
            raise ValidationError("Все продажи должны относиться к месяцу импорта", "month")

        with self.uow as u:
            results = {}
            # A consistent lock order also covers concurrent batches with overlapping IDs.
            for external_id, item in sorted(keyed_items.items()):
                self._validate_references(u, item)
                values = item.model_dump(exclude={"month", "external_id"})
                sale = u.sales.import_once(f"import:{external_id}", values)
                if sale.status != "won" or any(getattr(sale, field) != value for field, value in values.items()):
                    raise ConflictError(f"Внешний ID {external_id} уже используется с другими данными")
                results[external_id] = SaleImportRead(
                    **SaleRead.model_validate(sale).model_dump(), external_id=external_id
                )
            return [results[item.external_id] for item in items]

    @staticmethod
    def _validate_references(uow, data):
        if uow.products.get(data.product_id) is None:
            raise ValidationError("Товар не найден", "product_id")
        user = uow.users.get(data.manager_id)
        if user is None or user.role != "manager":
            raise ValidationError("Менеджер не найден", "manager_id")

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
