import { useState } from "react";
import { createMatch, updateMatch, type Match, type MatchInput, type Option, type PlayerOption } from "../api";

const SLOTS = 5
const EMPTY_ROW = { player_id: "", champion_id: "", kills: "0", deaths: "0", assists: "0", cs: "0", is_mvp: false}
type MatchRow = typeof EMPTY_ROW

function initialRows(match: Match | null): MatchRow[] {
    const filled: MatchRow[] = (match?.participants ?? []).map(p => ({
        player_id: String(p.player_id),
        champion_id: String(p.champion_id),
        kills: String(p.kills),
        deaths: String(p.deaths),
        assists: String(p.assists),
        cs: String(p.cs),
        is_mvp: p.is_mvp,
     }))
    return [...filled, ...Array(SLOTS - filled.length).fill(EMPTY_ROW)]
}

const STAT_FIELDS = [
    { field: "kills", label: "Kills", short: "K" },
    { field: "deaths", label: "Deaths", short: "D" },
    { field: "assists", label: "Assists", short: "A" },
    { field: "cs", label: "CS", short: "CS" },
] as const

export default function MatchesForm({match, players, champions, gameTypes, onSaved, onCancel}: {match: Match | null; players: PlayerOption[]; champions: Option[]; gameTypes: Option[]; onSaved: () => void; onCancel: () => void}) {
    const [matchDate, setMatchDate] = useState(match?.match_date ?? "")
    const [opponentTeam, setOpponentTeam] = useState(match?.opponent_team ?? "")
    const [won, setWon] = useState(match?.won ?? false)
    const [durationMinutes, setDurationMinutes] = useState(match?.duration_minutes ?? 0)
    const [gameTypeId, setGameTypeId] = useState(match?.game_type_id)
    const [rows, setRows] = useState<MatchRow[]>(() => initialRows(match))
    const [error, setError] = useState<string | null>(null)

    function updateRow(i: number, field: keyof MatchRow, value: string | boolean) {
        setRows(rows.map((row, j) => (j === i ? { ...row, [field]: value } : row)));
    }

    async function save() {
        setError("")

         if (rows.some(r => r.player_id && !r.champion_id)) {
            setError("All players must have a champion selected.")
            return;
        }

        const input: MatchInput = {
            match_date: matchDate,
            opponent_team: opponentTeam,
            won,
            duration_minutes: durationMinutes,
            game_type_id: gameTypeId ?? 0,

            participants: rows.filter(r => r.player_id !== "").map(r => ({
                player_id: parseInt(r.player_id),
                champion_id: parseInt(r.champion_id),
                kills: parseInt(r.kills),
                deaths: parseInt(r.deaths),
                assists: parseInt(r.assists),
                cs: parseInt(r.cs),
                is_mvp: r.is_mvp,
            })),
        };

        try {
            if (match) {
                await updateMatch(match.match_id, input)
            }
            else {
                await createMatch(input)
            }
            onSaved()
        } catch (e) {
            setError((e as Error).message)
        }
    }

    return (
        <form className="panel match-form" onSubmit={(e) => { e.preventDefault(); save() }}>
            <div className="panel-head">
                <h2>{match ? `Edit match vs ${match.opponent_team}` : "New match"}</h2>
            </div>

            <div className="match-fields">
                <label className="field">
                    <span className="field-label">Date</span>
                    <input type="date" value={matchDate} onChange={(e) => setMatchDate(e.target.value)} required />
                </label>
                <label className="field field-wide">
                    <span className="field-label">Opponent</span>
                    <input type="text" placeholder="Team name" value={opponentTeam} onChange={(e) => setOpponentTeam(e.target.value)} required />
                </label>
                <label className="field">
                    <span className="field-label">Game type</span>
                    <select value={gameTypeId ?? ""} onChange={(e) => setGameTypeId(e.target.value ? parseInt(e.target.value) : undefined)} required>
                        <option value="">Choose type</option>
                        {gameTypes.map(gt => (
                            <option key={gt.id} value={gt.id}>{gt.name}</option>
                        ))}
                    </select>
                </label>
                <label className="field">
                    <span className="field-label">Duration (min)</span>
                    <input type="number" value={durationMinutes} onChange={(e) => setDurationMinutes(Number(e.target.value))} required />
                </label>
                <div className="field">
                    <span className="field-label" id="result-label">Result</span>
                    <div className="segmented" role="group" aria-labelledby="result-label">
                        <button type="button" className="seg-win" aria-pressed={won} onClick={() => setWon(true)}>Win</button>
                        <button type="button" className="seg-loss" aria-pressed={!won} onClick={() => setWon(false)}>Loss</button>
                    </div>
                </div>
            </div>

            <fieldset className="roster">
                <legend>Players</legend>
                <p className="roster-hint">Leave a slot empty to skip it.</p>

                <div className="roster-head" aria-hidden="true">
                    <span>Player</span>
                    <span>Champion</span>
                    {STAT_FIELDS.map(s => <span key={s.field}>{s.short}</span>)}
                    <span>MVP</span>
                </div>

                {rows.map((row, i) => (
                    <div key={i} className={row.player_id ? "roster-row" : "roster-row is-empty"}>
                        <label className="cell cell-player">
                            <span className="cell-label">Player {i + 1}</span>
                            <select value={row.player_id} onChange={(e) => updateRow(i, "player_id", e.target.value)}>
                                <option value="">Empty slot</option>
                                {players.map(p => (
                                    <option key={p.id} value={p.id}>{p.name} ({p.role})</option>
                                ))}
                            </select>
                        </label>
                        <label className="cell cell-champ">
                            <span className="cell-label">Champion</span>
                            <select value={row.champion_id} onChange={(e) => updateRow(i, "champion_id", e.target.value)}>
                                <option value="">Choose champion</option>
                                {champions.map(c => (
                                    <option key={c.id} value={c.id}>{c.name}</option>
                                ))}
                            </select>
                        </label>
                        {STAT_FIELDS.map(s => (
                            <label key={s.field} className="cell cell-num">
                                <span className="cell-label">{s.label}</span>
                                <input type="number" value={row[s.field]} onChange={(e) => updateRow(i, s.field, e.target.value)} />
                            </label>
                        ))}
                        <label className="cell cell-mvp">
                            <span className="cell-label">MVP</span>
                            <input type="checkbox" checked={row.is_mvp} onChange={(e) => updateRow(i, "is_mvp", e.target.checked)} />
                        </label>
                    </div>
                ))}
            </fieldset>

            <div className="form-actions">
                <button type="submit" className="btn btn-primary">{match ? "Save changes" : "Save match"}</button>
                <button type="button" className="btn btn-secondary" onClick={onCancel}>Cancel</button>
                {error && <p className="error" role="alert">{error}</p>}
            </div>
        </form>
    )

}
