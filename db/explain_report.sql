-- =====================================================================
-- Runs the report's summary query under EXPLAIN ANALYZE, so you can
-- compare plans before and after adding indexes.
--
-- Use it on the large test database:
--     psql -U postgres -d scrim_tracker_big -f db/explain_report.sql
--
-- The query is the first query in report_query.sql, with the named
-- parameters replaced by numbered ones ($1 = start, $2 = end,
-- $3 = player_id, $4 = champion_id) so it can be PREPAREd. NULL means All.
-- =====================================================================

DEALLOCATE ALL;

PREPARE r(date,date,int,int) AS
WITH selected AS (
    SELECT mp.match_id, mp.kills, mp.deaths, mp.assists, mp.cs
    FROM match_participation mp
    JOIN match m ON m.match_id = mp.match_id
    WHERE (CAST($1  AS DATE)    IS NULL OR m.match_date  >= CAST($1  AS DATE))
      AND (CAST($2    AS DATE)    IS NULL OR m.match_date  <= CAST($2    AS DATE))
      AND (CAST($3   AS INTEGER) IS NULL OR mp.player_id   = CAST($3   AS INTEGER))
      AND (CAST($4 AS INTEGER) IS NULL OR mp.champion_id = CAST($4 AS INTEGER))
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

-- Default: Postgres plans each run with the actual values (a "custom plan").
-- To see the plan Postgres uses once it caches a generic plan for the
-- prepared statement, uncomment the next line and run the file again.
-- SET plan_cache_mode = force_generic_plan;

\echo '========== Date range: March 2025 =========='
EXPLAIN ANALYZE EXECUTE r('2025-03-01', '2025-03-31', NULL, NULL);

\echo '========== Player = 3 (Lumen) =========='
EXPLAIN ANALYZE EXECUTE r(NULL, NULL, 3, NULL);

\echo '========== Champion = 1 (Ahri) =========='
EXPLAIN ANALYZE EXECUTE r(NULL, NULL, NULL, 1);
