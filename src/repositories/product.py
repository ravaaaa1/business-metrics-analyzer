from src.models import Product
from src.repositories.base import SqlRepository


class SqlProductRepository(SqlRepository[Product]):
    model = Product
