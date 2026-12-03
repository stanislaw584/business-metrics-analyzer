from sqlalchemy.exc import IntegrityError

from src.database import SessionLocal
from src.domain.exceptions import ConflictError
from src.repositories.kpi import KpiRepository
from src.repositories.manager import ManagerRepository
from src.repositories.product import ProductRepository
from src.repositories.sale import SaleRepository


class UnitOfWork:
    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory

    def __enter__(self):
        self.session = self.session_factory()
        self.sales = SaleRepository(self.session)
        self.products = ProductRepository(self.session)
        self.managers = ManagerRepository(self.session)
        self.kpi = KpiRepository(self.session)
        return self

    def flush(self):
        self.session.flush()

    def __exit__(self, exc_type, exc, tb):
        try:
            if exc is None:
                self.session.commit()
            else:
                self.session.rollback()
                if isinstance(exc, IntegrityError):
                    raise ConflictError("Operation conflicts with stored data") from exc
        except IntegrityError as error:
            self.session.rollback()
            raise ConflictError("Operation conflicts with stored data") from error
        finally:
            self.session.close()
