from sqlalchemy.exc import IntegrityError
from src.database import SessionLocal
from src.domain.exceptions import ConflictError
from src.models import User
from src.repositories.base import SqlRepository
from src.repositories.sale import SqlSaleRepository
from src.repositories.product import SqlProductRepository
from src.repositories.kpi import SqlKpiRepository


class UserRepository(SqlRepository[User]):
    model = User


class UnitOfWork:
    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory

    def __enter__(self):
        self.session = self.session_factory()
        self.sales = SqlSaleRepository(self.session)
        self.products = SqlProductRepository(self.session)
        self.kpi = SqlKpiRepository(self.session)
        self.users = UserRepository(self.session)
        return self

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc is None:
                self.session.commit()
            else:
                self.session.rollback()
                if isinstance(exc, IntegrityError):
                    raise ConflictError("Нарушена целостность данных") from exc
        except IntegrityError as error:
            self.session.rollback()
            raise ConflictError("Нарушена целостность данных") from error
        finally:
            self.session.close()
