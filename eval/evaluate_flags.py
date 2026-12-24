"""Score flags on the unseen test split. Run from project root: python eval/evaluate_flags.py"""
import base64, csv, io, json, sys
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))
from model.gradcam import CLASSES, load_model, predict

def div(a, b): return round(a / b, 4) if b else 0.0

def binary(rows, thr):
    c = {"tp": 0, "fp": 0, "fn": 0, "tn": 0}
    for r in rows:
        t, f = r["label"] != "notumor", r["abnormal_prob"] >= thr
        c["tp" if t and f else "fp" if f else "fn" if t else "tn"] += 1
    return {**c, "threshold": thr, "precision": div(c["tp"], c["tp"] + c["fp"]),
            "recall": div(c["tp"], c["tp"] + c["fn"]), "specificity": div(c["tn"], c["tn"] + c["fp"])}

def thumb(path):
    b = io.BytesIO(); Image.open(path).convert("RGB").resize((224, 224)).save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()

split = json.loads((ROOT / "eval" / "split.json").read_text())
net, rows = load_model(), []
for i, rel in enumerate(split["test"], 1):
    p = ROOT / "data" / rel
    r = predict(net, Image.open(p), with_cam=False)
    best = max(r["probs"], key=r["probs"].get)
    rows.append({"file": rel, "label": p.parent.name, "predicted": best,
                 "abnormal_prob": r["abnormal_prob"], "tier": r["tier"], "pattern": r["pattern"] or ""})
    if i % 100 == 0: print(f"{i}/{len(split['test'])}")

matrix = [[sum(r["label"] == a and r["predicted"] == b for r in rows) for b in CLASSES] for a in CLASSES]
per_class = {}
for i, c in enumerate(CLASSES):
    tp, col, row = matrix[i][i], sum(m[i] for m in matrix), sum(matrix[i])
    pr, rc = div(tp, col), div(tp, row)
    per_class[c] = {"tp": tp, "fp": col - tp, "fn": row - tp, "precision": pr, "recall": rc, "f1": div(2 * pr * rc, pr + rc)}

# Worst miss and worst false alarm at the review threshold (0.40)
failures = []
misses = [r for r in rows if r["label"] != "notumor" and r["abnormal_prob"] < .4]
alarms = [r for r in rows if r["label"] == "notumor" and r["abnormal_prob"] >= .4]
for kind, pool, pick in (("Missed case", misses, min), ("False positive", alarms, max)):
    if pool:
        r = pick(pool, key=lambda r: r["abnormal_prob"])
        failures.append({"kind": kind, **r, "image": thumb(ROOT / "data" / r["file"])})

out = {"test_slices": len(rows), "binary": binary(rows, .4), "binary_priority": binary(rows, .7),
       "classes": CLASSES, "confusion_matrix": matrix, "per_class": per_class, "failures": failures}
(ROOT / "eval" / "metrics.json").write_text(json.dumps(out, indent=1))
with open(ROOT / "eval" / "predictions.csv", "w", newline="") as fh:
    w = csv.DictWriter(fh, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
print(json.dumps({k: out[k] for k in ("test_slices", "binary", "binary_priority", "per_class", "confusion_matrix")}, indent=1))
