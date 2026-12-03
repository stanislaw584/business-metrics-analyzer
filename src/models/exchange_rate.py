from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from src.database import Base


class ExchangeRate(Base):
    """Latest successfully imported quote for a pair in each UTC month."""

    __tablename__ = "exchange_rates"
    period: Mapped[str] = mapped_column(String(7), primary_key=True)
    pair: Mapped[str] = mapped_column(String(7), primary_key=True)
    rate: Mapped[str] = mapped_column(String(64))
