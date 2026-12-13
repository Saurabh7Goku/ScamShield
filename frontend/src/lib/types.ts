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

export interface ScoreBreakdown {
  rule_points: { id: string; title: string; points: number }[];
  rule_score: number;
  ai_risk: number | null;
  rule_weight: number;
  ai_weight: number;
  blended: number;
  critical_floor: number | null;
  final: number;
}

export interface ScamType {
  id: string;
  name: string;
  stages: string[];
  current_stage: number;
  next_move: string;
  matched_signals: string[];
  source: "rules" | "ai" | "rules+ai";
}

export interface Report {
  breakdown: ScoreBreakdown | null;
  scam_type: ScamType | null;
  ai_reasoning: string[];
  legit_signals: string[];
  evidence: Evidence;
  claimed_company: string | null;
  complaint: string;
  safe_reply: string;
  complaint_hi: string;
  safe_reply_hi: string;
  warning_hi: string;
  lang: "en" | "hi";
  seen_before: { kind: "upi" | "phone" | "email"; value: string; count: number; first_seen: string; last_seen: string }[];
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
