from sqlalchemy import select

from src.models import User
from src.repositories.base import Repository


class ManagerRepository(Repository[User]):
    model = User

    def get(self, entity_id: int) -> User | None:
        manager = super().get(entity_id)
        return manager if manager and manager.role == "manager" else None

    def list_all(self) -> list[User]:
        stmt = select(User).where(User.role == "manager").order_by(User.id)
        return list(self.session.scalars(stmt))
