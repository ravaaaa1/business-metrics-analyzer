from abc import ABC, abstractmethod
from typing import Generic, TypeVar
from sqlalchemy import select
from src.domain.exceptions import NotFoundError

T = TypeVar("T")


class AbstractRepository(ABC, Generic[T]):
    @abstractmethod
    def add(self, entity: T): ...

    @abstractmethod
    def get(self, entity_id: int): ...

    @abstractmethod
    def delete(self, entity_id: int): ...


class SqlRepository(AbstractRepository[T]):
    def __init__(self, session):
        self.session = session

    def add(self, entity):
        self.session.add(entity)

    def get(self, entity_id):
        return self.session.get(self.model, entity_id)

    def require(self, entity_id):
        entity = self.get(entity_id)
        if entity is None:
            raise NotFoundError(f"{self.model.__name__} {entity_id} не найден")
        return entity

    def delete(self, entity_id):
        self.session.delete(self.require(entity_id))

    def all(self):
        return list(self.session.scalars(select(self.model).order_by(self.model.id)))
