import os
import uuid
from datetime import timedelta

from livekit import api
from typing import Annotated, Literal, Optional

from fastapi import APIRouter, HTTPException, Query

from app.tools import restaurant_tools as tools

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    return {"status": "ok"}


@router.get("/options")
def options():
    """Valid cities and cuisines."""
    return tools.list_options()


@router.get("/restaurants/search")
def search(
    city: Optional[str] = Query(None, max_length=50),
    area: Optional[str] = Query(None, max_length=80),
    cuisine: Optional[str] = Query(None, max_length=50),
    price_range: Optional[str] = Query(None, max_length=20),
    min_rating: Optional[float] = Query(None, ge=1, le=5),
    max_price: Optional[float] = Query(None, gt=0),
    delivery: Optional[bool] = None,
    sort_by: Literal["best", "rating", "reviews", "price_low"] = "best",
    limit: int = Query(5, ge=1, le=10),
):
    try:
        return tools.search_restaurants(
            city=city, area=area, cuisine=cuisine, price_range=price_range,
            min_rating=min_rating, max_price=max_price, delivery=delivery,
            sort_by=sort_by, limit=limit,
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err))


@router.get("/restaurants/recommend")
def recommend(
    city: str = Query(..., max_length=50),
    cuisine: Optional[str] = Query(None, max_length=50),
    price_range: Optional[str] = Query(None, max_length=20),
    delivery: Optional[bool] = None,
    limit: int = Query(3, ge=1, le=10),
):
    try:
        return tools.recommend_restaurants(
            city=city, cuisine=cuisine, price_range=price_range, delivery=delivery, limit=limit
        )
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err))


@router.get("/restaurants/compare")
def compare(ids: Annotated[list[str], Query(min_length=2, max_length=4)]):
    return tools.compare_restaurants(ids)


# This must stay last, so "search" and "compare" aren't mistaken for names
@router.get("/restaurants/{identifier}")
def detail(identifier: str):
    rows = tools.get_restaurant(identifier)
    if not rows:
        raise HTTPException(status_code=404, detail="Restaurant not found")
    return rows

@router.get("/token")
def token():
    """Short-lived pass for one browser visitor to join a private voice room."""
    room = f"visit-{uuid.uuid4().hex[:10]}"
    jwt = (
        api.AccessToken(os.getenv("LIVEKIT_API_KEY"), os.getenv("LIVEKIT_API_SECRET"))
        .with_identity(f"guest-{uuid.uuid4().hex[:8]}")
        .with_name("Guest")
        .with_grants(api.VideoGrants(room_join=True, room=room))
        .with_ttl(timedelta(minutes=15))
        .to_jwt()
    )
    return {"token": jwt, "url": os.getenv("LIVEKIT_URL")}