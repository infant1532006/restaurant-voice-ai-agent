from sqlalchemy import Boolean, Column, Float, Index, Integer, SmallInteger, String
from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Restaurant(Base):
    __tablename__ = "restaurants"

    restaurant_id = Column(String(10), primary_key=True)
    restaurant_name = Column(String(100), nullable=False)
    cuisine = Column(String(50), nullable=False)
    price_range = Column(String(20), nullable=False)
    rating = Column(Float, nullable=True)
    review_count = Column(Integer, nullable=True)
    average_meal_price_inr = Column(Float, nullable=True)
    seating_capacity = Column(Integer, nullable=False)
    delivery_available = Column(Boolean, nullable=True)
    opening_year = Column(SmallInteger, nullable=False)
    city = Column(String(50), nullable=False)
    area = Column(String(80), nullable=False)
    state = Column(String(50), nullable=False)
    country = Column(String(50), nullable=False)
    price_suspect = Column(Boolean, nullable=False, default=False)

    # Indexes make searches fast, like the index at the back of a book
    __table_args__ = (
        Index("ix_city", "city"),
        Index("ix_cuisine", "cuisine"),
        Index("ix_price_range", "price_range"),
        Index("ix_rating", "rating"),
    )