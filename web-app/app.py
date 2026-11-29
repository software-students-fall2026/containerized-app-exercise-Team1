"""web app for the fruit ninja game"""

import requests
from flask import Flask, render_template, request, jsonify
from pymongo.errors import PyMongoError


from db import save_score, get_top_scores


app = Flask(__name__)
ML_CLIENT_URL = "http://ml-client:5000/track"


@app.route("/")
def home():
    """render main menu page"""
    return render_template("index.html")


@app.route("/play/<mode>")
def play(mode):
    """render the game page with option for manual and gesture"""
    if mode not in ["manual", "gesture"]:
        return "invalid", 404
    return render_template("game.html", mode=mode)


@app.route("/api/track", methods=["POST"])
def track():
    """forward webvame frames from the browers to th eml client container"""
    try:
        response = requests.post(
            ML_CLIENT_URL, files=request.files, data=request.form, timeout=3
        )
        return jsonify(response.json()), response.status_code
    except requests.exceptions.RequestException as e:
        return jsonify({"error": "could not reach ml client", "details": str(e)}), 500


ALLOWED_MODES = {"manual", "gesture"}
MAX_PLAUSIBLE_SCORE = 10_000


@app.route("/api/scores", methods=["POST"])
def post_score():
    """save the score of a finished game"""
    payload = request.get_json(silent=True) or {}
    score = payload.get("score")
    mode = payload.get("mode")

    if (
        not isinstance(score, int)
        or isinstance(score, bool)
        or not 0 <= score <= MAX_PLAUSIBLE_SCORE
    ):
        return jsonify({"error": "invalid score"}), 400
    if mode not in ALLOWED_MODES:
        return jsonify({"error": "invalid mode"}), 400

    try:
        save_score(score, mode)
        return jsonify({"ok": True}), 201
    except PyMongoError as error:
        return jsonify({"error": "database unavailable", "details": str(error)}), 503


@app.route("/api/leaderboard")
def leaderboard():
    """return the top 10 scores for the menu and game over screen"""
    try:
        return jsonify({"scores": get_top_scores(10)})
    except PyMongoError as error:
        return jsonify({"error": "database unavailable", "details": str(error)}), 503


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
