"""Model loading, preprocessing, triage, and Grad-CAM using ONNX Runtime."""
import base64, io
from pathlib import Path
import numpy as np
import onnxruntime as ort
from PIL import Image

CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]
WEIGHTS = Path(__file__).with_name("mri_model.onnx")
FC_WEIGHTS_PATH = Path(__file__).with_name("fc_weights.npy")

MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)
_fc_weights = None


def load_model():
    global _fc_weights
    if not WEIGHTS.exists():
        raise FileNotFoundError("backend/model/mri_model.onnx not found. Export it first.")
    if not FC_WEIGHTS_PATH.exists():
        raise FileNotFoundError("backend/model/fc_weights.npy not found. Re-run export_onnx.py.")
    _fc_weights = np.load(FC_WEIGHTS_PATH)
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


def _overlay(img, cam):
    base = np.asarray(img.convert("RGB").resize((224, 224)), dtype=np.float32)
    heat = np.stack([np.ones_like(cam), 1 - cam, np.zeros_like(cam)], -1) * 255  # yellow to red
    a = (cam * 0.6)[..., None]
    out = io.BytesIO()
    Image.fromarray((base * (1 - a) + heat * a).astype(np.uint8)).save(out, "PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()


def _make_heatmap(img, feats, class_idx):
    # For ResNet18 (global avg pool + linear fc), weighted sum matches Grad-CAM exactly
    w = _fc_weights[class_idx]
    cam = np.tensordot(w, feats[0], axes=(0, 0))
    cam = np.maximum(cam, 0.0).astype(np.float32)
    cam = cam / (cam.max() + 1e-8)
    cam_resized = np.asarray(Image.fromarray(cam).resize((224, 224), Image.BILINEAR), dtype=np.float32)
    cam_resized = np.clip(cam_resized, 0.0, 1.0)
    return _overlay(img, cam_resized)


def predict(session, img, with_cam=True):
    x = _preprocess(img)
    input_name = session.get_inputs()[0].name
    logits_out, feats_out = session.run(None, {input_name: x})
    probs = _softmax(logits_out[0])

    abnormal = float(1.0 - probs[CLASSES.index("notumor")])
    pattern = max(
        (c for c in CLASSES if c != "notumor"),
        key=lambda c: float(probs[CLASSES.index(c)]),
    )
    tier = triage(abnormal)

    heatmap = None
    if with_cam and tier != "normal" and _fc_weights is not None:
        heatmap = _make_heatmap(img, feats_out, CLASSES.index(pattern))

    return {
        "abnormal_prob": round(abnormal, 4),
        "tier": tier,
        "pattern": pattern if tier != "normal" else None,
        "probs": {c: round(float(probs[i]), 4) for i, c in enumerate(CLASSES)},
        "heatmap": heatmap,
    }