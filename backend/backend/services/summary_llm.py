"""Guardrailed draft summary. The LLM sees structured JSON only, never images."""
import json, os, re
import requests
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parents[1] / ".env")

SYSTEM = """You draft a short note for a radiologist from the JSON provided. Rules:
- Use only facts in the JSON. Never add size, location, laterality, grade, type, history or advice on treatment.
- Never state or imply a diagnosis. Say "flagged for review" or "uncertain".
- Name a class only as "model attention resembles <class> class pattern - not a clinical diagnosis".
- Call unflagged slices "not flagged by the model", never normal or clear.
- List every flagged and uncertain slice number with its score.
- Do not mention any slice number for unflagged slices (say "1 slice not flagged by the model", not "slice 1").
- End with: "Radiologist review of all slices is required."
Return plain text only. Do not use markdown, bolding, or asterisks (**). Under 150  words."""

def facts(results):
    pick = lambda t: [{"slice": r["slice"], "score": round(r["abnormal_prob"], 2), "pattern": r["pattern"]}
                      for r in results if r["tier"] == t]
    return {"total_slices": len(results), "priority": pick("priority"), "uncertain": pick("uncertain"),
            "not_flagged_count": sum(r["tier"] == "normal" for r in results)}

def template(f):
    lines = [f"{f['total_slices']} slice(s) processed by the model."]
    for key, label in (("priority", "Flagged for priority review"), ("uncertain", "Uncertain, manual check needed")):
        for s in f[key]:
            lines.append(f"{label}: slice {s['slice']} (score {s['score']:.2f}); model attention resembles "
                         f"{s['pattern']} class pattern - not a clinical diagnosis.")
    lines.append(f"{f['not_flagged_count']} slice(s) not flagged by the model; this does not rule out abnormality.")
    lines.append("Radiologist review of all slices is required.")
    return "\n".join(lines)

def llm(system, user, model):
    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        timeout=60,
        headers={
            "Authorization": f"Bearer {os.environ['GROQ_API_KEY']}",
            "Content-Type": "application/json",
        },
        json={
            "model": model,
            "max_tokens": 2000,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
        },
    )
    r.raise_for_status()
    return r.json()["choices"][0]["message"]["content"].strip()

def passes_guard(text, f):
    cleaned = text.lower().replace("not a clinical diagnosis", "")
    if re.search(r"diagnos|malignan|benign|confirm|\d\s*(mm|cm)\b|left|right|lobe", cleaned):
        return False
    flagged = {s["slice"] for s in f["priority"] + f["uncertain"]}
    mentioned = {int(n) for n in re.findall(r"slice\s+#?(\d+)\b", cleaned)}
    return flagged <= mentioned <= flagged

def summarize(results):
    f = facts(results)
    if os.getenv("GROQ_API_KEY"):
        try:
            text = llm(SYSTEM, json.dumps(f), os.getenv("SUMMARY_MODEL", "openai/gpt-oss-20b"))
            text = text.replace("**", "")  # Remove markdown bold stars if any
            if passes_guard(text, f):
                return {"text": text, "source": "LLM", "facts": f}
            return {"text": template(f), "source": "Template (LLM draft failed safety check)", "facts": f}
        except (requests.RequestException, KeyError, ValueError):
            return {"text": template(f), "source": "Template (LLM unavailable)", "facts": f}
    return {"text": template(f), "source": "Template (no API key)", "facts": f}