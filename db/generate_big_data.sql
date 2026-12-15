-- =====================================================================
-- Sample data for testing indexes. NOT part of the app's real data.
--
-- Run it in a SEPARATE database, after schema.sql and seed.sql:
--     createdb -U postgres scrim_tracker_big
--     psql -U postgres -d scrim_tracker_big -f db/schema.sql
--     psql -U postgres -d scrim_tracker_big -f db/seed.sql
--     psql -U postgres -d scrim_tracker_big -f db/generate_big_data.sql
--
-- Adds 20,000 matches (about 4 years of dates) with 5 of the 6 players
-- in each, so about 100,000 participation rows. Values are derived from
-- the match ID, so every run produces the same data, and every row
-- satisfies the schema's constraints:
--   * one row per player per match (one player sits out each match)
--   * champions unique within a match: (match_id + player_id) mod 12
--     differs for the 6 player IDs
--   * exactly one MVP per match, never the player who sat out
-- =====================================================================

BEGIN;

INSERT INTO match (match_date, opponent_team, won, duration_minutes, game_type_id)
SELECT DATE '2023-01-01' + (g % 1460),     -- spread over 4 years
       'Team ' || (g % 60),
       (g * 7) % 10 < 5,                   -- about half wins
       20 + (g * 13) % 26,                 -- 20 to 45 minutes
       1 + (g % 3)
FROM generate_series(1, 20000) AS g;

INSERT INTO match_participation
    (match_id, player_id, champion_id, kills, deaths, assists, cs, is_mvp)
SELECT m.match_id,
       p.player_id,
       ((m.match_id + p.player_id) % 12) + 1,
       (m.match_id * p.player_id) % 12,
       (m.match_id + 2 * p.player_id) % 9,
       (m.match_id + 3 * p.player_id) % 15,
       100 + (m.match_id * 7 + p.player_id * 13) % 250,
       p.player_id = ((m.match_id + 1) % 6) + 1
FROM match m
CROSS JOIN player p
WHERE m.match_id > 10                          -- leave the 10 seed matches alone
  AND p.player_id <> (m.match_id % 6) + 1;     -- this player sits out

COMMIT;

-- Refresh the planner's statistics so EXPLAIN reflects the new size.
ANALYZE;
