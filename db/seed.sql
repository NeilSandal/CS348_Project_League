-- =====================================================================
-- LoL Scrim Tracker — deterministic seed data
--
-- Run after schema.sql:
--     psql -d scrim_tracker -f seed.sql
--
-- Built on purpose to catch report bugs (see expected_results.md):
--   * matches 5 and 9 have only 4 logged players  -> exposes the row-grain bug
--   * match 7 is on Oct 31, match 8 on Nov 1      -> tests the inclusive end date
--   * Pip subs at mid in matches 6, 8, 10         -> player filter is non-trivial
--   * Ahri is played by two different players     -> champion filter spans players
--   * Kairo has 0 deaths in match 9               -> tests the max(deaths, 1) rule
--   * match 8 has no MVP                          -> MVP is optional
--   * champion "Kai'Sa" contains an apostrophe     -> handy for Stage 3 injection demo
-- =====================================================================

BEGIN;

TRUNCATE match_participation, match, game_type, champion, player RESTART IDENTITY CASCADE;

INSERT INTO player (player_id, summoner_name, main_role) VALUES
    (1, 'Kairo',  'Top'),
    (2, 'Vexx',   'Jungle'),
    (3, 'Lumen',  'Mid'),
    (4, 'Arrowz', 'ADC'),
    (5, 'Halo',   'Support'),
    (6, 'Pip',    'Mid');      -- sub

INSERT INTO champion (champion_id, name) VALUES
    (1, 'Ahri'),     (2, 'Lee Sin'),   (3, 'Jinx'),     (4, 'Thresh'),
    (5, 'Darius'),   (6, 'Orianna'),   (7, 'Vi'),       (8, 'Kai''Sa'),
    (9, 'Nautilus'), (10, 'Ornn'),     (11, 'Syndra'),  (12, 'Lulu');

INSERT INTO game_type (game_type_id, name) VALUES
    (1, 'Scrim'), (2, 'Clash'), (3, 'Tournament');

--                match_id  date          opponent        won    min  game_type
INSERT INTO match (match_id, match_date, opponent_team, won, duration_minutes, game_type_id) VALUES
    ( 1, '2026-10-03', 'Iron Wolves',  TRUE,  31, 1),
    ( 2, '2026-10-10', 'Night Owls',   FALSE, 38, 1),
    ( 3, '2026-10-14', 'Iron Wolves',  TRUE,  27, 1),
    ( 4, '2026-10-15', 'Red Comets',   FALSE, 42, 3),
    ( 5, '2026-10-22', 'Night Owls',   TRUE,  33, 1),   -- only 4 players logged
    ( 6, '2026-10-29', 'Golden Geese', FALSE, 36, 2),
    ( 7, '2026-10-31', 'Red Comets',   TRUE,  29, 3),   -- last day of October
    ( 8, '2026-11-01', 'Iron Wolves',  FALSE, 35, 1),   -- first day of November
    ( 9, '2026-11-04', 'Golden Geese', TRUE,  24, 2),   -- only 4 players logged
    (10, '2026-11-06', 'Night Owls',   FALSE, 40, 1);

