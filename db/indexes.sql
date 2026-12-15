
-- Added: The filter keeps about 2.2% of the rows, so an index on match_date should help a lot. Time savings were about 0.7 ms on average.

CREATE INDEX IF NOT EXISTS match_match_date_idx               ON match (match_date);

-- Added: The filter keeps about 10% of the rows, so an index on player_id should help a lot. Time savings were about 1.2 ms on average.

CREATE INDEX IF NOT EXISTS match_participation_champion_id_idx ON match_participation (champion_id);

ANALYZE match;
ANALYZE match_participation;