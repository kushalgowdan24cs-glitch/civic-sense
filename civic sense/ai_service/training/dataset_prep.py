"""Prepare stratified train/val/test manifest from folder-per-class raw image directory."""

import argparse
import json
from pathlib import Path
from typing import Dict, List

from PIL import Image
from sklearn.model_selection import train_test_split

from app.categories import CATEGORY_SLUGS

VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp"}


def build_dataset_manifest(raw_dir: Path, out_manifest: Path, seed: int = 42) -> Dict:
    samples: List[Dict] = []
    class_counts: Dict[str, int] = {slug: 0 for slug in CATEGORY_SLUGS}

    for slug in CATEGORY_SLUGS:
        class_dir = raw_dir / slug
        if not class_dir.exists():
            continue
        for img_path in sorted(class_dir.rglob("*")):
            if img_path.suffix.lower() not in VALID_EXTENSIONS:
                continue
            try:
                with Image.open(img_path) as im:
                    im.verify()
                samples.append({"path": str(img_path.resolve()), "label": slug})
                class_counts[slug] += 1
            except Exception:
                continue

    if len(samples) < 16:
        raise RuntimeError(
            f"Insufficient valid images found in {raw_dir} ({len(samples)}). "
            "Place labeled images under data/raw/<category_slug>/ before preparing splits."
        )

    labels = [s["label"] for s in samples]
    train_s, temp_s = train_test_split(samples, test_size=0.30, stratify=labels, random_state=seed)
    temp_labels = [s["label"] for s in temp_s]
    val_s, test_s = train_test_split(temp_s, test_size=0.50, stratify=temp_labels, random_state=seed)

    manifest = {
        "total_images": len(samples),
        "class_counts": class_counts,
        "splits": {"train": train_s, "val": val_s, "test": test_s},
    }
    out_manifest.parent.mkdir(parents=True, exist_ok=True)
    out_manifest.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Prepare civic issue dataset splits.")
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw"))
    parser.add_argument("--out", type=Path, default=Path("data/processed/manifest.json"))
    args = parser.parse_args()
    summary = build_dataset_manifest(args.raw_dir, args.out)
    print(f"Prepared {summary['total_images']} images -> {args.out}")
