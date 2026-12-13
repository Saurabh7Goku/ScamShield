import type { Report, Sample } from "./types";

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://127.0.0.1:8000";

export type AnalyzeInput = { text: string } | { url: string } | { file: File };

/** ai=false returns an instant rules-only preview; the full check adds the AI model's reading. */
export async function analyze(input: AnalyzeInput, ai = true): Promise<Report> {
  const body = new FormData();
  body.set("ai", String(ai));
  if ("text" in input) body.set("text", input.text);
  if ("url" in input) body.set("url", input.url);
  if ("file" in input) body.set("file", input.file);

  let res: Response;
  try {
    res = await fetch(`${API_URL}/api/analyze`, { method: "POST", body });
  } catch {
    throw new Error("Can't reach the ScamShield server. Check that the API is running on port 8000.");
  }
  if (!res.ok) {
    const detail = await res.json().then((j) => j.detail).catch(() => null);
    throw new Error(typeof detail === "string" ? detail : `The check failed (error ${res.status}). Try again.`);
  }
  return res.json();
}

export async function getSamples(): Promise<Sample[]> {
  const res = await fetch(`${API_URL}/api/samples`);
  if (!res.ok) return [];
  return res.json();
}

export async function getHealth(): Promise<{ local_llm: boolean } | null> {
  try {
    const res = await fetch(`${API_URL}/api/health`);
    return res.ok ? res.json() : null;
  } catch {
    return null;
  }
}
