import pytest

from app.tools.restaurant_tools import (
    compare_restaurants, get_restaurant, list_options,
    recommend_restaurants, search_restaurants,
)


def test_filters_city_and_cuisine():
    rows = search_restaurants(city="Chennai", cuisine="Chinese")
    assert 0 < len(rows) <= 5
    assert all(r["city"] == "Chennai" and r["cuisine"] == "Chinese" for r in rows)


def test_min_rating_is_respected():
    rows = search_restaurants(city="Chennai", min_rating=4.5, limit=10)
    assert rows and all(r["rating"] >= 4.5 for r in rows)


def test_limit_is_capped():
    assert len(search_restaurants(limit=500)) <= 10


def test_budget_and_delivery_filters():
    rows = search_restaurants(price_range="budget", delivery=True, limit=10)
    assert rows and all(r["price_range"] == "Budget" and r["delivery_available"] for r in rows)


def test_invalid_price_range_is_rejected():
    with pytest.raises(ValueError):
        search_restaurants(price_range="cheap-ish")


def test_sql_injection_returns_nothing():
    assert search_restaurants(city="Chennai' OR '1'='1") == []


def test_private_columns_never_returned():
    row = search_restaurants(limit=1)[0]
    assert "monthly_revenue_inr" not in row and "operating_cost_inr" not in row


def test_suspicious_price_is_hidden():
    row = get_restaurant("RST00078")[0]
    assert row["average_meal_price_inr"] is None


def test_compare_two_restaurants():
    assert len(compare_restaurants(["RST00001", "RST00002"])) == 2
    with pytest.raises(ValueError):
        compare_restaurants(["RST00001"])


def test_recommendations_have_enough_reviews():
    rows = recommend_restaurants(city="Chennai", cuisine="Chinese")
    assert rows and all(r["review_count"] >= 20 for r in rows)


def test_list_options():
    options = list_options()
    assert "Chennai" in options["cities"] and "Chinese" in options["cuisines"]