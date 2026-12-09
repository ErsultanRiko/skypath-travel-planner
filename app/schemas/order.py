from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict


class OrderStatus(str, Enum):
    pending = "pending"
    confirmed = "confirmed"
    cancelled = "cancelled"


class CartItemCreate(BaseModel):
    destination_id: int = Field(gt=0)
    travelers_count: int = Field(ge=1, le=20, default=1)
    start_date: str = Field(min_length=8, max_length=20)
    notes: Optional[str] = Field(default=None, max_length=500)


class CartItemUpdate(BaseModel):
    travelers_count: Optional[int] = Field(default=None, ge=1, le=20)
    start_date: Optional[str] = Field(default=None, min_length=8, max_length=20)
    notes: Optional[str] = Field(default=None, max_length=500)


class DestinationShort(BaseModel):
    id: int
    title: str
    country: str
    city: str
    duration_days: int
    price: float
    available_slots: int
    image_url: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


class CartItemRead(BaseModel):
    id: int
    destination_id: int
    travelers_count: int
    start_date: str
    notes: Optional[str] = None
    subtotal: float
    destination: DestinationShort


class CartSummary(BaseModel):
    items: list[CartItemRead]
    total_items: int
    total_travelers: int
    total_days: int
    subtotal_price: float
    discount_amount: float = 0.0
    final_price: float
    applied_promo: Optional[str] = None


class OrderCreate(BaseModel):
    contact_phone: str = Field(min_length=5, max_length=40)
    contact_email: Optional[str] = None
    promo_code: Optional[str] = None


class OrderStatusUpdate(BaseModel):
    status: OrderStatus


class OrderItemRead(BaseModel):
    id: int
    destination_id: Optional[int] = None
    destination_title: str
    country: str
    travelers_count: int
    start_date: str
    unit_price: float
    subtotal: float

    model_config = ConfigDict(from_attributes=True)


class OrderRead(BaseModel):
    id: int
    user_id: int
    user_email: Optional[str] = None
    contact_phone: str
    contact_email: str
    promo_code: Optional[str] = None
    discount_amount: float
    total_price: float
    status: OrderStatus
    created_at: datetime
    items: list[OrderItemRead]
