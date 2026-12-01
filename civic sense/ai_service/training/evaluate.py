"""Evaluate trained MobileNetV3 checkpoint on held-out test split."""

import argparse
import json
from pathlib import Path

from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
import torch
from torch.utils.data import DataLoader

from app.categories import CATEGORY_SLUGS
from app.model import build_civic_mobilenet
from app.preprocessing import EVAL_TRANSFORM
from training.preprocess import CivicManifestDataset


def evaluate_model(manifest_path: Path, checkpoint_path: Path, report_out: Path):
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    test_ds = CivicManifestDataset(manifest["splits"]["test"], transform=EVAL_TRANSFORM)
    test_loader = DataLoader(test_ds, batch_size=16, shuffle=False)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt = torch.load(checkpoint_path, map_location=device)
    model = build_civic_mobilenet(num_classes=len(CATEGORY_SLUGS), pretrained_backbone=False).to(device)
    model.load_state_dict(ckpt["model_state_dict"])
    model.eval()

    preds, targets = [], []
    with torch.no_grad():
        for x, y in test_loader:
            logits = model(x.to(device))
            preds.extend(torch.argmax(logits, dim=1).cpu().tolist())
            targets.extend(y.tolist())

    acc = accuracy_score(targets, preds)
    cls_report = classification_report(
        targets,
        preds,
        labels=list(range(len(CATEGORY_SLUGS))),
        target_names=CATEGORY_SLUGS,
        output_dict=True,
        zero_division=0,
    )
    cm = confusion_matrix(targets, preds, labels=list(range(len(CATEGORY_SLUGS)))).tolist()

    result = {"accuracy": round(acc, 4), "classification_report": cls_report, "confusion_matrix": cm}
    report_out.parent.mkdir(parents=True, exist_ok=True)
    report_out.write_text(json.dumps(result, indent=2), encoding="utf-8")
    print(f"Evaluation complete | Test Accuracy: {acc:.4f} | Report: {report_out}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, default=Path("data/processed/manifest.json"))
    parser.add_argument("--weights", type=Path, default=Path("models/civic_mobilenetv3.pt"))
    parser.add_argument("--out", type=Path, default=Path("models/eval_report.json"))
    args = parser.parse_args()
    evaluate_model(args.manifest, args.weights, args.out)
