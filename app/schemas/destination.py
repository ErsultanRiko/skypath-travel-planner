from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, Field, field_validator, ConfigDict


class TravelSeason(str, Enum):
    summer = "summer"
    winter = "winter"
    spring = "spring"
    autumn = "autumn"
    all_year = "all_year"


class DifficultyLevel(str, Enum):
    easy = "easy"
    moderate = "moderate"
    active = "active"


class CategoryCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    slug: str = Field(min_length=2, max_length=80)
    description: Optional[str] = Field(default=None, max_length=300)
    icon: str = Field(default="compass", max_length=40)

    @field_validator("name", "slug")
    @classmethod
    def not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Поле не может состоять только из пробелов")
        return cleaned


class CategoryRead(CategoryCreate):
    id: int

    model_config = ConfigDict(from_attributes=True)


class DestinationCreate(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    country: str = Field(min_length=2, max_length=100)
    city: str = Field(min_length=2, max_length=100)
    category_id: int = Field(gt=0)
    season: TravelSeason = TravelSeason.all_year
    difficulty: DifficultyLevel = DifficultyLevel.easy
    duration_days: int = Field(ge=1, le=60)
    price: float = Field(gt=0)
    available_slots: int = Field(ge=0, le=500, default=20)
    description: str = Field(min_length=10, max_length=3000)
    itinerary: Optional[str] = None
    included: Optional[str] = "Проживание, трансфер, медицинская страховка, сопровождение гида"
    image_url: Optional[str] = "/static/images/dest_borovoe.svg"
    is_featured: bool = False

    @field_validator("title", "country", "city")
    @classmethod
    def clean_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Текстовое поле не может состоять только из пробелов")
        return cleaned


class DestinationUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    country: Optional[str] = Field(default=None, min_length=2, max_length=100)
    city: Optional[str] = Field(default=None, min_length=2, max_length=100)
    category_id: Optional[int] = Field(default=None, gt=0)
    season: Optional[TravelSeason] = None
    difficulty: Optional[DifficultyLevel] = None
    duration_days: Optional[int] = Field(default=None, ge=1, le=60)
    price: Optional[float] = Field(default=None, gt=0)
    available_slots: Optional[int] = Field(default=None, ge=0, le=500)
    description: Optional[str] = Field(default=None, min_length=10, max_length=3000)
    itinerary: Optional[str] = None
    included: Optional[str] = None
    image_url: Optional[str] = None
    is_featured: Optional[bool] = None


class DestinationRead(BaseModel):
    id: int
    title: str
    country: str
    city: str
    category_id: int
    season: TravelSeason
    difficulty: DifficultyLevel
    duration_days: int
    price: float
    available_slots: int
    rating: float
    description: str
    itinerary: Optional[str] = None
    included: Optional[str] = None
    image_url: Optional[str] = None
    is_featured: bool
    created_at: datetime
    category: Optional[CategoryRead] = None

    model_config = ConfigDict(from_attributes=True)


class PaginatedDestinations(BaseModel):
    items: list[DestinationRead]
    total: int
    page: int
    size: int
    pages: int


class ReviewCreate(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str = Field(min_length=3, max_length=1000)

    @field_validator("comment")
    @classmethod
    def comment_not_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Текст отзыва слишком короткий")
        return cleaned


class ReviewUpdate(BaseModel):
    rating: Optional[int] = Field(default=None, ge=1, le=5)
    comment: Optional[str] = Field(default=None, min_length=3, max_length=1000)

    @field_validator("comment")
    @classmethod
    def comment_not_blank(cls, value: Optional[str]) -> Optional[str]:
        if value is None:
            return None
        cleaned = value.strip()
        if len(cleaned) < 3:
            raise ValueError("Текст отзыва слишком короткий")
        return cleaned


class ReviewRead(BaseModel):
    id: int
    destination_id: int
    destination_title: Optional[str] = None
    destination_country: Optional[str] = None
    user_id: int
    user_name: str
    user_avatar: Optional[str] = None
    rating: int
    comment: str
    created_at: datetime
    updated_at: Optional[datetime] = None
