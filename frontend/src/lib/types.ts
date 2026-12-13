// Mirrors backend/app/models.py — the API contract.
export type Severity = "critical" | "high" | "medium" | "low";

export interface Indicator {
  id: string;
  title: string;
  severity: Severity;
  explanation: string;
  evidence: string;
  start: number | null;
  end: number | null;
  source: "rule" | "ai";
}

export interface Evidence {
  upi_ids: string[];
  phones: string[];
  emails: string[];
  links: string[];
  domains: string[];
  amounts: string[];
}

export interface Report {
  evidence: Evidence;
  claimed_company: string | null;
  complaint: string;
  safe_reply: string;
  score: number;
  level: "low" | "medium" | "high";
  label: string;
  summary: string;
  text: string;
  truncated: boolean;
  indicators: Indicator[];
  recommendations: string[];
  ai_used: boolean;
  ai_provider: string | null;
  input_type: "text" | "pdf" | "image" | "url";
}

export interface Sample {
  id: string;
  title: string;
  text: string;
}
