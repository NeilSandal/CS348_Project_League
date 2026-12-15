WITH selected AS (
    SELECT mp.match_id, mp.kills, mp.deaths, mp.assists, mp.cs
    FROM match_participation mp
    JOIN match m ON m.match_id = mp.match_id
    WHERE (CAST(:start_date  AS DATE)    IS NULL OR m.match_date  >= CAST(:start_date  AS DATE))
      AND (CAST(:end_date    AS DATE)    IS NULL OR m.match_date  <= CAST(:end_date    AS DATE))
      AND (CAST(:player_id   AS INTEGER) IS NULL OR mp.player_id   = CAST(:player_id   AS INTEGER))
      AND (CAST(:champion_id AS INTEGER) IS NULL OR mp.champion_id = CAST(:champion_id AS INTEGER))
),
selected_matches AS (
    SELECT m.match_id, m.won, m.duration_minutes
    FROM match m
    WHERE m.match_id IN (SELECT match_id FROM selected)  
)
SELECT
    (SELECT COUNT(*)                           FROM selected_matches) AS matches,
    (SELECT ROUND(100.0 * AVG(won::int), 1)    FROM selected_matches) AS win_rate_pct,
    (SELECT ROUND(AVG(duration_minutes), 1)    FROM selected_matches) AS avg_duration_min,
    (SELECT ROUND((SUM(kills) + SUM(assists))::numeric
                  / GREATEST(SUM(deaths), 1), 2) FROM selected)       AS kda,
    (SELECT ROUND(AVG(cs), 1)                  FROM selected)         AS avg_cs;

WITH selected AS (
    SELECT mp.match_id
    FROM match_participation mp
    JOIN match m ON m.match_id = mp.match_id
    WHERE (CAST(:start_date  AS DATE)    IS NULL OR m.match_date  >= CAST(:start_date  AS DATE))
      AND (CAST(:end_date    AS DATE)    IS NULL OR m.match_date  <= CAST(:end_date    AS DATE))
      AND (CAST(:player_id   AS INTEGER) IS NULL OR mp.player_id   = CAST(:player_id   AS INTEGER))
      AND (CAST(:champion_id AS INTEGER) IS NULL OR mp.champion_id = CAST(:champion_id AS INTEGER))
)
SELECT m.match_id, m.match_date, m.opponent_team, gt.name AS game_type,
       m.won, m.duration_minutes
FROM match m
JOIN game_type gt ON gt.game_type_id = m.game_type_id
WHERE m.match_id IN (SELECT match_id FROM selected)
ORDER BY m.match_date, m.match_id;
