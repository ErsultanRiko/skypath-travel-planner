from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, field_validator


class TicketStatus(str, Enum):
    open = "open"
    answered = "answered"
    closed = "closed"


class SupportTicketCreateUser(BaseModel):
    subject: str = Field(min_length=3, max_length=200)
    message: str = Field(min_length=3, max_length=2000)
    order_id: Optional[int] = Field(default=None, gt=0)

    @field_validator("subject", "message")
    @classmethod
    def not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Поле должно содержать не менее 3 символов")
        return cleaned


class SupportTicketCreateAdmin(BaseModel):
    user_id: int = Field(gt=0)
    subject: str = Field(min_length=3, max_length=200)
    message: str = Field(min_length=3, max_length=2000)
    order_id: Optional[int] = Field(default=None, gt=0)

    @field_validator("subject", "message")
    @classmethod
    def not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Поле должно содержать не менее 3 символов")
        return cleaned


class SupportMessageCreate(BaseModel):
    body: str = Field(min_length=1, max_length=2000)

    @field_validator("body")
    @classmethod
    def body_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Сообщение не может быть пустым")
        return cleaned


class SupportStatusUpdate(BaseModel):
    status: TicketStatus


class SupportMessageRead(BaseModel):
    id: int
    ticket_id: int
    sender_id: Optional[int] = None
    sender_role: str
    sender_name: str
    body: str
    is_read_by_user: bool
    is_read_by_admin: bool
    created_at: datetime


class SupportTicketRead(BaseModel):
    id: int
    user_id: int
    user_full_name: str
    user_email: str
    order_id: Optional[int] = None
    initiated_by: str
    subject: str
    status: TicketStatus
    unread_count: int = 0
    created_at: datetime
    updated_at: datetime
    messages: list[SupportMessageRead]
