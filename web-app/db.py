"""MongoDB helpers for the web app."""

import os
from datetime import datetime, timezone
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


def save_score(score, mode):
    """Insert one score and return the doc"""
    doc = {
        "score": int(score),
        "mode": mode,
        "created_at": datetime.now(timezone.utc),
    }
    get_db()["scores"].insert_one(doc)
    doc.pop("_id", None)
    return doc


def get_top_scores(limit=10):
    """Return the top scores with the highest first"""
    cursor = (
        get_db()["scores"]
        .find({}, {"_id":0})
        .sort("score", DESCENDING)
        .limit(limit)
    )
    return list(cursor)