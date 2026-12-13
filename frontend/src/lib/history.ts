import type { Report } from "./types";

/** Recent checks, kept only in this browser (localStorage). Nothing is sent anywhere. */
export interface RecentCheck {
  id: string;
  at: number;
  report: Report;
}

const KEY = "scamshield.recent";
const MAX = 6;

export function loadRecent(): RecentCheck[] {
  try {
    const raw = localStorage.getItem(KEY);
    return raw ? (JSON.parse(raw) as RecentCheck[]) : [];
  } catch {
    return [];
  }
}

export function saveRecent(report: Report): RecentCheck[] {
  const entry: RecentCheck = { id: `${Date.now()}`, at: Date.now(), report };
  const list = [entry, ...loadRecent().filter((c) => c.report.text !== report.text)].slice(0, MAX);
  try {
    localStorage.setItem(KEY, JSON.stringify(list));
  } catch {
    /* storage full or disabled: history is a nice-to-have */
  }
  return list;
}

export function clearRecent(): void {
  try {
    localStorage.removeItem(KEY);
  } catch {
    /* ignore */
  }
}
