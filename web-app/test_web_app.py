"""Tests for the web app routes and database"""

from unittest.mock import patch, MagicMock
import pytest
from pymongo.errors import PyMongoError
from requests.exceptions import RequestException

import app
import db


@pytest.fixture(name="client")
def web_client():
    """Create a flask test client"""
    app.app.config["TESTING"] = True
    with app.app.test_client() as client:
        yield client


def test_home(client):
    """Test the main menu route"""
    response = client.get("/")
    assert response.status_code == 200


def test_play_valid_modes(client):
    """Test games modes"""
    assert client.get("/play/manual").status_code == 200
    assert client.get("/play/gesture").status_code == 200


def test_play_invalid_mode(client):
    """Test invalid game modes"""
    response = client.get("/play/invalid")
    assert response.status_code == 404
    assert b"invalid" in response.data


@patch("app.requests.post")
def test_track_proxy_success(mock_post, client):
    """test forwarding fram to ml client successes"""
    mock_response = MagicMock()
    mock_response.json.return_value = {"found": True, "x": 0.5, "y": 0.5}
    mock_response.status_code = 200
    mock_post.return_value = mock_response

    response = client.post("/api/track", data={"frame_id": "1"})
    assert response.status_code == 200
    assert response.json["found"] is True


@patch("app.requests.post")
def test_track_proxy_ml_offline(mock_post, client):
    """test the proxy handling when ml client is down"""
    mock_post.side_effect = RequestException("Connection refused")

    response = client.post("/api/track", data={"frame_id": "1"})
    assert response.status_code == 500
    assert "could not reach ml client" in response.json["error"].lower()


@patch("app.save_score")
def test_post_score_success(mock_save, client):
    """test saving a score"""
    response = client.post("/api/scores", json={"score": 500, "mode": "manual"})
    assert response.status_code == 201
    mock_save.assert_called_once_with(500, "manual")


@pytest.mark.parametrize(
    "score,mode",
    [
        (-10, "manual"),
        (20000, "manual"),
        (True, "manual"),
        ("500", "manual"),
        (500, "invalid"),
    ],
)
def test_post_score_invalid_payload(client, score, mode):
    """test rejecting invalid score payloads"""
    response = client.post("/api/scores", json={"score": score, "mode": mode})
    assert response.status_code == 400
    assert "error" in response.json


@patch("app.save_score")
def test_post_score_db_offline(mock_save, client):
    """test score route on a db outage"""
    mock_save.side_effect = PyMongoError("Database is down")

    response = client.post("/api/scores", json={"score": 500, "mode": "manual"})
    assert response.status_code == 503
    assert "database unavailable" in response.json["error"].lower()


@patch("app.get_top_scores")
def test_leaderboard_success(mock_get, client):
    """test fetching the leaderboard successfully"""
    mock_get.return_value = [{"score": 500, "mode": "manual"}]
    response = client.get("/api/leaderboard")
    assert response.status_code == 200
    assert response.json["scores"][0]["score"] == 500


@patch("app.get_top_scores")
def test_leaderboard_db_offline(mock_get, client):
    """test the leaderboard route on a db outage"""
    mock_get.side_effect = PyMongoError("Database is down")
    response = client.get("/api/leaderboard")
    assert response.status_code == 503
    assert "database unavailable" in response.json["error"].lower()


@patch("db.get_client")
def test_db_get_recent_results(mock_client):
    """test fetching recent tracking results"""
    mock_collection = MagicMock()
    mock_client.return_value.__getitem__.return_value.__getitem__.return_value = (
        mock_collection
    )

    mock_collection.find.return_value.sort.return_value.limit.return_value = [{"x": 1}]

    results = db.get_recent_results(limit=5)
    assert results == [{"x": 1}]


@patch("db.get_client")
def test_db_count_results(mock_client):
    """test count tracking results"""
    mock_collection = MagicMock()
    mock_client.return_value.__getitem__.return_value.__getitem__.return_value = (
        mock_collection
    )
    mock_collection.count_documents.return_value = 42

    count = db.count_results()
    assert count == 42


@patch("db.get_client")
def test_db_save_score(mock_client):
    """test saving score into the db"""
    mock_collection = MagicMock()
    mock_client.return_value.__getitem__.return_value.__getitem__.return_value = (
        mock_collection
    )

    doc = db.save_score(100, "manual")

    assert doc["score"] == 100
    assert doc["mode"] == "manual"
    mock_collection.insert_one.assert_called_once()


@patch("db.get_client")
def test_db_get_top_scores(mock_client):
    """test querying the top score"""
    mock_collection = MagicMock()
    mock_client.return_value.__getitem__.return_value.__getitem__.return_value = (
        mock_collection
    )
    mock_collection.find.return_value.sort.return_value.limit.return_value = [
        {"score": 900}
    ]

    scores = db.get_top_scores(limit=1)
    assert scores == [{"score": 900}]
