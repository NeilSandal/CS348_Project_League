"""Checks the running API against docs/api.md and db/expected_results.md.

1. Reload the database:   psql -U postgres -d scrim_tracker -f db/seed.sql
2. Start Flask:           python backend/app.py
3. In another terminal:   python tests/check_api.py

It creates, edits and deletes one test match, and flips match 10 to a win and
back, so the data ends where it started. Uses only the standard library.
"""

import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:5050/api"
passed = failed = 0


def call(method, path, body=None):
    data = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(BASE + path, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as resp:
            raw = resp.read()
            return resp.status, (json.loads(raw) if raw else None)
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, (json.loads(raw) if raw else None)
        except ValueError:
            return e.code, raw.decode(errors="replace")[:200]


def check(name, ok, detail=None):
    global passed, failed
    if ok:
        passed += 1
        print(f"  PASS  {name}")
    else:
        failed += 1
        print(f"  FAIL  {name}" + (f"\n          got: {detail}" if detail is not None else ""))
    return ok


def section(title):
    print(f"\n{title}")


def counts():
    return call("GET", "/health")[1]


def as_payload(match):
    """A match from GET /api/matches, turned back into a POST/PUT body."""
    return {
        "match_date": match["match_date"],
        "opponent_team": match["opponent_team"],
        "won": match["won"],
        "duration_minutes": match["duration_minutes"],
        "game_type_id": match["game_type_id"],
        "participants": [
            {k: p[k] for k in ("player_id", "champion_id", "kills", "deaths", "assists", "cs", "is_mvp")}
            for p in match["participants"]
        ],
    }


def find_match(match_id):
    return next((m for m in call("GET", "/matches")[1] if m["match_id"] == match_id), None)


# ---------------------------------------------------------------------------
try:
    status, health = call("GET", "/health")
except urllib.error.URLError:
    print("Can't reach Flask at http://127.0.0.1:5050. Start it with: python backend/app.py")
    sys.exit(2)

section("Database")
if not check("freshly seeded (10 matches, 48 participation rows)",
             status == 200 and health.get("matches") == 10 and health.get("participations") == 48, health):
    print("\nReload with: psql -U postgres -d scrim_tracker -f db/seed.sql   then run this again.")
    sys.exit(1)

# ---------------------------------------------------------------------------
section("Dropdowns")
s, players = call("GET", "/players")
check("GET /players returns 6 players as {id, name, role}",
      s == 200 and len(players) == 6 and players[0] == {"id": 1, "name": "Kairo", "role": "Top"}, players)
s, champs = call("GET", "/champions")
check("GET /champions returns 12 champions sorted by name",
      s == 200 and len(champs) == 12 and champs[0] == {"id": 1, "name": "Ahri"}
      and [c["name"] for c in champs] == sorted(c["name"] for c in champs), champs)
s, types = call("GET", "/game-types")
check("GET /game-types returns Scrim, Clash, Tournament",
      s == 200 and types == [{"id": 1, "name": "Scrim"}, {"id": 2, "name": "Clash"}, {"id": 3, "name": "Tournament"}], types)

# ---------------------------------------------------------------------------
section("List matches")
s, matches = call("GET", "/matches")
check("GET /matches returns 10 matches, newest first",
      s == 200 and [m["match_id"] for m in matches] == list(range(10, 0, -1)),
      [m.get("match_id") for m in matches] if isinstance(matches, list) else matches)
MATCH_5 = {
    "match_id": 5, "match_date": "2026-10-22", "opponent_team": "Night Owls", "won": True,
    "duration_minutes": 33, "game_type_id": 1, "game_type": "Scrim",
    "participants": [
        {"player_id": 1, "player": "Kairo", "champion_id": 5, "champion": "Darius", "kills": 6, "deaths": 2, "assists": 5, "cs": 230, "is_mvp": True},
        {"player_id": 2, "player": "Vexx", "champion_id": 2, "champion": "Lee Sin", "kills": 5, "deaths": 4, "assists": 10, "cs": 150, "is_mvp": False},
        {"player_id": 3, "player": "Lumen", "champion_id": 6, "champion": "Orianna", "kills": 7, "deaths": 2, "assists": 9, "cs": 270, "is_mvp": False},
        {"player_id": 4, "player": "Arrowz", "champion_id": 3, "champion": "Jinx", "kills": 8, "deaths": 3, "assists": 7, "cs": 280, "is_mvp": False},
    ],
}
check("match 5 matches the example in docs/api.md", find_match(5) == MATCH_5, find_match(5))

# ---------------------------------------------------------------------------
section("Report (expected values from db/expected_results.md)")
SCENARIOS = [
    ("A no filters", "", list(range(1, 11)), (10, 50.0, 33.5, 3.5, 199.7)),
    ("B Oct 15 - Oct 31", "start=2026-10-15&end=2026-10-31", [4, 5, 6, 7], (4, 50.0, 35.0, 3.42, 211.3)),
    ("C player = Lumen", "player_id=3", [1, 2, 3, 4, 5, 7, 9], (7, 71.4, 32.0, 6.6, 255.7)),
    ("D champion = Ahri", "champion_id=1", [1, 4, 6, 9, 10], (5, 40.0, 34.6, 3.44, 265.0)),
    ("E Lumen on Ahri", "player_id=3&champion_id=1", [1, 4, 9], (3, 66.7, 32.3, 6.29, 258.3)),
    ("F Kairo, Nov 4 only", "player_id=1&start=2026-11-04&end=2026-11-04", [9], (1, 100.0, 24.0, 12.0, 180.0)),
    ("G Vexx on Ahri (empty)", "player_id=2&champion_id=1", [], (0, None, None, None, None)),
    ("A again, with empty filters meaning All", "start=&end=&player_id=&champion_id=", list(range(1, 11)), (10, 50.0, 33.5, 3.5, 199.7)),
]
STAT_KEYS = ("matches", "win_rate_pct", "avg_duration_min", "kda", "avg_cs")


def report(query):
    s, body = call("GET", "/report" + ("?" + query if query else ""))
    if s != 200:
        return None, None, (s, body)
    return [m["match_id"] for m in body["matches"]], tuple(body["stats"][k] for k in STAT_KEYS), None


for name, query, want_ids, want_stats in SCENARIOS:
    ids, stats, err = report(query)
    check(f"{name}: matches {want_ids}, stats {want_stats}",
          err is None and ids == want_ids and stats == want_stats, err or (ids, stats))

s, body = call("GET", "/report?player_id=abc")
check("player_id=abc is rejected with 400", s == 400 and "error" in body, (s, body))
s, body = call("GET", "/report?start=2026-11-01&end=2026-10-01")
check("start after end is rejected with 400", s == 400 and "error" in body, (s, body))

# ---------------------------------------------------------------------------
section("Create (POST /api/matches)")
NEW = {
    "match_date": "2026-11-09", "opponent_team": "Test Team", "won": False,
    "duration_minutes": 31, "game_type_id": 2,
    "participants": [
        {"player_id": 1, "champion_id": 5, "kills": 2, "deaths": 3, "assists": 4, "cs": 200, "is_mvp": False},
        {"player_id": 3, "champion_id": 1, "kills": 6, "deaths": 1, "assists": 5, "cs": 250, "is_mvp": True},
        {"player_id": 5, "champion_id": 4, "kills": 0, "deaths": 2, "assists": 9, "cs": 30, "is_mvp": False},
    ],
}
s, created = call("POST", "/matches", NEW)
create_works = s != 501
new_id = None
if not create_works:
    print("  SKIP  create isn't implemented yet (501). Edit and delete-of-a-new-match checks are skipped too.")
else:
    ok = check("valid match is created with 201 and returned in the list format",
               s == 201 and isinstance(created, dict) and isinstance(created.get("match_id"), int)
               and created.get("opponent_team") == "Test Team" and created.get("game_type") == "Clash"
               and [(p["player"], p["champion"], p["is_mvp"]) for p in created.get("participants", [])]
               == [("Kairo", "Darius", False), ("Lumen", "Ahri", True), ("Halo", "Thresh", False)],
               (s, created))
    if ok:
        new_id = created["match_id"]
        check("new match shows up first in GET /matches", call("GET", "/matches")[1][0]["match_id"] == new_id)
        check("database now has 11 matches and 51 participation rows",
              counts() == {"database": "ok", "matches": 11, "participations": 51}, counts())

    before = counts()
    bad_bodies = [
        ("missing opponent_team", {k: v for k, v in NEW.items() if k != "opponent_team"}),
        ("6 participants", {**NEW, "participants": NEW["participants"] * 2}),
        ("won is a string", {**NEW, "won": "yes"}),
        ("same player twice (database rejects it)", {**NEW, "participants": [NEW["participants"][0], {**NEW["participants"][1], "player_id": 1}]}),
        ("negative kills (database rejects it)", {**NEW, "participants": [{**NEW["participants"][0], "kills": -1}]}),
        ("unknown champion 999 (database rejects it)", {**NEW, "participants": [{**NEW["participants"][0], "champion_id": 999}]}),
    ]
    for label, body in bad_bodies:
        s, resp = call("POST", "/matches", body)
        check(f"rejected with 400 and an error message: {label}",
              s == 400 and isinstance(resp, dict) and isinstance(resp.get("error"), str), (s, resp))
    check("nothing was half-saved by the rejected requests", counts() == before, (before, counts()))

# ---------------------------------------------------------------------------
section("Edit (PUT /api/matches/<id>)")
s, resp = call("PUT", "/matches/5", as_payload(MATCH_5))
edit_works = s != 501
if not edit_works:
    print("  SKIP  edit isn't implemented yet (501).")
else:
    check("PUT match 5 with its own data returns 200 and leaves it unchanged",
          s == 200 and resp == MATCH_5 and find_match(5) == MATCH_5, (s, resp))
    s, resp = call("PUT", "/matches/99999", as_payload(MATCH_5))
    check("unknown match gives 404", s == 404 and isinstance(resp, dict) and "error" in resp, (s, resp))

    if new_id is not None:
        # Kairo and Lumen swap champions, the MVP moves from Lumen to Kairo,
        # Halo is dropped and Arrowz is added. Swapping champions and moving the
        # MVP to a lower player_id both break uniqueness for a moment if the old
        # rows are updated in place, so this also checks the old rows are
        # removed before the new ones go in.
        EDITED = {
            **NEW, "opponent_team": "Test Team Edited", "won": True, "duration_minutes": 27,
            "participants": [
                {"player_id": 1, "champion_id": 1, "kills": 8, "deaths": 0, "assists": 3, "cs": 220, "is_mvp": True},
                {"player_id": 3, "champion_id": 5, "kills": 2, "deaths": 2, "assists": 6, "cs": 190, "is_mvp": False},
                {"player_id": 4, "champion_id": 3, "kills": 5, "deaths": 1, "assists": 4, "cs": 260, "is_mvp": False},
            ],
        }
        s, resp = call("PUT", f"/matches/{new_id}", EDITED)
        check("swap champions, move the MVP, drop a player, add a player: 200",
              s == 200 and isinstance(resp, dict) and resp.get("opponent_team") == "Test Team Edited" and resp.get("won") is True
              and [(p["player"], p["champion"], p["is_mvp"]) for p in resp.get("participants", [])]
              == [("Kairo", "Ahri", True), ("Lumen", "Darius", False), ("Arrowz", "Jinx", False)], (s, resp))
        check("the edit is saved (GET shows the same thing)", find_match(new_id) == resp, find_match(new_id))
        saved = find_match(new_id)
        s, resp = call("PUT", f"/matches/{new_id}", {**EDITED, "participants": [EDITED["participants"][0]] * 2})
        check("edit with the same player twice gives 400", s == 400 and isinstance(resp, dict) and "error" in resp, (s, resp))
        check("the rejected edit changed nothing", find_match(new_id) == saved, find_match(new_id))

# ---------------------------------------------------------------------------
section("Delete (DELETE /api/matches/<id>)")
if new_id is not None:
    s, resp = call("DELETE", f"/matches/{new_id}")
    check("deleting the test match gives 204", s == 204, (s, resp))
    check("its participation rows are gone too (back to 10 / 48)",
          counts() == {"database": "ok", "matches": 10, "participations": 48}, counts())
    s, resp = call("DELETE", f"/matches/{new_id}")
    check("deleting it again gives 404", s == 404, (s, resp))
else:
    s, resp = call("DELETE", "/matches/99999")
    check("deleting an unknown match gives 404", s == 404 and isinstance(resp, dict) and "error" in resp, (s, resp))

# ---------------------------------------------------------------------------
section("Report before and after an edit (the demo's before/after)")
if edit_works:
    match_10 = find_match(10)
    s, _ = call("PUT", "/matches/10", {**as_payload(match_10), "won": True})
    if check("match 10 flipped to a win", s == 200, s):
        for name, query, want in [("A no filters", "", 60.0), ("D champion = Ahri", "champion_id=1", 60.0),
                                  ("B Oct 15 - Oct 31 (unchanged)", "start=2026-10-15&end=2026-10-31", 50.0),
                                  ("C player = Lumen (unchanged)", "player_id=3", 71.4)]:
            _, stats, err = report(query)
            check(f"{name}: win rate {want}", err is None and stats[1] == want, err or stats)
        s, _ = call("PUT", "/matches/10", as_payload(match_10))
        _, stats, _ = report("")
        check("match 10 put back to a loss (A is 50.0 again)", s == 200 and stats[1] == 50.0, (s, stats))
else:
    print("  SKIP  needs edit.")

# ---------------------------------------------------------------------------
print(f"\n{passed} passed, {failed} failed")
sys.exit(1 if failed else 0)
