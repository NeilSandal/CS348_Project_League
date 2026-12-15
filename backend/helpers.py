"""Helpers shared by the endpoints in app.py.

- match_to_dict: turns a Match into the JSON shape in docs/api.md.
- parse_match_payload: checks a create/edit request body against the
  "Rules the API checks itself" in docs/api.md.
- integrity_error_message: turns a database constraint error into a message
  a user can act on.
- optional_date / optional_int: read report filters, where a missing or
  empty value means "All".
"""

from datetime import date

from sqlalchemy.exc import IntegrityError

from models import Match

PG_INT_MAX = 2_147_483_647  # largest value a Postgres INTEGER column holds


class ValidationError(Exception):
    """A request broke one of the API's own rules. The message is shown to the user."""


# ---------------------------------------------------------------------------
# Match -> JSON
# ---------------------------------------------------------------------------

def match_to_dict(match: Match) -> dict:
    return {
        "match_id": match.match_id,
        "match_date": match.match_date.isoformat(),
        "opponent_team": match.opponent_team,
        "won": match.won,
        "duration_minutes": match.duration_minutes,
        "game_type_id": match.game_type_id,
        "game_type": match.game_type.name,
        "participants": [
            {
                "player_id": p.player_id,
                "player": p.player.summoner_name,
                "champion_id": p.champion_id,
                "champion": p.champion.name,
                "kills": p.kills,
                "deaths": p.deaths,
                "assists": p.assists,
                "cs": p.cs,
                "is_mvp": p.is_mvp,
            }
            for p in match.participants
        ],
    }


# ---------------------------------------------------------------------------
# Request body -> checked values
# ---------------------------------------------------------------------------

MATCH_FIELDS = ("match_date", "opponent_team", "won", "duration_minutes", "game_type_id")
PARTICIPANT_INT_FIELDS = ("player_id", "champion_id", "kills", "deaths", "assists", "cs")


def _whole_number(value, label: str) -> int:
    # bool is a subclass of int in Python, so rule it out explicitly.
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValidationError(f"{label} must be a whole number.")
    if abs(value) > PG_INT_MAX:
        raise ValidationError(f"{label} is too large.")
    return value


def parse_match_payload(data) -> tuple[dict, list[dict]]:
    """Check a POST/PUT body and return (match_fields, participant_rows).

    match_fields has the keyword arguments for Match(...); each participant row
    has the keyword arguments for MatchParticipation(...), without match_id.
    Raises ValidationError with a user-facing message if a rule is broken.
    Rules the database enforces (negative numbers, duplicates, one MVP,
    unknown IDs) are deliberately left to the database.
    """
    if not isinstance(data, dict):
        raise ValidationError("The request body must be a JSON object.")

    missing = [f for f in (*MATCH_FIELDS, "participants") if f not in data]
    if missing:
        raise ValidationError("Missing field(s): " + ", ".join(missing) + ".")

    match_date = None
    if isinstance(data["match_date"], str):
        try:
            match_date = date.fromisoformat(data["match_date"])
        except ValueError:
            pass
    if match_date is None:
        raise ValidationError("match_date must be a date like 2026-11-07.")

    opponent = data["opponent_team"]
    if not isinstance(opponent, str) or not opponent.strip():
        raise ValidationError("opponent_team can't be empty.")
    if len(opponent.strip()) > 50:
        raise ValidationError("opponent_team can be at most 50 characters.")

    if not isinstance(data["won"], bool):
        raise ValidationError("won must be true or false.")

    fields = {
        "match_date": match_date,
        "opponent_team": opponent.strip(),
        "won": data["won"],
        "duration_minutes": _whole_number(data["duration_minutes"], "duration_minutes"),
        "game_type_id": _whole_number(data["game_type_id"], "game_type_id"),
    }

    rows = data["participants"]
    if not isinstance(rows, list) or not 1 <= len(rows) <= 5:
        raise ValidationError("A match needs between 1 and 5 participants.")

    participants = []
    for i, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            raise ValidationError(f"Participant {i} must be a JSON object.")
        missing = [f for f in PARTICIPANT_INT_FIELDS if f not in row]
        if missing:
            raise ValidationError(f"Participant {i} is missing: " + ", ".join(missing) + ".")
        p = {f: _whole_number(row[f], f"Participant {i}'s {f}") for f in PARTICIPANT_INT_FIELDS}
        is_mvp = row.get("is_mvp", False)
        if not isinstance(is_mvp, bool):
            raise ValidationError(f"Participant {i}'s is_mvp must be true or false.")
        p["is_mvp"] = is_mvp
        participants.append(p)

    return fields, participants


# ---------------------------------------------------------------------------
# Database errors -> messages
# ---------------------------------------------------------------------------

# Constraint names come from schema.sql (or Postgres's default naming for
# unnamed constraints).
CONSTRAINT_MESSAGES = {
    "match_participation_pkey": "A player can only appear once in a match.",
    "one_champion_per_match": "Each champion can only be picked once per match.",
    "one_mvp_per_match": "Only one player can be MVP in a match.",
    "match_duration_minutes_check": "Duration must be more than 0 minutes.",
    "match_participation_kills_check": "Kills can't be negative.",
    "match_participation_deaths_check": "Deaths can't be negative.",
    "match_participation_assists_check": "Assists can't be negative.",
    "match_participation_cs_check": "CS can't be negative.",
    "match_game_type_id_fkey": "That game type doesn't exist.",
    "match_participation_player_id_fkey": "That player doesn't exist.",
    "match_participation_champion_id_fkey": "That champion doesn't exist.",
}


def integrity_error_message(err: IntegrityError) -> str:
    diag = getattr(err.orig, "diag", None)
    constraint = getattr(diag, "constraint_name", None)
    if constraint in CONSTRAINT_MESSAGES:
        return CONSTRAINT_MESSAGES[constraint]
    return "The database rejected this change: " + str(err.orig).splitlines()[0]


# ---------------------------------------------------------------------------
# Report filters
# ---------------------------------------------------------------------------

def optional_date(value: str | None, name: str) -> date | None:
    if value is None or value == "":
        return None
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValidationError(f"{name} must be a date like 2026-11-07.") from None


def optional_int(value: str | None, name: str) -> int | None:
    if value is None or value == "":
        return None
    try:
        return _whole_number(int(value), name)
    except ValueError:
        raise ValidationError(f"{name} must be a whole number.") from None
