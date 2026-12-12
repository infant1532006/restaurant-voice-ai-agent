import asyncio
import os

from dotenv import load_dotenv

load_dotenv()


def check_gemini():
    from google import genai

    client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))
    count = len(list(client.models.list()))
    print("Gemini key OK:", count, "models visible")


async def check_livekit():
    from livekit import api

    async with api.LiveKitAPI() as lk:
        rooms = await lk.room.list_rooms(api.ListRoomsRequest())
        print("LiveKit keys OK: rooms =", len(rooms.rooms))


for name, check in [("Gemini", check_gemini), ("LiveKit", lambda: asyncio.run(check_livekit()))]:
    try:
        check()
    except Exception as err:
        print(f"{name} FAILED:", type(err).__name__, str(err)[:150])