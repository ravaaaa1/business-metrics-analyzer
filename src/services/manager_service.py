from src.domain.exceptions import ConflictError, NotFoundError


class ManagerService:
    def __init__(self, uow):
        self.uow = uow

    def delete(self, manager_id):
        with self.uow as u:
            if u.users.require(manager_id).role != "manager":
                raise NotFoundError("Менеджер не найден")
            if u.sales.has_manager(manager_id):
                raise ConflictError("У менеджера есть сделки")
            u.users.delete(manager_id)
