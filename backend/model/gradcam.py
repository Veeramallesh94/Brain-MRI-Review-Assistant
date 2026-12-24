"""Model loading, preprocessing, triage and Grad-CAM (shared by API and eval)."""
import base64, io
from pathlib import Path
import numpy as np
import torch
from PIL import Image
from torchvision import models, transforms

CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]
WEIGHTS = Path(__file__).with_name("mri_model.pth")
PREP = transforms.Compose([
    transforms.Resize((224, 224)), transforms.ToTensor(),
    transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])])

def load_model():
    if not WEIGHTS.exists():
        raise FileNotFoundError("backend/model/mri_model.pth not found. Train it first (see README).")
    net = models.resnet18(weights=None)
    net.fc = torch.nn.Linear(net.fc.in_features, len(CLASSES))
    net.load_state_dict(torch.load(WEIGHTS, map_location="cpu", weights_only=True))
    return net.eval()

def triage(p):
    return "priority" if p >= 0.70 else "uncertain" if p >= 0.40 else "normal"

def _overlay(img, cam):
    base = np.asarray(img.resize((224, 224)), dtype=np.float32)
    heat = np.stack([np.ones_like(cam), 1 - cam, np.zeros_like(cam)], -1) * 255  # yellow to red
    a = (cam * 0.6)[..., None]
    out = io.BytesIO()
    Image.fromarray((base * (1 - a) + heat * a).astype(np.uint8)).save(out, "PNG")
    return "data:image/png;base64," + base64.b64encode(out.getvalue()).decode()

def predict(net, img, with_cam=True):
    img = img.convert("RGB")
    x = PREP(img)[None]
    with torch.enable_grad():
        h = net.maxpool(net.relu(net.bn1(net.conv1(x))))
        feats = net.layer4(net.layer3(net.layer2(net.layer1(h))))
        logits = net.fc(torch.flatten(net.avgpool(feats), 1))
        probs = logits.softmax(1)[0]
        abnormal = 1.0 - probs[CLASSES.index("notumor")].item()
        pattern = max((c for c in CLASSES if c != "notumor"), key=lambda c: probs[CLASSES.index(c)].item())
        heatmap = None
        if with_cam and triage(abnormal) != "normal":
            grad = torch.autograd.grad(logits[0, CLASSES.index(pattern)], feats)[0]
            cam = torch.relu((grad.mean((2, 3), keepdim=True) * feats).sum(1, keepdim=True))
            cam = torch.nn.functional.interpolate(cam, (224, 224), mode="bilinear", align_corners=False)[0, 0]
            heatmap = _overlay(img, (cam / (cam.max() + 1e-8)).detach().numpy())
    tier = triage(abnormal)
    return {"abnormal_prob": round(abnormal, 4), "tier": tier,
            "pattern": pattern if tier != "normal" else None,
            "probs": {c: round(probs[i].item(), 4) for i, c in enumerate(CLASSES)},
            "heatmap": heatmap}
