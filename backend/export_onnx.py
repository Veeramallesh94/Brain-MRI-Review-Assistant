import numpy as np
import torch
from pathlib import Path
from torchvision import models

CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]
WEIGHTS = Path("model/mri_model.pth")
OUT_ONNX = Path("model/mri_model.onnx")
OUT_FC = Path("model/fc_weights.npy")


class ResNetWithFeatures(torch.nn.Module):
    def __init__(self, base):
        super().__init__()
        self.base = base

    def forward(self, x):
        h = self.base.maxpool(self.base.relu(self.base.bn1(self.base.conv1(x))))
        feats = self.base.layer4(self.base.layer3(self.base.layer2(self.base.layer1(h))))
        logits = self.base.fc(torch.flatten(self.base.avgpool(feats), 1))
        return logits, feats


net = models.resnet18(weights=None)
net.fc = torch.nn.Linear(net.fc.in_features, len(CLASSES))
net.load_state_dict(torch.load(WEIGHTS, map_location="cpu", weights_only=True))
net.eval()

# Save fc weights for exact Grad-CAM calculation without PyTorch
np.save(OUT_FC, net.fc.weight.detach().numpy().astype(np.float32))

wrapped = ResNetWithFeatures(net).eval()
dummy = torch.randn(1, 3, 224, 224)
torch.onnx.export(
    wrapped, dummy, str(OUT_ONNX),
    input_names=["input"],
    output_names=["logits", "features"],
    opset_version=18,
    dynamo=False,
)
print("Saved ONNX:", OUT_ONNX, "->", round(OUT_ONNX.stat().st_size / (1024 * 1024), 2), "MB")
print("Saved FC weights:", OUT_FC)