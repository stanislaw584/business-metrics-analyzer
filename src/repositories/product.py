from src.models import Product
from src.repositories.base import Repository


class ProductRepository(Repository[Product]):
    model = Product
