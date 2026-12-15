# LoL Scrim Tracker — API contract

Base URL: `http://127.0.0.1:5050/api`. Requests and responses are JSON.

## Design decisions

1. **One request saves a whole match.** A match carries its `participants` list, so creating or editing a match is one request and one transaction. A failure can't leave a match with half its players saved.
2. **Reads return IDs and names; writes send IDs only.** The matches table can show names without extra lookups, and the edit form can pre-select dropdowns from the IDs.
3. **PUT replaces the whole match, participants included.** It mirrors how the form saves: the form always sends everything.
4. **400 for every rejected write**, whether the API or the database caught the problem. The frontend handles one error case and shows the message.
5. **The API checks what the database can't**, such as the 1–5 participant rule, required fields and types. Duplicates, negative numbers, the one-MVP rule and unknown IDs are left to the constraints in `schema.sql`, and their errors are turned into readable messages.
6. **A missing or empty report filter means "All".** A dropdown's "All" option can just send an empty value.
7. **Dropdowns return `{id, name}`**, so one dropdown component works for all three lists.

## Conventions

- **Dates:** `"YYYY-MM-DD"` strings.
- **Field names:** the database column names (snake_case). Display names are added as `player`, `champion` and `game_type`.
- **Error body:** `{"error": "message a user can read"}`.

| Situation | Status |
|---|---|
| A read succeeded | 200 |
| A match was created | 201 |
| A match was updated | 200 |
| A match was deleted | 204, no body |
| The match ID doesn't exist | 404 |
| The request breaks one of the API's rules below | 400 |
| The database rejected it (duplicate player, negative kills, ...) | 400 |

## Rules the API checks itself

- The body is a JSON object with `match_date`, `opponent_team`, `won`, `duration_minutes`, `game_type_id` and `participants`.
- `match_date` is a valid `"YYYY-MM-DD"` date.
- `opponent_team` is a non-empty string of at most 50 characters.
- `won` is `true` or `false`.
- `duration_minutes` and `game_type_id` are whole numbers.
- `participants` is a list of 1 to 5 objects, each with whole-number `player_id`, `champion_id`, `kills`, `deaths`, `assists` and `cs`, and an optional `is_mvp` (`true`/`false`, default `false`).

Left to the database: duration above 0, no negative K/D/A/CS, a player at most once per match, a champion at most once per match, at most one MVP, and IDs that exist.

---

## Dropdowns

### GET /api/game-types

Every game type, in ID order. No parameters.

Response `200`:
```json
[
  {"id": 1, "name": "Scrim"},
  {"id": 2, "name": "Clash"},
  {"id": 3, "name": "Tournament"}
]
```

### GET /api/players

Every player, in ID order. `role` lets the dropdown show "Kairo (Top)".

Response `200`:
```json
[
  {"id": 1, "name": "Kairo", "role": "Top"},
  {"id": 2, "name": "Vexx", "role": "Jungle"},
  {"id": 3, "name": "Lumen", "role": "Mid"},
  {"id": 4, "name": "Arrowz", "role": "ADC"},
  {"id": 5, "name": "Halo", "role": "Support"},
  {"id": 6, "name": "Pip", "role": "Mid"}
]
```

### GET /api/champions

Every champion, sorted by name.

Response `200` (12 in total):
```json
[
  {"id": 1, "name": "Ahri"},
  {"id": 5, "name": "Darius"},
  {"id": 3, "name": "Jinx"}
]
```

---

## Matches (requirement 1)

### GET /api/matches

Every match with its participants, newest first (by date, then by ID). Participants are in `player_id` order.

Response `200`, one item shown (match 5):
```json
[
  {
    "match_id": 5,
    "match_date": "2026-10-22",
    "opponent_team": "Night Owls",
    "won": true,
    "duration_minutes": 33,
    "game_type_id": 1,
    "game_type": "Scrim",
    "participants": [
      {"player_id": 1, "player": "Kairo",  "champion_id": 5, "champion": "Darius",  "kills": 6, "deaths": 2, "assists": 5,  "cs": 230, "is_mvp": true},
      {"player_id": 2, "player": "Vexx",   "champion_id": 2, "champion": "Lee Sin", "kills": 5, "deaths": 4, "assists": 10, "cs": 150, "is_mvp": false},
      {"player_id": 3, "player": "Lumen",  "champion_id": 6, "champion": "Orianna", "kills": 7, "deaths": 2, "assists": 9,  "cs": 270, "is_mvp": false},
      {"player_id": 4, "player": "Arrowz", "champion_id": 3, "champion": "Jinx",    "kills": 8, "deaths": 3, "assists": 7,  "cs": 280, "is_mvp": false}
    ]
  }
]
```

