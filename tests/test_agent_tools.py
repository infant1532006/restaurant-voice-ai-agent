import asyncio

from app.agent.voice_agent import RestaurantAgent, safe_call


def test_safe_call_turns_bad_input_into_error():
    def bad():
        raise ValueError("price_range must be one of ...")

    result = asyncio.run(safe_call(bad))
    assert "error" in result


def test_safe_call_hides_unexpected_crashes():
    def boom():
        raise RuntimeError("secret internal detail")

    result = asyncio.run(safe_call(boom))
    assert result == {"error": "The restaurant database is unavailable right now."}


def test_agent_exposes_five_tools():
    agent = RestaurantAgent()
    names = {t.info.name for t in agent.tools}
    assert names == {
        "search_restaurants", "recommend_restaurants", "get_restaurant_details",
        "compare_restaurants", "list_available_cities_and_cuisines",
    }