# Google Colab (Runtime > Change runtime type > T4 GPU). Upload this file, then run:  !python train_mri_model.py
import json, os, random, subprocess
from collections import defaultdict
from pathlib import Path
import numpy as np, torch
from PIL import Image
from torch.utils.data import DataLoader, Dataset
from torchvision import models, transforms as T

CLASSES = ["glioma", "meningioma", "notumor", "pituitary"]
random.seed(42); torch.manual_seed(42)
if not os.path.exists("data"):
    subprocess.run(["git", "clone", "https://github.com/Sanvitha174/Mars-Shot-X-Dataset-.git", "data"], check=True)
root = Path("data")

def dhash(p):
    a = np.asarray(Image.open(p).convert("L").resize((17, 16)), dtype=np.int16)
    return (a[:, 1:] > a[:, :-1]).tobytes()

# Group identical-looking images (across any Training/Testing folders) so copies never cross splits.
groups = defaultdict(list)
for p in sorted(root.rglob("*.jpg")):
    if p.parent.name in CLASSES:
        groups[dhash(p)].append(p)
by_class, dropped = defaultdict(list), 0
for g in groups.values():
    if len({p.parent.name for p in g}) > 1:
        dropped += len(g)   # conflicting labels
    else:
        by_class[g[0].parent.name].append(g[0])
split = {"train": [], "val": [], "test": []}
for c in CLASSES:
    items = by_class[c]; random.shuffle(items)
    a, b = int(.70 * len(items)), int(.85 * len(items))
    for k, part in zip(split, (items[:a], items[a:b], items[b:])):
        split[k] += [p.relative_to(root).as_posix() for p in part]
print({k: len(v) for k, v in split.items()}, "| dropped conflicting:", dropped)
json.dump(split, open("split.json", "w"))

norm = T.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
plain = T.Compose([T.Resize((224, 224)), T.ToTensor(), norm])
aug = T.Compose([T.Resize((224, 224)), T.RandomHorizontalFlip(), T.RandomAffine(15, (.08, .08), (.9, 1.1)),
                 T.ColorJitter(.2, .2), T.ToTensor(), norm])

class DS(Dataset):
    def __init__(s, files, tf): s.files, s.tf = files, tf
    def __len__(s): return len(s.files)
    def __getitem__(s, i):
        p = root / s.files[i]
        return s.tf(Image.open(p).convert("RGB")), CLASSES.index(p.parent.name)

dev = "cuda" if torch.cuda.is_available() else "cpu"
net = models.resnet18(weights="IMAGENET1K_V1")
net.fc = torch.nn.Linear(net.fc.in_features, 4)
net.to(dev)
train = DataLoader(DS(split["train"], aug), 64, shuffle=True, num_workers=2)
val = DataLoader(DS(split["val"], plain), 128, num_workers=2)
opt = torch.optim.AdamW(net.parameters(), 2e-4, weight_decay=.01)
sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, 10)
best = 0
for epoch in range(10):
    net.train()
    for x, y in train:
        opt.zero_grad()
        torch.nn.functional.cross_entropy(net(x.to(dev)), y.to(dev)).backward()
        opt.step()
    sched.step()
    net.eval()
    with torch.no_grad():
        acc = sum((net(x.to(dev)).argmax(1).cpu() == y).sum().item() for x, y in val) / len(split["val"])
    print(f"epoch {epoch+1}: val accuracy {acc:.4f}")
    if acc > best:
        best = acc; torch.save(net.state_dict(), "mri_model.pth")
print("Done. Download mri_model.pth -> backend/model/  and split.json -> eval/")
try:
    from google.colab import files
    files.download("mri_model.pth"); files.download("split.json")
except Exception:
    print("Download the two files from the Colab Files panel.")
