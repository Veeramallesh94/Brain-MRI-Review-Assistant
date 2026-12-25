"""Model loading, preprocessing, triage and Grad-CAM (shared by API and eval)."""
import base64, gc, io
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from torchvision import models, transforms

# Limit CPU threads to reduce RAM overhead on Render free tier (512 MB)
torch.set_num_threads(1)

CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]
WEIGHTS = Path(__file__).with_name("mri_model.pth")
PREP = transforms.Compose([
    transforms.Resize((224, 224)),
    transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225]),
])


def load_model():
    if not WEIGHTS.exists():
        raise FileNotFoundError("backend/model/mri_model.pth not found. Train it first (see README).")
    net = models.resnet18(weights=None)
    net.fc = torch.nn.Linear(net.fc.in_features, len(CLASSES))
    state = torch.load(WEIGHTS, map_location="cpu", weights_only=True)
    net.load_state_dict(state)
    del state
    gc.collect()
    return net.eval()


def triage(p):
    return "priority" if p >= 0.70 else "uncertain" if p >= 0.40 else "normal"


def _overlay(img, cam):
    base = np.asarray(img.resize((224, 224)), dtype=np.float32)
    heat = np.stack([np.ones_like(cam), 1 - cam, np.zeros_like(cam)], -1) * 255  # yellow to red
    a = (cam * 0.6)[..., None]
    out = io.BytesIO()
    Image.fromarray((base * (1 - a) + heat * a).astype(np.uint8)).save(out, "PNG")
    result = "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()
    del base, heat, a, out
    return result


def predict(net, img, with_cam=True):
    img = img.convert("RGB")
    x = PREP(img)[None]

    # Step 1: Run classification WITHOUT grad to save RAM
    with torch.no_grad():
        logits = net(x)
        probs = logits.softmax(1)[0]
        probs_dict = {c: round(probs[i].item(), 4) for i, c in enumerate(CLASSES)}
        abnormal = 1.0 - probs[CLASSES.index("notumor")].item()
        pattern = max((c for c in CLASSES if c != "notumor"), key=lambda c: probs[CLASSES.index(c)].item())
        del logits, probs

    tier = triage(abnormal)
    heatmap = None

    # Step 2: Compute Grad-CAM ONLY for abnormal/uncertain slices
    if with_cam and tier != "normal":
        target_idx = CLASSES.index(pattern)
        feats_holder = {}

        def _hook(_module, _inp, out):
            feats_holder["val"] = out
            out.retain_grad()

        handle = net.layer4.register_forward_hook(_hook)
        try:
            with torch.enable_grad():
                logits = net(x)
                score = logits[0, target_idx]
                net.zero_grad(set_to_none=True)
                score.backward()
                feats = feats_holder["val"].detach()
                grad = feats_holder["val"].grad.detach()
                cam = torch.relu((grad.mean((2, 3), keepdim=True) * feats).sum(1, keepdim=True))
                cam = torch.nn.functional.interpolate(
                    cam, (224, 224), mode="bilinear", align_corners=False
                )[0, 0]
                cam_np = (cam / (cam.max() + 1e-8)).cpu().numpy()
                heatmap = _overlay(img, cam_np)
                del logits, score, feats, grad, cam, cam_np
        finally:
            handle.remove()
            net.zero_grad(set_to_none=True)
            feats_holder.clear()

    del x
    gc.collect()

    return {
        "abnormal_prob": round(abnormal, 4),
        "tier": tier,
        "pattern": pattern if tier != "normal" else None,
        "probs": probs_dict,
        "heatmap": heatmap,
    }