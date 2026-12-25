import torch
from pathlib import Path
from torchvision import models

CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]
WEIGHTS = Path("model/mri_model.pth")
OUT = Path("model/mri_model.onnx")

net = models.resnet18(weights=None)
net.fc = torch.nn.Linear(net.fc.in_features, len(CLASSES))
net.load_state_dict(torch.load(WEIGHTS, map_location="cpu", weights_only=True))
net.eval()

dummy = torch.randn(1, 3, 224, 224)
torch.onnx.export(
    net, dummy, str(OUT),
    input_names=["input"],
    output_names=["logits"],
    opset_version=18,
    dynamo=False,
)
print("Saved:", OUT, "->", round(OUT.stat().st_size / (1024 * 1024), 2), "MB")