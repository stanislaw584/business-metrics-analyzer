from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier

from sqlalchemy import create_engine, func, select
from sqlalchemy.orm import sessionmaker

from src.database import Base
from src.models import Kpi, Sale
from src.services.kpi_service import KpiService
from src.uow import UnitOfWork


def test_recalculation_updates_existing_month(sample):
    service = KpiService(UnitOfWork(sessionmaker(bind=sample.get_bind())))
    expected = {
        "revenue": Decimal("1500.00"), "cost": Decimal("1000.00"),
        "avg_check": Decimal("150.00"), "profitability": Decimal("33.33"),
    }
    assert service.calculate_for_month("2026-01") == expected
    sale = sample.scalars(select(Sale).where(Sale.month == "2026-01")).first()
    sale.revenue += 100
    sample.commit()
    assert service.calculate_for_month("2026-01")["revenue"] == Decimal("1600.00")
    stored = {row.metric_name: row.value for row in sample.scalars(select(Kpi))}
    assert stored["revenue"] == Decimal("1600.00")
    assert len(stored) == sample.scalar(select(func.count(Kpi.id))) == 4


def test_empty_month(session):
    service = KpiService(UnitOfWork(sessionmaker(bind=session.get_bind())))
    assert list(service.calculate_for_month("2026-03").values()) == [Decimal("0.00")] * 4


def test_simultaneous_recalculation(tmp_path):
    engine = create_engine(f"sqlite:///{tmp_path / 'kpi.db'}")
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine)
    start = Barrier(2)

    def calculate():
        start.wait(timeout=10)
        return KpiService(UnitOfWork(factory)).calculate_for_month("2026-01")

    try:
        with ThreadPoolExecutor(max_workers=2) as pool:
            jobs = [pool.submit(calculate) for _ in range(2)]
            assert jobs[0].result(timeout=15) == jobs[1].result(timeout=15)
        with factory() as db:
            assert db.scalar(select(func.count(Kpi.id))) == 4
    finally:
        engine.dispose()


def test_monthly_total_above_previous_column_limit(sample):
    sales = sample.scalars(select(Sale).where(Sale.month == "2026-01")).all()
    for sale in sales:
        sale.revenue = Decimal("90000000.25")
    sample.commit()
    service = KpiService(UnitOfWork(sessionmaker(bind=sample.get_bind())))
    expected = Decimal("180000000.50")
    assert service.calculate_for_month("2026-01")["revenue"] == expected
    assert sample.scalar(select(Kpi.value).where(Kpi.metric_name == "revenue")) == expected
