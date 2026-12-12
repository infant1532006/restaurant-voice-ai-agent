"""Voice agent: LiveKit (audio) + Gemini Live (thinking and speaking) + our database tools."""
import asyncio
import logging
from typing import Optional

from dotenv import load_dotenv
from livekit import agents
from livekit.agents import Agent, AgentServer, AgentSession, RunContext, function_tool
from livekit.plugins import google

from app.agent.prompts import GREETING, SYSTEM_PROMPT
from app.tools import restaurant_tools as tools

load_dotenv()
logger = logging.getLogger("restaurant-agent")





async def safe_call(func, **kwargs):
    """Run a database tool without blocking the voice loop, and never crash the call."""
    logger.info("tool=%s args=%s", func.__name__, kwargs)
    try:
        results = await asyncio.to_thread(func, **kwargs)
        return {"results": results, "count": len(results)} if isinstance(results, list) else results
    except ValueError as err:  # bad input from the model: tell it what was wrong
        return {"error": str(err)}
    except Exception:
        logger.exception("tool failed: %s", func.__name__)
        return {"error": "The restaurant database is unavailable right now."}
class RestaurantAgent(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=SYSTEM_PROMPT)

    @function_tool
    async def search_restaurants(
        self,
        context: RunContext,
        city: Optional[str] = None,
        area: Optional[str] = None,
        cuisine: Optional[str] = None,
        price_range: Optional[str] = None,
        min_rating: Optional[float] = None,
        max_price: Optional[float] = None,
        delivery: Optional[bool] = None,
        sort_by: str = "best",
    ):
        """Search restaurants. Leave a filter empty if the customer did not mention it.

        Args:
            city: City name, for example Chennai.
            area: Neighbourhood inside the city.
            cuisine: Cuisine, for example Chinese or South Indian.
            price_range: One of Budget, Moderate, Premium, Luxury.
            min_rating: Minimum rating from 1 to 5.
            max_price: Maximum average meal price in rupees.
            delivery: True if the customer wants delivery.
            sort_by: best, rating, reviews or price_low.
        """
        return await safe_call(
            tools.search_restaurants, city=city, area=area, cuisine=cuisine,
            price_range=price_range, min_rating=min_rating, max_price=max_price,
            delivery=delivery, sort_by=sort_by, limit=3,
        )

    @function_tool
    async def recommend_restaurants(
        self,
        context: RunContext,
        city: str,
        cuisine: Optional[str] = None,
        price_range: Optional[str] = None,
        delivery: Optional[bool] = None,
    ):
        """Recommend the top restaurants in a city, ranked by rating and number of reviews.

        Args:
            city: City name. Required.
            cuisine: Optional cuisine.
            price_range: Optional, one of Budget, Moderate, Premium, Luxury.
            delivery: True if the customer wants delivery.
        """
        return await safe_call(
            tools.recommend_restaurants, city=city, cuisine=cuisine,
            price_range=price_range, delivery=delivery, limit=3,
        )

    @function_tool
    async def get_restaurant_details(self, context: RunContext, name_or_id: str):
        """Look up one restaurant by its name or ID.

        Args:
            name_or_id: Restaurant name (or part of it) or its ID.
        """
        return await safe_call(tools.get_restaurant, name_or_id=name_or_id)

    @function_tool
    async def compare_restaurants(self, context: RunContext, restaurant_ids: list[str]):
        """Compare 2 to 4 restaurants. Use the restaurant_id values from earlier results.

        Args:
            restaurant_ids: List of 2 to 4 restaurant IDs.
        """
        return await safe_call(tools.compare_restaurants, restaurant_ids=restaurant_ids)

    @function_tool
    async def list_available_cities_and_cuisines(self, context: RunContext):
        """List every city and cuisine that exists in the database."""
        return await safe_call(tools.list_options)


server = AgentServer()


@server.rtc_session()
async def entrypoint(ctx: agents.JobContext):
    global ACTIVE_ROOM
    ACTIVE_ROOM = ctx.room

    session = AgentSession(
        llm=google.realtime.RealtimeModel(model="gemini-4-live", voice="Kore", temperature=0.6),
    )
    await session.start(room=ctx.room, agent=RestaurantAgent())
    await session.generate_reply(instructions=GREETING)


if __name__ == "__main__":
    agents.cli.run_app(server)

    