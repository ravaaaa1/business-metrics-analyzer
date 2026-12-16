from src.domain.exceptions import ConflictError, NotFoundError
from src.models import User
from src.schemas.manager import ManagerData, ManagerRead


class ManagerService:
    def __init__(self, uow):
        self.uow = uow

    def create(self, data: ManagerData) -> ManagerRead:
        with self.uow as u:
            manager = User(**data.model_dump(), role="manager", password_hash="!")
            u.users.add(manager)
            u.session.flush()
            return ManagerRead.model_validate(manager)

    def get(self, manager_id: int) -> ManagerRead:
        with self.uow as u:
            return ManagerRead.model_validate(self._require_manager(u, manager_id))

    def update(self, manager_id: int, data: ManagerData) -> ManagerRead:
        with self.uow as u:
            manager = self._require_manager(u, manager_id)
            manager.username = data.username
            manager.email = data.email
            return ManagerRead.model_validate(manager)

    def delete(self, manager_id: int) -> None:
        with self.uow as u:
            self._require_manager(u, manager_id)
            if u.sales.has_manager(manager_id):
                raise ConflictError("У менеджера есть сделки")
            u.users.delete(manager_id)

    @staticmethod
    def _require_manager(uow, manager_id: int) -> User:
        manager = uow.users.get(manager_id)
        if manager is None or manager.role != "manager":
            raise NotFoundError(f"Менеджер {manager_id} не найден")
        return manager
