import type { Report } from "./types";

/** A short warning a student can forward to their class or hostel WhatsApp group. */
export function warningText(r: Report): string {
  const lines = [
    `⚠️ Scam alert: I checked a job/internship offer with ScamShield. Risk ${r.score}/100 (${r.label}).`,
  ];
  if (r.scam_type) lines.push(`Pattern: ${r.scam_type.name}.`);
  if (r.claimed_company) lines.push(`It uses ${r.claimed_company}'s name.`);
  const flags = r.indicators.slice(0, 4).map((i) => `• ${i.title}`);
  if (flags.length) lines.push("", "Red flags:", ...flags);
  const ev = r.evidence;
  const ids = [...ev.upi_ids, ...ev.phones, ...ev.emails, ...ev.links].slice(0, 5);
  if (ids.length) lines.push("", "If you get a message from any of these, don't reply:", ...ids.map((x) => `• ${x}`));
  lines.push("", "Never pay a fee or share bank details/Aadhaar for a job. Report fraud: call 1930 or cybercrime.gov.in");
  return lines.join("\n");
}

export const whatsappLink = (r: Report) => `https://wa.me/?text=${encodeURIComponent(warningText(r))}`;