### POST /api/matches

Creates a match and its participants in one transaction.

Request body (no IDs for the match itself; Postgres assigns `match_id`):
```json
{
  "match_date": "2026-11-09",
  "opponent_team": "Test Team",
  "won": false,
  "duration_minutes": 31,
  "game_type_id": 2,
  "participants": [
    {"player_id": 1, "champion_id": 5, "kills": 2, "deaths": 3, "assists": 4, "cs": 200, "is_mvp": false},
    {"player_id": 3, "champion_id": 1, "kills": 6, "deaths": 1, "assists": 5, "cs": 250, "is_mvp": true},
    {"player_id": 5, "champion_id": 4, "kills": 0, "deaths": 2, "assists": 9, "cs": 30,  "is_mvp": false}
  ]
}
```

Response `201`: the new match, in the same shape as one item of `GET /api/matches`, with its new `match_id` and the names filled in.

Errors:
- `400 {"error": "Missing field(s): opponent_team."}`: a rule above is broken.
- `400 {"error": "A player can only appear once in a match."}`: the database rejected it. Nothing is saved, not even the match row.

### PUT /api/matches/{id}

Replaces the match's fields and its whole participant list in one transaction. The body is the same as `POST`. Players left out of the list are removed from the match.

Response `200`: the updated match, in the same shape as one item of `GET /api/matches`.

Errors:
- `404 {"error": "Match 99 not found"}`
- `400` for the same reasons as `POST`. Nothing changes.

### DELETE /api/matches/{id}

Deletes the match. Its participant rows go with it (`ON DELETE CASCADE`).

Response `204`, no body.

Errors:
- `404 {"error": "Match 99 not found"}`

---

## Report (requirement 2)

### GET /api/report

Query parameters, all optional. Leaving one out, or sending it empty, means All:

| Parameter | Example | Meaning |
|---|---|---|
| `start` | `2026-10-15` | matches on or after this date |
| `end` | `2026-10-31` | matches on or before this date |
| `player_id` | `3` | matches this player played, and only their stats |
| `champion_id` | `1` | matches where this champion was played, and only those rows' stats |

Example: `GET /api/report?player_id=3` (scenario C in `db/expected_results.md`).

Response `200` (7 matches in total, first two shown):
```json
{
  "matches": [
    {"match_id": 1, "match_date": "2026-10-03", "opponent_team": "Iron Wolves", "game_type": "Scrim", "won": true,  "duration_minutes": 31},
    {"match_id": 2, "match_date": "2026-10-10", "opponent_team": "Night Owls",  "game_type": "Scrim", "won": false, "duration_minutes": 38}
  ],
  "stats": {
    "matches": 7,
    "win_rate_pct": 71.4,
    "avg_duration_min": 32.0,
    "kda": 6.6,
    "avg_cs": 255.7
  }
}
```

`matches` is in date order, oldest first. Stats are JSON numbers, so 6.60 arrives as `6.6`; the frontend formats them for display. When nothing matches, `matches` is `[]`, `stats.matches` is `0`, and every other stat is `null` (show "—").

Errors:
- `400 {"error": "player_id must be a whole number."}`
- `400 {"error": "start must be on or before end."}`

---

## Seed data reference

**IDs:** players 1 Kairo, 2 Vexx, 3 Lumen, 4 Arrowz, 5 Halo, 6 Pip. Champions 1 Ahri, 2 Lee Sin, 3 Jinx, 4 Thresh, 5 Darius, 6 Orianna, 7 Vi, 8 Kai'Sa, 9 Nautilus, 10 Ornn, 11 Syndra, 12 Lulu. Game types 1 Scrim, 2 Clash, 3 Tournament.

The expected report numbers for every scenario are in `db/expected_results.md`. `tests/check_api.py` checks the running API against this document and those numbers.
