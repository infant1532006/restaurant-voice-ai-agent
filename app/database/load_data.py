from pathlib import Path

import pandas as pd

from app.database.connection import engine
from app.database.models import Base

CSV_PATH = Path(__file__).resolve().parents[2] / "data" / "processed" / "restaurants_clean.csv"


def load() -> None:
    df = pd.read_csv(CSV_PATH, dtype={"review_count": "Int64", "delivery_available": "Int64"})

    # Start fresh each time, so running this twice never creates duplicates
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)

    df.to_sql("restaurants", engine, if_exists="append", index=False, chunksize=1000)
    print(f"Loaded {len(df)} restaurants")


if __name__ == "__main__":
    load()