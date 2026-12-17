import hashlib
import secrets

from src.domain.exceptions import ConflictError, NotFoundError
from src.models import User
from src.schemas.catalog import ManagerCreate, ManagerDetails, ManagerRead
from src.uow import UnitOfWork


class ManagerService:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def _find(self, manager_id: int) -> User:
        manager = self.uow.managers.get(manager_id)
        if manager is None:
            raise NotFoundError(f"Manager {manager_id} was not found")
        return manager

    def list(self) -> list[ManagerRead]:
        with self.uow as uow:
            return [ManagerRead.model_validate(row) for row in uow.managers.list_all()]

    def get(self, manager_id: int) -> ManagerRead:
        with self.uow:
            return ManagerRead.model_validate(self._find(manager_id))

    def create(self, data: ManagerCreate) -> ManagerRead:
        salt = secrets.token_bytes(16)
        digest = hashlib.scrypt(data.password.get_secret_value().encode(), salt=salt,
                                n=2**14, r=8, p=1, dklen=32)
        with self.uow as uow:
            manager = User(username=data.username, email=data.email, role="manager",
                           password_hash=f"scrypt:16384:8:1:{salt.hex()}:{digest.hex()}")
            uow.managers.add(manager)
            uow.flush()
            return ManagerRead.model_validate(manager)

    def update(self, manager_id: int, data: ManagerDetails) -> ManagerRead:
        with self.uow:
            manager = self._find(manager_id)
            manager.username = data.username
            manager.email = data.email
            return ManagerRead.model_validate(manager)

    def delete(self, manager_id: int) -> None:
        with self.uow as uow:
            manager = self._find(manager_id)
            if uow.sales.has_orders(manager_id):
                raise ConflictError("Manager has orders")
            uow.managers.delete(manager)
