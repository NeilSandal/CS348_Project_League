# Expected results — check the app against these

Load a fresh database first (`schema.sql`, then `seed.sql`). Every number below was computed two independent ways: plain Python over the raw rows, and `report_query.sql` running in PostgreSQL 16 through SQLAlchemy `text()` with bound parameters. Both agree on every scenario.

## Report rules

- **Selected rows:** participations in the date range (inclusive) that also match the player and champion filters when those are set.
- **Selected matches:** the distinct matches those rows belong to.
- **Matches, win rate, avg duration:** computed over selected matches, each match counted once.
- **KDA, avg CS:** computed over selected rows.
- **KDA:** $\dfrac{\sum K + \sum A}{\max(\sum D,\ 1)}$
- **Rounding:** win rate and avg duration to 1 decimal, KDA to 2, avg CS to 1.

## Scenarios

| | Filters | Match IDs | W–L | Win % | Avg min | KDA | Avg CS |
|---|---|---|---|---|---|---|---|
| A | none | 1–10 | 5–5 | 50.0 | 33.5 | 3.50 | 199.7 |
| B | Oct 15 – Oct 31 | 4, 5, 6, 7 | 2–2 | 50.0 | 35.0 | 3.42 | 211.3 |
| C | Player = Lumen | 1, 2, 3, 4, 5, 7, 9 | 5–2 | 71.4 | 32.0 | 6.60 | 255.7 |
| D | Champion = Ahri | 1, 4, 6, 9, 10 | 2–3 | 40.0 | 34.6 | 3.44 | 265.0 |
| E | Lumen + Ahri | 1, 4, 9 | 2–1 | 66.7 | 32.3 | 6.29 | 258.3 |
| F | Kairo, Nov 4 – Nov 4 | 9 | 1–0 | 100.0 | 24.0 | 12.00 | 180.0 |
| G | Vexx + Ahri | none | 0–0 | — | — | — | — |

### Raw sums (for checking by hand)

| | Kills | Deaths | Assists | Total CS | Rows | Total minutes |
|---|---|---|---|---|---|---|
| A | 202 | 159 | 354 | 9587 | 48 | 335 |
| B | 80 | 67 | 149 | 4015 | 19 | 140 |
| C | 51 | 15 | 48 | 1790 | 7 | 224 |
| D | 34 | 18 | 28 | 1325 | 5 | 173 |
| E | 26 | 7 | 18 | 775 | 3 | 97 |
| F | 3 | 0 | 9 | 180 | 1 | 24 |

For example, A's KDA is $\frac{202 + 354}{159} = 3.497 \to 3.50$.

## Wrong values that point to a specific bug

| If you see… | The bug is… |
|---|---|
| A shows **47.9%** win rate or **33.7** min | Win rate or duration averaged over joined rows instead of distinct matches (the row-grain bug). B would show 47.4% / 35.1. |
| B shows **3** matches (no match 7) | End date treated as exclusive, or compared against a timestamp. |
| F errors out or shows nothing for KDA | Division by zero: missing the max(deaths, 1) rule. |
| G shows **0** instead of "—" | NULL from an empty result rendered as 0. |

The row-grain bug only shows up in A and B. With a player or champion filter there's exactly one row per match, so C–F come out the same either way. A and B are the tests that catch it.

## Before/after demo (requirement 2b)

Edit match 10 (Nov 6 vs Night Owls) from **Loss → Win**, then rerun:

| | Before | After | Why |
|---|---|---|---|
| A (no filters) | 5–5, 50.0% | **6–4, 60.0%** | match 10 counts |
| D (Ahri) | 2–3, 40.0% | **3–2, 60.0%** | Pip played Ahri in match 10 |
| B (Oct 15–31) | 50.0% | 50.0% (unchanged) | match 10 is outside the range |
| C (Lumen) | 71.4% | 71.4% (unchanged) | Lumen didn't play match 10 |

The two unchanged rows are worth showing too: they prove the filters actually exclude data.

## Constraints verified in PostgreSQL

Each of these was attempted against the seeded database and rejected:

| Attempt | Rejected by |
|---|---|
| Same player twice in a match | `match_participation_pkey` |
| Same champion twice in a match | `one_champion_per_match` |
| Second MVP in a match | `one_mvp_per_match` (partial unique index) |
| Negative kills | `match_participation_kills_check` |
| 0-minute match | `match_duration_minutes_check` |
| Participation for a nonexistent player | `match_participation_player_id_fkey` |
| Invalid role ("Carry") | `player_main_role_check` |
| Deleting a champion that's been played | FK restrict on `champion_id` |
| Deleting a player with match history | FK restrict on `player_id` |

Also verified:
- Deleting match 10 removes its 5 participation rows (cascade).
- A new match inserted without an ID gets the next free ID, so the identity counters were reset correctly after seeding.
- IDs can skip numbers after a failed or rolled-back insert. That's normal Postgres behavior, not a bug: sequences don't roll back.
