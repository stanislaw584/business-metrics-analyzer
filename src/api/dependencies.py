from src.uow import UnitOfWork


def get_uow() -> UnitOfWork:
    return UnitOfWork()
