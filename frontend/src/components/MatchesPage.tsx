import { useEffect, useState } from "react";
import { deleteMatch, getMatches, type Match, type Option, type PlayerOption } from "../api"
import MatchesForm from "./MatchesForm";
import ResultMark from "./ResultMark";

export default function MatchesPage({players, champions, gameTypes}: {players: PlayerOption[]; champions: Option[]; gameTypes: Option[]}) {
    const [matches, setMatches] = useState<Match[]>([]);
    const [editing, setEditing] = useState<Match | null>(null);
    const [formOpen, setFormOpen] = useState(false);

    function load() {
        getMatches().then(setMatches);
    }

    useEffect(() => {
        load();
    }, []);

    async function removeMatch(matchId: number) {
        await deleteMatch(matchId);
        load();
    }

    return (
        <section>
            <div className="page-head">
                <div>
                    <h1>Matches</h1>
                    <p className="page-sub">
                        {matches.length} {matches.length === 1 ? "match" : "matches"} logged
                    </p>
                </div>
                <button className="btn btn-primary" onClick={() => { setEditing(null); setFormOpen(true); }}>
                    Add match
                </button>
            </div>

            {formOpen && (
                <MatchesForm
                    key={editing?.match_id ?? "new"}
                    match={editing}
                    players={players}
                    champions={champions}
                    gameTypes={gameTypes}
                    onSaved={() => { setFormOpen(false); load();}}
                    onCancel={() => { setFormOpen(false); }}
                />
            )}

            <div className="table-wrap">
                {matches.length === 0 ? (
                    <p className="empty">No matches logged yet. Use Add match to record your first scrim.</p>
                ) : (
                    <table className="data">
                        <thead>
                            <tr>
                                <th className="col-result"><span className="sr-only">Result</span></th>
                                <th>Date</th>
                                <th>Opponent</th>
                                <th>Type</th>
                                <th>Players</th>
                                <th><span className="sr-only">Actions</span></th>
                            </tr>
                        </thead>
                        <tbody>
                            {matches.map(match => (
                                <tr
                                    key={match.match_id}
                                    className={formOpen && editing?.match_id === match.match_id ? "is-editing" : undefined}
                                >
                                    <td className="col-result"><ResultMark won={match.won} /></td>
                                    <td className="nowrap">{match.match_date}</td>
                                    <td className="opponent">{match.opponent_team}</td>
                                    <td className="muted">{match.game_type}</td>
                                    <td>
                                        <ul className="lineup">
                                            {match.participants.map(p => (
                                                <li key={p.player_id}>
                                                    <span className="lineup-player">{p.player}</span>
                                                    <span className="lineup-champ">{p.champion}</span>
                                                    {p.is_mvp && <span className="mvp">MVP</span>}
                                                </li>
                                            ))}
                                        </ul>
                                    </td>
                                    <td>
                                        <div className="row-actions">
                                            <button
                                                className="btn btn-quiet"
                                                aria-label={`Edit match vs ${match.opponent_team}`}
                                                onClick={() => { setEditing(match); setFormOpen(true); }}
                                            >
                                                Edit
                                            </button>
                                            <button
                                                className="btn btn-quiet btn-danger"
                                                aria-label={`Delete match vs ${match.opponent_team}`}
                                                onClick={() => removeMatch(match.match_id)}
                                            >
                                                Delete
                                            </button>
                                        </div>
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                )}
            </div>
        </section>
    )
}
