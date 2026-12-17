from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, SecretStr


class ProductData(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=100)
    category: str = Field(min_length=1, max_length=50)
    price: Decimal = Field(ge=0, max_digits=10, decimal_places=2)
    description: str | None = None


class ProductRead(ProductData):
    model_config = ConfigDict(from_attributes=True)
    id: int


class ManagerDetails(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    username: str = Field(min_length=1, max_length=50)
    email: str = Field(pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$", max_length=100)


class ManagerCreate(ManagerDetails):
    password: SecretStr = Field(min_length=8, max_length=256)


class ManagerRead(ManagerDetails):
    model_config = ConfigDict(from_attributes=True)
    id: int
