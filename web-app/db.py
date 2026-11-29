"""MongoDB helpers for the web app."""

import os
from functools import lru_cache

from pymongo import DESCENDING, MongoClient


@lru_cache(maxsize=1)
def get_client():
    """Return one shared MongoClient, created the first time it's needed."""
    uri = os.getenv("MONGO_URI", "mongodb://localhost:27017")
    return MongoClient(uri, serverSelectionTimeoutMS=2000)


def get_db():
    """Return the project's database."""
    return get_client()[os.getenv("MONGO_DB", "fruit_ninja")]


def get_recent_results(limit=20):
    """Return the newest tracking results, newest first."""
    cursor = (
        get_db()["tracking_results"]
        .find({}, {"_id": 0})
        .sort("created_at", DESCENDING)
        .limit(limit)
    )
    return list(cursor)


def count_results():
    """Return how many tracking results have been saved."""
    return get_db()["tracking_results"].count_documents({})
