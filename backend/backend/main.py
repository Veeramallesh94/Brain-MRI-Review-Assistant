import base64, io, json, time
from pathlib import Path
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
from pydantic import BaseModel
from model.gradcam import load_model, predict
from services.summary_llm import summarize

ROOT = Path(__file__).resolve().parent.parent
app = FastAPI(title="Brain MRI Review Assistant")
app.add_middleware(CORSMiddleware, allow_origins=["http://localhost:5173"], allow_methods=["*"], allow_headers=["*"])
_net = None

@app.post("/analyze")
def analyze(files: list[UploadFile] = File(...)):
    global _net
    if len(files) > 60:
        raise HTTPException(400, "Upload at most 60 slices at a time.")
    try:
        _net = _net or load_model()
    except FileNotFoundError as e:
        raise HTTPException(503, str(e))
    slices = []
    for i, f in enumerate(sorted(files, key=lambda f: f.filename or ""), 1):
        data = f.file.read(10_000_001)
        if len(data) > 10_000_000:
            raise HTTPException(400, f"{f.filename} is larger than 10 MB.")
        try:
            img = Image.open(io.BytesIO(data)).convert("RGB")
        except (OSError, Image.DecompressionBombError):
            raise HTTPException(400, f"{f.filename} is not a readable image.")
        px = img.resize((64, 64)).getdata()
        if sum(max(p) - min(p) for p in px) / len(px) > 25:
            raise HTTPException(400, f"{f.filename} is a colour image, not a greyscale MRI slice.")
        buf = io.BytesIO()
        img.save(buf, "PNG")
        slices.append({"slice": i, "name": f.filename, **predict(_net, img),
                       "image": "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()})
    return {"slices": slices, "summary": summarize(slices)}

class Review(BaseModel):
    action: str
    summary: str
    slices: list[str]

@app.post("/review")
def review(r: Review):
    with open(ROOT / "backend" / "reviews.jsonl", "a", encoding="utf-8") as fh:
        fh.write(json.dumps({"time": time.strftime("%Y-%m-%d %H:%M:%S"), **r.model_dump()}) + "\n")
    return {"saved": True}

@app.get("/metrics")
def metrics():
    p = ROOT / "eval" / "metrics.json"
    return json.loads(p.read_text()) if p.exists() else None
