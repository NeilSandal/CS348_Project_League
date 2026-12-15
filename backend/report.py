from datetime import date
from pathlib import Path

from sqlalchemy import text

from models import db

SQL_FILE = Path(__file__).resolve().parent.parent / "db" / "report_query.sql"


def _load_queries():
    sql = SQL_FILE.read_text()
    sql = "\n".join(line.split("--", 1)[0] for line in sql.splitlines())
    statements = [s.strip() for s in sql.split(";") if s.strip()]
    summary_sql, matches_sql = statements  
    return text(summary_sql), text(matches_sql)


SUMMARY_QUERY, MATCHES_QUERY = _load_queries()


def _number(value):
    return None if value is None else float(value)


def run_report(start: date | None, end: date | None,
               player_id: int | None, champion_id: int | None) -> dict:
    db.session.connection(execution_options={"isolation_level": "REPEATABLE READ"})
    params = {
        "start_date": start,
        "end_date": end,
        "player_id": player_id,
        "champion_id": champion_id,
    }
    stats = db.session.execute(SUMMARY_QUERY, params).mappings().one()
    rows = db.session.execute(MATCHES_QUERY, params).mappings().all()
    return {
        "matches": [
            {
                "match_id": r["match_id"],
                "match_date": r["match_date"].isoformat(),
                "opponent_team": r["opponent_team"],
                "game_type": r["game_type"],
                "won": r["won"],
                "duration_minutes": r["duration_minutes"],
            }
            for r in rows
        ],
        "stats": {
            "matches": stats["matches"],
            "win_rate_pct": _number(stats["win_rate_pct"]),
            "avg_duration_min": _number(stats["avg_duration_min"]),
            "kda": _number(stats["kda"]),
            "avg_cs": _number(stats["avg_cs"]),
        },
    }
