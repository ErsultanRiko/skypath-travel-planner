from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Float, Text, Boolean, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from app.database import Base


class Category(Base):
    __tablename__ = "categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(80), unique=True, nullable=False)
    slug = Column(String(80), unique=True, nullable=False)
    description = Column(String(300), nullable=True)
    icon = Column(String(40), default="compass", nullable=False)

    destinations = relationship("Destination", back_populates="category", cascade="all, delete-orphan")


class Destination(Base):
    __tablename__ = "destinations"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), index=True, nullable=False)
    country = Column(String(100), index=True, nullable=False)
    city = Column(String(100), nullable=False)
    category_id = Column(Integer, ForeignKey("categories.id", ondelete="CASCADE"), nullable=False)
    season = Column(String(20), default="all_year", nullable=False)
    difficulty = Column(String(20), default="easy", nullable=False)
    duration_days = Column(Integer, nullable=False)
    price = Column(Float, nullable=False)
    available_slots = Column(Integer, default=20, nullable=False)
    rating = Column(Float, default=4.8, nullable=False)
    description = Column(Text, nullable=False)
    itinerary = Column(Text, nullable=True)
    included = Column(String(400), default="Проживание, трансфер, медицинская страховка, сопровождение гида")
    image_url = Column(String(300), default="/static/images/dest_borovoe.svg")
    is_featured = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    category = relationship("Category", back_populates="destinations")
    reviews = relationship("Review", back_populates="destination", cascade="all, delete-orphan")
    favorites = relationship("Favorite", back_populates="destination", cascade="all, delete-orphan")


class Review(Base):
    __tablename__ = "reviews"

    id = Column(Integer, primary_key=True, index=True)
    destination_id = Column(Integer, ForeignKey("destinations.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    rating = Column(Integer, nullable=False)
    comment = Column(Text, nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)
    updated_at = Column(DateTime, nullable=True)

    destination = relationship("Destination", back_populates="reviews")
    user = relationship("User", back_populates="reviews")


class Favorite(Base):
    __tablename__ = "favorites"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    destination_id = Column(Integer, ForeignKey("destinations.id", ondelete="CASCADE"), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc), nullable=False)

    user = relationship("User", back_populates="favorites")
    destination = relationship("Destination", back_populates="favorites")
