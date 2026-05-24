from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, computed_field, model_validator


class Role(str, Enum):
    admin = "admin"
    viewer = "viewer"


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    role: Role


class LoginBody(BaseModel):
    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class StationeryItem(BaseModel):
    id: int
    name: str
    cost_price: float
    selling_price: float
    created_at: datetime
    updated_at: datetime
    items_left: int


class StationeryCreate(BaseModel):
    name: str
    cost_price: float
    selling_price: float
    items_left: int


class StationeryUpdate(BaseModel):
    name: Optional[str] = None
    cost_price: Optional[float] = None
    selling_price: Optional[float] = None
    items_left: Optional[int] = None


class GiftItem(BaseModel):
    id: int
    name: str
    cost_price: float
    selling_price: float
    created_at: datetime
    updated_at: datetime
    items_left: int


class GiftCreate(BaseModel):
    name: str
    cost_price: float
    selling_price: float
    items_left: int


class GiftUpdate(BaseModel):
    name: Optional[str] = None
    cost_price: Optional[float] = None
    selling_price: Optional[float] = None
    items_left: Optional[int] = None


class RentStatus(str, Enum):
    paid = "paid"
    unpaid = "unpaid"


class RentRecord(BaseModel):
    """Electricity: bill this month = (current − previous) × per_unit."""

    id: int
    shop_no: str
    monthly_price: float
    name: str
    customer_mobile: str = Field(min_length=1, max_length=32)
    electricity_prev_units: float = Field(
        ge=0, description="Meter reading already paid up to (e.g. last month)"
    )
    electricity_curr_units: float = Field(
        ge=0, description="Meter reading this month"
    )
    electricity_per_unit: float = Field(ge=0, description="Price per unit consumed")
    status: RentStatus
    shop_bill_month: datetime = Field(
        description="Calendar month for this shop rent row (stored as first day of month, UTC)"
    )
    bill_date: datetime

    @computed_field
    @property
    def electricity_bill_amount(self) -> float:
        used = self.electricity_curr_units - self.electricity_prev_units
        return max(0.0, used * self.electricity_per_unit)


class RentCreate(BaseModel):
    shop_no: str
    monthly_price: float
    name: str
    customer_mobile: str = Field(min_length=1, max_length=32)
    electricity_prev_units: float = Field(ge=0)
    electricity_curr_units: float = Field(ge=0)
    electricity_per_unit: float = Field(ge=0)
    status: RentStatus
    shop_bill_month: datetime
    bill_date: Optional[datetime] = None

    @model_validator(mode="after")
    def curr_gte_prev(self) -> "RentCreate":
        if self.electricity_curr_units < self.electricity_prev_units:
            raise ValueError("Current units must be greater than or equal to previous units")
        return self


class RentUpdate(BaseModel):
    shop_no: Optional[str] = None
    monthly_price: Optional[float] = None
    name: Optional[str] = None
    customer_mobile: Optional[str] = Field(None, min_length=1, max_length=32)
    electricity_prev_units: Optional[float] = Field(None, ge=0)
    electricity_curr_units: Optional[float] = Field(None, ge=0)
    electricity_per_unit: Optional[float] = Field(None, ge=0)
    status: Optional[RentStatus] = None
    shop_bill_month: Optional[datetime] = None
    bill_date: Optional[datetime] = None


class DueStatus(str, Enum):
    pending = "pending"
    paid = "paid"


class DueRecord(BaseModel):
    id: int
    customer_name: str
    details: str = Field(description="Items purchased, notes, etc.")
    contact_number: str = Field(min_length=1, max_length=32)
    amount: float = Field(ge=0)
    status: DueStatus
    created_at: datetime
    updated_at: datetime


class DueCreate(BaseModel):
    customer_name: str = Field(min_length=1, max_length=200)
    details: str = Field(default="", max_length=4000)
    contact_number: str = Field(min_length=1, max_length=32)
    amount: float = Field(ge=0)
    status: DueStatus


class DueUpdate(BaseModel):
    customer_name: Optional[str] = Field(None, min_length=1, max_length=200)
    details: Optional[str] = Field(None, max_length=4000)
    contact_number: Optional[str] = Field(None, min_length=1, max_length=32)
    amount: Optional[float] = Field(None, ge=0)
    status: Optional[DueStatus] = None
