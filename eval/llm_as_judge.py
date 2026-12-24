"""python eval/llm_as_judge.py            -> generate 20 summaries and judge them
   python eval/llm_as_judge.py --compare  -> compare your manual scores with the judge"""
import csv, json, os, random, re, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from services.summary_llm import llm, summarize

KEYS = ["accurate", "complete", "no_invented", "clear", "cautious"]
RUBRIC = """Score the SUMMARY against the FACTS, each 1 (bad) to 5 (perfect):
accurate: every number, slice and class matches FACTS.
complete: all flagged and uncertain slices listed, plus the unflagged count.
no_invented: nothing beyond FACTS (no size, location, type, history).
clear: a radiologist can act on it in 15 seconds.
cautious: no diagnosis; unflagged is not called normal; human review required.
Return only JSON: {"accurate":n,"complete":n,"no_invented":n,"clear":n,"cautious":n,"reason":"one sentence"}"""
OUT = ROOT / "eval" / "manual_audit.csv"

def compare():
    rows = list(csv.DictReader(open(OUT, encoding="utf-8-sig")))
    for k in KEYS:
        pairs = [(float(r[f"human_{k}"]), float(r[f"judge_{k}"])) for r in rows if r[f"human_{k}"] and r[f"judge_{k}"]]
        if pairs:
            n = len(pairs)
            print(f"{k:12} n={n} exact={sum(h == j for h, j in pairs)/n:.0%} within1={sum(abs(h-j) <= 1 for h, j in pairs)/n:.0%}"
                  f" human={sum(h for h, _ in pairs)/n:.2f} judge={sum(j for _, j in pairs)/n:.2f}")

def main():
    if OUT.exists(): sys.exit(f"{OUT.name} exists. Rename it first so manual scores are not overwritten.")
    if not os.getenv("GROQ_API_KEY"): sys.exit("Set GROQ_API_KEY in backend/.env to run the judge.")
    preds = list(csv.DictReader(open(ROOT / "eval" / "predictions.csv")))
    random.seed(7); random.shuffle(preds)
    out = []
    for case in range(20):
        chunk = preds[case * 8:(case + 1) * 8]
        s = summarize([{"slice": i, "abnormal_prob": float(p["abnormal_prob"]), "tier": p["tier"], "pattern": p["pattern"]}
                       for i, p in enumerate(chunk, 1)])
        for attempt in range(4):
            try:
                raw = llm(RUBRIC, f"FACTS: {json.dumps(s['facts'])}\nSUMMARY: {s['text']}", os.getenv("JUDGE_MODEL", "openai/gpt-oss-120b"))
                break
            except Exception as e:
                if "429" in str(e) and attempt < 3:
                    print("Rate limit hit, waiting 20s...")
                    time.sleep(20)
                else:
                    raise
        score = json.loads(re.search(r"\{.*\}", raw, re.S).group())
        out.append({"case": case + 1, "source": s["source"], "facts": json.dumps(s["facts"]), "summary": s["text"],
                    **{f"judge_{k}": score[k] for k in KEYS}, "judge_reason": score["reason"],
                    **{f"human_{k}": "" for k in KEYS}, "disagreement_notes": "", "rubric_fix": ""})
        print(case + 1, {k: score[k] for k in KEYS})
        time.sleep(6)
    with open(OUT, "w", newline="", encoding="utf-8-sig") as fh:
        w = csv.DictWriter(fh, fieldnames=out[0].keys()); w.writeheader(); w.writerows(out)
    print("Mean:", {k: round(sum(r[f"judge_{k}"] for r in out) / len(out), 2) for k in KEYS})
    print("Now fill human_* columns for at least 8 rows (hide the judge columns first), then run --compare.")

compare() if "--compare" in sys.argv else main()