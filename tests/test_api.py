from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    assert client.get("/api/health").json() == {"status": "ok"}


def test_search_returns_matching_rows():
    res = client.get("/api/restaurants/search", params={"city": "Chennai", "cuisine": "Chinese"})
    assert res.status_code == 200
    assert res.json() and all(r["city"] == "Chennai" for r in res.json())


def test_bad_rating_is_rejected():
    assert client.get("/api/restaurants/search", params={"min_rating": 9}).status_code == 422


def test_bad_price_range_is_rejected():
    assert client.get("/api/restaurants/search", params={"price_range": "cheap-ish"}).status_code == 422


def test_limit_above_10_is_rejected():
    assert client.get("/api/restaurants/search", params={"limit": 500}).status_code == 422


def test_unknown_restaurant_is_404():
    assert client.get("/api/restaurants/DOES-NOT-EXIST").status_code == 404


def test_compare_needs_two_ids():
    assert client.get("/api/restaurants/compare", params={"ids": ["RST00001"]}).status_code == 422
    ok = client.get("/api/restaurants/compare", params={"ids": ["RST00001", "RST00002"]})
    assert ok.status_code == 200 and len(ok.json()) == 2


def test_recommend():
    res = client.get("/api/restaurants/recommend", params={"city": "Chennai", "cuisine": "Chinese"})
    assert res.status_code == 200 and len(res.json()) <= 3


def test_options():
    assert "Chennai" in client.get("/api/options").json()["cities"]