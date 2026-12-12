from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import RedirectResponse

from app.api.routes import router

app = FastAPI(title="Restaurant Discovery Agent", version="0.1.0")
app.include_router(router)


@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/docs")