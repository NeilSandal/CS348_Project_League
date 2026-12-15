import { useState } from "react";
import { getReport, type PlayerOption, type Report, type ReportFilters, type Option} from "../api";
import ResultMark from "./ResultMark";


export default function ReportPage({players, champions,}: {players: PlayerOption[]; champions: Option[];}) {
    const [filters, setFilters] = useState<ReportFilters>({
        start: '',
        end: '',
        player_id: '',
        champion_id: '',
    });

    const [report, setReport] = useState<Report | null>(null);
    const [error, setError] = useState<string | null>(null);

    async function run() {
        setError("")
        try {
            setReport(await getReport(filters))

        } catch (e) {
            setError((e as Error).message)
        }
    }

    return (
        <section>
            <div className="page-head">
                <div>
                    <h1>Report</h1>
                    <p className="page-sub">Pick a date range, player or champion, then run the report.</p>
                </div>
            </div>

            <form className="panel filters" onSubmit={(e) => { e.preventDefault(); run() }}>
                <label className="field">
                    <span className="field-label">From</span>
                    <input type="date" value={filters.start} onChange={(e) => setFilters({...filters, start: e.target.value})} />
                </label>
                <label className="field">
                    <span className="field-label">To</span>
                    <input type="date" value={filters.end} onChange={(e) => setFilters({...filters, end: e.target.value})} />
                </label>
                <label className="field">
                    <span className="field-label">Player</span>
                    <select value={filters.player_id ?? ""} onChange={(e) => setFilters({...filters, player_id: e.target.value})}>
                        <option value="">All players</option>
                        {players.map(player => (
                            <option key={player.id} value={player.id}>{player.name} ({player.role})</option>
                        ))}
                    </select>
                </label>
                <label className="field">
                    <span className="field-label">Champion</span>
                    <select value={filters.champion_id ?? ""} onChange={(e) => setFilters({...filters, champion_id: e.target.value})}>
                        <option value="">All champions</option>
                        {champions.map(champion => (
                            <option key={champion.id} value={champion.id}>{champion.name}</option>
                        ))}
                    </select>
                </label>
                <button type="submit" className="btn btn-primary">Run report</button>
            </form>

            {error && <p className="error report-error" role="alert">{error}</p>}

            {report && (
                <>
                    <dl className="stats">
                        <Stat label="Matches" value={String(report.stats.matches)} />
                        <Stat label="Win rate" value={show(report.stats.win_rate_pct, 1)} unit="%" />
                        <Stat label="Avg duration" value={show(report.stats.avg_duration_min, 1)} unit="min" />
                        <Stat label="KDA" value={show(report.stats.kda, 2)} />
                        <Stat label="Avg CS" value={show(report.stats.avg_cs, 1)} />
                    </dl>

                    <div className="table-wrap">
                        {report.matches.length === 0 ? (
                            <p className="empty">No matches fit these filters. Widen the dates or choose All.</p>
                        ) : (
                            <table className="data">
                                <thead>
                                    <tr>
                                        <th className="col-result"><span className="sr-only">Result</span></th>
                                        <th>Date</th>
                                        <th>Opponent</th>
                                        <th>Game type</th>
                                        <th className="num">Duration</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {report.matches.map(match => (
                                        <tr key={match.match_id}>
                                            <td className="col-result"><ResultMark won={match.won} /></td>
                                            <td className="nowrap">{match.match_date}</td>
                                            <td className="opponent">{match.opponent_team}</td>
                                            <td className="muted">{match.game_type}</td>
                                            <td className="num">{match.duration_minutes} min</td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        )}
                    </div>
                </>
            )}
        </section>
    )
}

function Stat({ label, value, unit }: { label: string; value: string; unit?: string }) {
    return (
        <div className="stat">
            <dt>{label}</dt>
            <dd>
                {value}
                {unit && value !== NONE && <span className="stat-unit">{unit}</span>}
            </dd>
        </div>
    )
}

const NONE = '—';

function show(value: number | null, digits: number) {
    if (value === null) {
        return NONE;
    }
    return value.toFixed(digits);
}
