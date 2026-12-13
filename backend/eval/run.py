"""Accuracy check: run every labelled offer in eval/cases.jsonl through ScamShield and score the results.

    python -m eval.run          # rules only: about a second, run it after every change
    python -m eval.run --ai     # full pipeline with the local AI model (llama-server must be running)

A "scam" verdict means level high (score 60+). "Warned" means medium or high (score 30+), i.e. the student
was at least told to verify. Results go to eval/results/latest-<mode>.json, which the dashboard shows.
Add cases by appending lines to cases.jsonl (anonymise real offers first: change names and numbers).
"""
import json
import sys
import tempfile
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from app import stats
from app.extract import from_text
from app.pipeline import analyze_extracted

HERE = Path(__file__).resolve().parent
CASES = HERE / "cases.jsonl"
RESULTS = HERE / "results"


def load_cases() -> list[dict]:
    return [json.loads(line) for line in CASES.read_text(encoding="utf-8").splitlines() if line.strip()]


def _ratio(a: int, b: int) -> float | None:
    return round(a / b, 3) if b else None


def evaluate(use_ai: bool = False, cases: list[dict] | None = None) -> dict:
    cases = cases or load_cases()
    # Isolated, empty statistics database: earlier checks on this laptop must not change eval results.
    stats.DB_PATH = Path(tempfile.mkdtemp()) / "eval.db"
    rows = []
    for c in cases:
        t0 = time.perf_counter()
        r = analyze_extracted(from_text(c["text"]), use_ai=use_ai)
        rows.append({"id": c["id"], "label": c["label"], "kind": c["kind"], "lang": c["lang"], "score": r.score,
                     "level": r.level, "pattern": (r.scam_type or {}).get("id"), "ai_used": r.ai_used,
                     "seconds": round(time.perf_counter() - t0, 2),
                     "top_flags": [i.title for i in r.indicators[:3]]})

    scams = [x for x in rows if x["label"] == "scam"]
    genuine = [x for x in rows if x["label"] == "genuine"]
    tp = sum(x["level"] == "high" for x in scams)
    fp = sum(x["level"] == "high" for x in genuine)
    fn, tn = len(scams) - tp, len(genuine) - fp
    precision, recall = _ratio(tp, tp + fp), _ratio(tp, tp + fn)
    f1 = round(2 * precision * recall / (precision + recall), 3) if precision and recall else 0.0

    by = defaultdict(list)
    for x in scams:
        by[x["kind"]].append(x["level"] == "high")
    secs = sorted(x["seconds"] for x in rows)
    return {
        "mode": "ai" if use_ai else "rules",
        "ran_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "cases": len(rows), "scams": len(scams), "genuine": len(genuine),
        "ai_used": sum(x["ai_used"] for x in rows),
        "accuracy": _ratio(tp + tn, len(rows)),
        "precision": precision, "recall": recall, "f1": f1,
        "false_alarm_rate": _ratio(fp, len(genuine)),
        "warned_rate": _ratio(sum(x["level"] != "low" for x in scams), len(scams)),
        "genuine_told_to_verify": sum(x["level"] == "medium" for x in genuine),
        "confusion": {"scam_caught": tp, "scam_missed": fn, "genuine_passed": tn, "genuine_flagged": fp},
        "recall_by_kind": {k: {"caught": sum(v), "of": len(v)} for k, v in sorted(by.items())},
        "seconds_median": secs[len(secs) // 2], "seconds_max": secs[-1],
        "mistakes": [x for x in rows if (x["label"] == "scam") != (x["level"] == "high")],
        "rows": rows,
    }


def _pct(v):
    return "–" if v is None else f"{v * 100:.0f}%"


def main() -> None:
    use_ai = "--ai" in sys.argv
    res = evaluate(use_ai)
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / f"latest-{res['mode']}.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    c = res["confusion"]
    print(f"ScamShield accuracy check ({res['mode']}, {res['cases']} offers: {res['scams']} scams, {res['genuine']} genuine)")
    if use_ai and res["ai_used"] < res["cases"]:
        print(f"  ! the AI answered only {res['ai_used']} of {res['cases']} checks; is llama-server running?")
    print(f"  accuracy {_pct(res['accuracy'])}   precision {_pct(res['precision'])}   recall {_pct(res['recall'])}   F1 {res['f1']}")
    print(f"  scams caught {c['scam_caught']}/{res['scams']}, at least warned {_pct(res['warned_rate'])}")
    print(f"  genuine wrongly flagged as scam {c['genuine_flagged']}/{res['genuine']}, told to verify {res['genuine_told_to_verify']}")
    print(f"  time per offer: median {res['seconds_median']}s, max {res['seconds_max']}s")
    for m in res["mistakes"]:
        print(f"  MISS {m['id']:>4} {m['label']:<8} {m['kind']:<20} score {m['score']:>3} ({m['level']})")


if __name__ == "__main__":
    main()