-- Players: 1 Kairo, 2 Vexx, 3 Lumen, 4 Arrowz, 5 Halo, 6 Pip
-- Champions: 1 Ahri, 2 Lee Sin, 3 Jinx, 4 Thresh, 5 Darius, 6 Orianna,
--            7 Vi, 8 Kai'Sa, 9 Nautilus, 10 Ornn, 11 Syndra, 12 Lulu
INSERT INTO match_participation
    (match_id, player_id, champion_id, kills, deaths, assists, cs, is_mvp) VALUES
    -- match 1 (W)
    ( 1, 1,  5,  4, 2,  6, 210, FALSE),
    ( 1, 2,  2,  6, 3,  9, 160, FALSE),
    ( 1, 3,  1,  9, 1,  7, 245, TRUE ),
    ( 1, 4,  3,  7, 2,  8, 270, FALSE),
    ( 1, 5,  4,  1, 3, 15,  35, FALSE),
    -- match 2 (L)
    ( 2, 1, 10,  2, 5,  4, 260, FALSE),
    ( 2, 2,  7,  3, 6,  5, 170, FALSE),
    ( 2, 3,  6,  4, 4,  6, 290, FALSE),
    ( 2, 4,  8,  5, 4,  4, 310, TRUE ),
    ( 2, 5,  9,  0, 7,  9,  40, FALSE),
    -- match 3 (W)
    ( 3, 1,  5,  5, 1,  3, 190, FALSE),
    ( 3, 2,  2,  4, 2, 11, 140, FALSE),
    ( 3, 3, 11,  8, 0,  6, 220, FALSE),
    ( 3, 4,  3, 10, 1,  5, 240, TRUE ),
    ( 3, 5, 12,  0, 2, 17,  30, FALSE),
    -- match 4 (L)
    ( 4, 1, 10,  1, 4,  7, 300, FALSE),
    ( 4, 2,  7,  2, 5,  8, 190, FALSE),
    ( 4, 3,  1,  6, 5,  5, 330, TRUE ),
    ( 4, 4,  8,  4, 3,  6, 360, FALSE),
    ( 4, 5,  4,  0, 6, 10,  45, FALSE),
    -- match 5 (W) — Halo not logged
    ( 5, 1,  5,  6, 2,  5, 230, TRUE ),
    ( 5, 2,  2,  5, 4, 10, 150, FALSE),
    ( 5, 3,  6,  7, 2,  9, 270, FALSE),
    ( 5, 4,  3,  8, 3,  7, 280, FALSE),
    -- match 6 (L) — Pip subs at mid
    ( 6, 1, 10,  2, 3,  5, 250, FALSE),
    ( 6, 2,  7,  3, 5,  6, 165, FALSE),
    ( 6, 6,  1,  3, 6,  4, 240, FALSE),
    ( 6, 4,  8,  6, 4,  5, 290, TRUE ),
    ( 6, 5,  9,  1, 5,  8,  38, FALSE),
    -- match 7 (W)
    ( 7, 1,  5,  3, 2,  8, 200, FALSE),
    ( 7, 2,  2,  7, 1, 12, 155, TRUE ),
    ( 7, 3, 11,  6, 2,  9, 235, FALSE),
    ( 7, 4,  3,  9, 2,  7, 255, FALSE),
    ( 7, 5, 12,  1, 3, 18,  32, FALSE),
    -- match 8 (L) — Pip subs at mid, no MVP
    ( 8, 1,  5,  2, 4,  3, 240, FALSE),
    ( 8, 2,  7,  2, 5,  4, 150, FALSE),
    ( 8, 6, 11,  4, 5,  3, 260, FALSE),
    ( 8, 4,  3,  5, 3,  4, 300, FALSE),
    ( 8, 5,  4,  0, 4,  8,  40, FALSE),
    -- match 9 (W) — Vexx not logged
    ( 9, 1, 10,  3, 0,  9, 180, FALSE),
    ( 9, 3,  1, 11, 1,  6, 200, TRUE ),
    ( 9, 4,  8,  7, 1,  8, 215, FALSE),
    ( 9, 5,  9,  2, 1, 14,  25, FALSE),
    -- match 10 (L) — Pip subs at mid
    (10, 1,  5,  3, 5,  4, 280, FALSE),
    (10, 2,  2,  4, 6,  5, 185, FALSE),
    (10, 6,  1,  5, 5,  6, 310, TRUE ),
    (10, 4,  3,  6, 4,  5, 335, FALSE),
    (10, 5, 12,  0, 5, 11,  42, FALSE);

-- Explicit IDs above don't advance the identity counters, so move each one past
-- the highest ID. Otherwise the app's first INSERT would reuse id 1 and fail.
SELECT setval(pg_get_serial_sequence('player',    'player_id'),    (SELECT MAX(player_id)    FROM player));
SELECT setval(pg_get_serial_sequence('champion',  'champion_id'),  (SELECT MAX(champion_id)  FROM champion));
SELECT setval(pg_get_serial_sequence('game_type', 'game_type_id'), (SELECT MAX(game_type_id) FROM game_type));
SELECT setval(pg_get_serial_sequence('match',     'match_id'),     (SELECT MAX(match_id)     FROM match));

COMMIT;
