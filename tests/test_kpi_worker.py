from decimal import Decimal
from unittest.mock import Mock, patch

import pytest
from celery.exceptions import Retry
from sqlalchemy.exc import OperationalError

from src.worker.tasks import KpiService, recalculate_kpi


def test_worker_result(monkeypatch):
    monkeypatch.setattr(KpiService, "calculate_for_month", lambda self, month: {"avg_check": Decimal("12.34")})
    assert recalculate_kpi.run("2026-01") == {"avg_check": "12.34"}


def test_worker_retries_database_error(monkeypatch):
    failure = OperationalError("SELECT", {}, Exception("locked"))
    monkeypatch.setattr(KpiService, "calculate_for_month", Mock(side_effect=failure))
    with patch.object(recalculate_kpi, "retry", side_effect=Retry()) as retry:
        with pytest.raises(Retry):
            recalculate_kpi.run("2026-01")
    retry.assert_called_once_with(exc=failure)
    assert recalculate_kpi.max_retries == 3


def test_worker_does_not_retry_programming_error(monkeypatch):
    monkeypatch.setattr(KpiService, "calculate_for_month", Mock(side_effect=ValueError("invalid")))
    with pytest.raises(ValueError, match="invalid"):
        recalculate_kpi.run("2026-01")
