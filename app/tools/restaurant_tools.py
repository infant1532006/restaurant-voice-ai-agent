"""Tools the AI agent can call. Every tool reads real rows from MySQL."""
from sqlalchemy import bindparam, text

from app.database.connection import engine

PRICE_RANGES = {"budget": "Budget", "moderate": "Moderate", "premium": "Premium", "luxury": "Luxury"}
MAX_LIMIT = 10

# Prices flagged as suspicious are hidden, so the agent never quotes bad data
COLUMNS = """
    restaurant_id, restaurant_name, cuisine, price_range, rating, review_count,
    CASE WHEN price_suspect = 1 THEN NULL ELSE average_meal_price_inr END AS average_meal_price_inr,
    seating_capacity, delivery_available, opening_year, city, area, state
"""

# Rating adjusted for review count, so 5.0 from 6 reviews doesn't beat 4.6 from 900
SCORE = (
    "((COALESCE(review_count, 0) / (COALESCE(review_count, 0) + 50)) * rating"
    " + (50 / (COALESCE(review_count, 0) + 50)) * 3.8)"
)

SORTS = {
    "best": f"{SCORE} DESC",
    "rating": "rating DESC",
    "reviews": "review_count DESC",
    "price_low": "average_meal_price_inr ASC",
}


def _run(sql, params=None, expanding=None):
    stmt = text(sql)
    if expanding:
        stmt = stmt.bindparams(bindparam(expanding, expanding=True))
    with engine.connect() as conn:
        rows = conn.execute(stmt, params or {}).mappings().all()
    result = []
    for row in rows:
        item = dict(row)
        if item.get("delivery_available") is not None:
            item["delivery_available"] = bool(item["delivery_available"])
        result.append(item)
    return result


def _price_range(value):
    key = value.strip().lower()
    if key not in PRICE_RANGES:
        raise ValueError(f"price_range must be one of {list(PRICE_RANGES.values())}")
    return PRICE_RANGES[key]


def search_restaurants(
    city=None, area=None, cuisine=None, price_range=None, min_rating=None,
    max_price=None, delivery=None, min_reviews=0, sort_by="best", limit=5,
):
    """Find restaurants matching the filters. Empty filters are ignored."""
    if sort_by not in SORTS:
        raise ValueError(f"sort_by must be one of {list(SORTS)}")
    limit = max(1, min(int(limit), MAX_LIMIT))

    where, params = ["1 = 1"], {"limit": limit, "min_reviews": int(min_reviews)}
    if city:
        where.append("city = :city"); params["city"] = city.strip()
    if area:
        where.append("area = :area"); params["area"] = area.strip()
    if cuisine:
        where.append("cuisine = :cuisine"); params["cuisine"] = cuisine.strip()
    if price_range:
        where.append("price_range = :price_range"); params["price_range"] = _price_range(price_range)
    if min_rating is not None:
        where.append("rating >= :min_rating"); params["min_rating"] = float(min_rating)
    if max_price is not None:
        where.append("price_suspect = 0 AND average_meal_price_inr <= :max_price")
        params["max_price"] = float(max_price)
    if delivery is not None:
        where.append("delivery_available = :delivery"); params["delivery"] = 1 if delivery else 0
    if sort_by == "price_low":
        where.append("price_suspect = 0 AND average_meal_price_inr IS NOT NULL")
    if sort_by == "best":
        where.append("rating IS NOT NULL")
    where.append("COALESCE(review_count, 0) >= :min_reviews")

    sql = f"SELECT {COLUMNS} FROM restaurants WHERE {' AND '.join(where)} ORDER BY {SORTS[sort_by]} LIMIT :limit"
    return _run(sql, params)


def get_restaurant(name_or_id):
    """Look up one restaurant by its ID or part of its name."""
    value = name_or_id.strip()
    sql = f"""SELECT {COLUMNS} FROM restaurants
              WHERE restaurant_id = :v OR restaurant_name LIKE :like LIMIT 5"""
    return _run(sql, {"v": value, "like": f"%{value}%"})


def compare_restaurants(restaurant_ids):
    """Return 2 to 4 restaurants side by side."""
    ids = [i.strip() for i in restaurant_ids]
    if not 2 <= len(ids) <= 4:
        raise ValueError("Give between 2 and 4 restaurant IDs")
    sql = f"SELECT {COLUMNS} FROM restaurants WHERE restaurant_id IN :ids"
    return _run(sql, {"ids": ids}, expanding="ids")


def recommend_restaurants(city, cuisine=None, price_range=None, delivery=None, limit=3):
    """Top picks: well rated AND reviewed by enough people."""
    return search_restaurants(
        city=city, cuisine=cuisine, price_range=price_range, delivery=delivery,
        min_reviews=20, sort_by="best", limit=limit,
    )


def list_options():
    """Valid cities and cuisines, so the agent never invents one."""
    cities = _run("SELECT DISTINCT city FROM restaurants ORDER BY city")
    cuisines = _run("SELECT DISTINCT cuisine FROM restaurants WHERE cuisine <> 'Unknown' ORDER BY cuisine")
    return {"cities": [c["city"] for c in cities], "cuisines": [c["cuisine"] for c in cuisines]}