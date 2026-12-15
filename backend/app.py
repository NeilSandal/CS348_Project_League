import os
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from flask_cors import CORS
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError  
from sqlalchemy.orm import selectinload

from helpers import (
    ValidationError,
    integrity_error_message,  
    match_to_dict,
    optional_date,
    optional_int,
    parse_match_payload,  
)
from models import Champion, GameType, Match, MatchParticipation, Player, db
from report import run_report

load_dotenv(Path(__file__).with_name(".env"))
database_url = os.environ.get("DATABASE_URL")
if not database_url:
    raise RuntimeError(
        "DATABASE_URL is not set. Copy backend/.env.example to backend/.env "
        "and put your Postgres password in it."
    )

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_ECHO"] = True
# Serverless: keep one warm connection, and test it first since Neon closes idle ones.
app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True, "pool_size": 1}

CORS(app)
db.init_app(app)


def error(message: str, status: int):
    return jsonify({"error": message}), status


def match_not_found(match_id: int):
    return error(f"Match {match_id} not found", 404)


@app.errorhandler(404)
def handle_404(_e):
    return error("Not found", 404)


@app.errorhandler(405)
def handle_405(_e):
    return error("Method not allowed", 405)

@app.get("/api/hello")
def hello():
    return jsonify({"message": "Hello World!"})


@app.get("/api/health")
def health():
    matches = db.session.scalar(select(func.count()).select_from(Match))
    participations = db.session.scalar(select(func.count()).select_from(MatchParticipation))
    return jsonify({"database": "ok", "matches": matches, "participations": participations})

@app.get("/api/players")
def list_players():
    players = db.session.scalars(select(Player).order_by(Player.player_id)).all()
    return jsonify([{"id": p.player_id, "name": p.summoner_name, "role": p.main_role} for p in players])


@app.get("/api/champions")
def list_champions():
    champions = db.session.scalars(select(Champion).order_by(Champion.name)).all()
    return jsonify([{"id": c.champion_id, "name": c.name} for c in champions])


@app.get("/api/game-types")
def list_game_types():
    game_types = db.session.scalars(select(GameType).order_by(GameType.game_type_id)).all()
    return jsonify([{"id": g.game_type_id, "name": g.name} for g in game_types])


@app.get("/api/matches")
def list_matches():

    matches = db.session.scalars(
        select(Match)
        .options(
            selectinload(Match.game_type),
            selectinload(Match.participants).selectinload(MatchParticipation.player),
            selectinload(Match.participants).selectinload(MatchParticipation.champion),
        )
        .order_by(Match.match_date.desc(), Match.match_id.desc())
    ).all()
    return jsonify([match_to_dict(m) for m in matches])


@app.post("/api/matches")
def create_match():
    try:
        fields, rows = parse_match_payload(request.get_json(silent=True))
    except ValidationError as e:
        return error(str(e), 400)

    match = Match(**fields, participants=[MatchParticipation(**row) for row in rows])
    db.session.add(match)
    try:
        db.session.commit()
    except IntegrityError as e:
        db.session.rollback()
        return error(integrity_error_message(e), 400)
    return jsonify(match_to_dict(match)), 201

@app.put("/api/matches/<int:match_id>")
def update_match(match_id: int):
    match = db.session.get(Match, match_id, with_for_update=True)
    if match is None:
        return match_not_found(match_id)

    try:
        fields, rows = parse_match_payload(request.get_json(silent=True))
    except ValidationError as e:
        return error(str(e), 400)

    for name, value in fields.items():
        setattr(match, name, value)

    match.participants.clear()
    db.session.flush()
    match.participants = [MatchParticipation(**row) for row in rows]

    try:
        db.session.commit()
    except IntegrityError as e:
        db.session.rollback()
        return error(integrity_error_message(e), 400)
    return jsonify(match_to_dict(match)), 200




@app.delete("/api/matches/<int:match_id>")
def delete_match(match_id: int):
    match = db.session.get(Match, match_id)
    if match is None:
        return match_not_found(match_id)
    db.session.delete(match)
    db.session.commit()
    return "", 204


@app.get("/api/report")
def report():
    try:
        start = optional_date(request.args.get("start"), "start")
        end = optional_date(request.args.get("end"), "end")
        player_id = optional_int(request.args.get("player_id"), "player_id")
        champion_id = optional_int(request.args.get("champion_id"), "champion_id")
    except ValidationError as e:
        return error(str(e), 400)
    if start and end and start > end:
        return error("start must be on or before end.", 400)
    return jsonify(run_report(start, end, player_id, champion_id))


if __name__ == "__main__":
    app.run(debug=True, port=5050)
