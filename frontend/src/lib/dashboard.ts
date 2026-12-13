import { API_URL } from "./api";

export type Level = "high" | "medium" | "low";

export interface Stats {
  days: number;
  total: number;
  levels: Record<Level, number>;
  by_day: ({ date: string } & Record<Level, number>)[];
  patterns: { id: string; name: string; count: number }[];
  flags: { id: string; title: string; count: number }[];
  companies: { name: string; count: number }[];
  channels: { name: string; count: number }[];
  sources: Record<string, number>;
  hindi: number;
  identifiers: { kind: "upi" | "phone" | "email" | "domain"; value: string; count: number; last_seen: string }[];
  demo: number;
}

export interface EvalResult {
  mode: "rules" | "ai";
  ran_at: string;
  cases: number;
  scams: number;
  genuine: number;
  ai_used: number;
  accuracy: number | null;
  precision: number | null;
  recall: number | null;
  f1: number;
  false_alarm_rate: number | null;
  warned_rate: number | null;
  genuine_told_to_verify: number;
  confusion: { scam_caught: number; scam_missed: number; genuine_passed: number; genuine_flagged: number };
  recall_by_kind: Record<string, { caught: number; of: number }>;
  seconds_median: number;
  seconds_max: number;
  mistakes: { id: string; label: string; kind: string; score: number; level: Level; top_flags: string[] }[];
}

async function get<T>(path: string): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_URL}${path}`, { cache: "no-store" });
  } catch {
    throw new Error("Can't reach the ScamShield server. Check that the API is running on port 8000.");
  }
  if (!res.ok) throw new Error(`The server answered with error ${res.status}.`);
  return res.json();
}

export const getStats = (days: number) => get<Stats>(`/api/stats?days=${days}`);
export const getEval = () => get<Partial<Record<"rules" | "ai", EvalResult>>>("/api/eval");
export const getAlert = (days: number, lang: "en" | "hi", checkUrl: string) =>
  get<{ text: string }>(`/api/stats/alert?days=${days}&lang=${lang}&check_url=${encodeURIComponent(checkUrl)}`);
