"""Model loading, preprocessing, and triage using lightweight ONNX Runtime."""
from pathlib import Path
import numpy as np
import onnxruntime as ort
from PIL import Image

CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]
WEIGHTS = Path(__file__).with_name("mri_model.onnx")

MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


def load_model():
    if not WEIGHTS.exists():
        raise FileNotFoundError("backend/model/mri_model.onnx not found. Export it first.")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    opts.inter_op_num_threads = 1
    return ort.InferenceSession(str(WEIGHTS), sess_options=opts, providers=["CPUExecutionProvider"])


def triage(p):
    return "priority" if p >= 0.70 else "uncertain" if p >= 0.40 else "normal"


def _preprocess(img):
    arr = np.asarray(img.convert("RGB").resize((224, 224)), dtype=np.float32) / 255.0
    arr = (arr - MEAN) / STD
    return arr.transpose(2, 0, 1)[None, ...]


def _softmax(x):
    e = np.exp(x - np.max(x))
    return e / e.sum()


def predict(session, img, with_cam=True):
    x = _preprocess(img)
    input_name = session.get_inputs()[0].name
    logits = session.run(None, {input_name: x})[0][0]
    probs = _softmax(logits)

    abnormal = float(1.0 - probs[CLASSES.index("notumor")])
    pattern = max(
        (c for c in CLASSES if c != "notumor"),
        key=lambda c: float(probs[CLASSES.index(c)]),
    )
    tier = triage(abnormal)

    return {
        "abnormal_prob": round(abnormal, 4),
        "tier": tier,
        "pattern": pattern if tier != "normal" else None,
        "probs": {c: round(float(probs[i]), 4) for i, c in enumerate(CLASSES)},
        "heatmap": None,
    }