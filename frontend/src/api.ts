export const API_BASE = import.meta.env.VITE_API_BASE ?? "http://127.0.0.1:5050/api";


export interface Option {
  id: number;
  name: string;
}

export interface PlayerOption extends Option {
  role: string;
}

export interface Participant {
  player_id: number;
  player: string;
  champion_id: number;
  champion: string;
  kills: number;
  deaths: number;
  assists: number;
  cs: number;
  is_mvp: boolean;
}

export interface Match {
  match_id: number;
  match_date: string; 
  opponent_team: string;
  won: boolean;
  duration_minutes: number;
  game_type_id: number;
  game_type: string;
  participants: Participant[];
}

export interface ReportMatch {
  match_id: number;
  match_date: string;
  opponent_team: string;
  game_type: string;
  won: boolean;
  duration_minutes: number;
}

export interface ReportStats {
  matches: number;
  win_rate_pct: number | null;
  avg_duration_min: number | null;
  kda: number | null;
  avg_cs: number | null;
}

export interface Report {
  matches: ReportMatch[];
  stats: ReportStats;
}

export interface ParticipantInput {
  player_id: number;
  champion_id: number;
  kills: number;
  deaths: number;
  assists: number;
  cs: number;
  is_mvp: boolean;
}

export interface MatchInput {
  match_date: string; 
  opponent_team: string;
  won: boolean;
  duration_minutes: number;
  game_type_id: number;
  participants: ParticipantInput[];
}

export interface ReportFilters {
  start: string; 
  end: string;
  player_id: string; 
  champion_id: string;
}
export class ApiError extends Error {
  status: number;

  constructor(message: string, status: number) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const res = await fetch(API_BASE + path, {
    ...init,
    headers: init.body ? { "Content-Type": "application/json" } : undefined,
  });

  if (res.status === 204) return undefined as T; 

  const body: unknown = await res.json().catch(() => null);
  if (!res.ok) {
    const message =
      typeof body === "object" && body !== null && "error" in body && typeof body.error === "string"
        ? body.error
        : `Request failed (${res.status})`;
    throw new ApiError(message, res.status);
  }
  return body as T;
}

export const getPlayers = () => request<PlayerOption[]>("/players");
export const getChampions = () => request<Option[]>("/champions");
export const getGameTypes = () => request<Option[]>("/game-types");

export const getMatches = () => request<Match[]>("/matches");

export const createMatch = (input: MatchInput) =>
  request<Match>("/matches", { method: "POST", body: JSON.stringify(input) });

export const updateMatch = (matchId: number, input: MatchInput) =>
  request<Match>(`/matches/${matchId}`, { method: "PUT", body: JSON.stringify(input) });

export const deleteMatch = (matchId: number) =>
  request<void>(`/matches/${matchId}`, { method: "DELETE" });

export function getReport(filters: ReportFilters) {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value !== "") params.set(key, value);
  }
  const query = params.toString();
  return request<Report>("/report" + (query ? `?${query}` : ""));
}
