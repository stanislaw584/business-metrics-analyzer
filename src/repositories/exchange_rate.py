from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from src.models import ExchangeRate


def save_rates(uow, period, rates):
    with uow:
        insert = sqlite_insert if uow.session.get_bind().dialect.name == "sqlite" else pg_insert
        for pair, rate in sorted(rates.items()):
            if rate is not None:
                statement = insert(ExchangeRate).values(period=period, pair=pair, rate=str(rate))
                uow.session.execute(statement.on_conflict_do_update(
                    index_elements=["period", "pair"], set_={"rate": statement.excluded.rate},
                ))
