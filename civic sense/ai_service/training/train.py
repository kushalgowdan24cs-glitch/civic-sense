"""Transfer learning fine-tuning pipeline for MobileNetV3-Small on civic issues."""

import argparse
import json
from pathlib import Path

from sklearn.metrics import f1_score
import torch
import torch.nn as nn
from torch.utils.data import DataLoader

from app.categories import CATEGORY_SLUGS
from app.model import build_civic_mobilenet
from app.preprocessing import EVAL_TRANSFORM
from training.preprocess import CivicManifestDataset, TRAIN_TRANSFORM


def train_model(
    manifest_path: Path,
    output_path: Path,
    epochs: int = 12,
    batch_size: int = 16,
    lr: float = 3e-4,
):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    train_ds = CivicManifestDataset(manifest["splits"]["train"], transform=TRAIN_TRANSFORM)
    val_ds = CivicManifestDataset(manifest["splits"]["val"], transform=EVAL_TRANSFORM)

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = build_civic_mobilenet(num_classes=len(CATEGORY_SLUGS), pretrained_backbone=True).to(device)

    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs)

    best_val_f1 = -1.0
    output_path.parent.mkdir(parents=True, exist_ok=True)

    for epoch in range(1, epochs + 1):
        model.train()
        total_loss = 0.0
        for x, y in train_loader:
            x, y = x.to(device), y.to(device)
            optimizer.zero_grad()
            logits = model(x)
            loss = criterion(logits, y)
            loss.backward()
            optimizer.step()
            total_loss += loss.item()
        scheduler.step()

        model.eval()
        preds, targets = [], []
        with torch.no_grad():
            for x, y in val_loader:
                logits = model(x.to(device))
                preds.extend(torch.argmax(logits, dim=1).cpu().tolist())
                targets.extend(y.tolist())
        val_f1 = f1_score(targets, preds, average="macro", zero_division=0)
        print(f"Epoch {epoch}/{epochs} | Train Loss: {total_loss/max(1,len(train_loader)):.4f} | Val Macro-F1: {val_f1:.4f}")

        if val_f1 >= best_val_f1:
            best_val_f1 = val_f1
            torch.save(
                {
                    "model_state_dict": model.state_dict(),
                    "model_version": "civic_mobilenetv3_v1",
                    "categories": CATEGORY_SLUGS,
                    "val_macro_f1": best_val_f1,
                },
                output_path,
            )

    print(f"Saved best checkpoint (Val Macro-F1={best_val_f1:.4f}) to {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path("data/processed/manifest.json"))
    parser.add_argument("--out", type=Path, default=Path("models/civic_mobilenetv3.pt"))
    parser.add_argument("--epochs", type=int, default=12)
    args = parser.parse_args()
    train_model(args.manifest, args.out, epochs=args.epochs)
