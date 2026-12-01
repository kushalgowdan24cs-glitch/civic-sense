"""Training and evaluation image transforms for civic issue classification."""

from PIL import Image
from torch.utils.data import Dataset
from torchvision import transforms

from app.categories import CATEGORY_SLUGS
from app.preprocessing import EVAL_TRANSFORM, IMAGENET_MEAN, IMAGENET_STD

TRAIN_TRANSFORM = transforms.Compose(
    [
        transforms.RandomResizedCrop(224, scale=(0.75, 1.0)),
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.15),
        transforms.ToTensor(),
        transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
    ]
)


class CivicManifestDataset(Dataset):
    def __init__(self, records, transform=None):
        self.records = records
        self.transform = transform or EVAL_TRANSFORM
        self.label_to_idx = {slug: idx for idx, slug in enumerate(CATEGORY_SLUGS)}

    def __len__(self):
        return len(self.records)

    def __getitem__(self, idx):
        rec = self.records[idx]
        with Image.open(rec["path"]) as img:
            rgb = img.convert("RGB")
        tensor = self.transform(rgb)
        label_idx = self.label_to_idx[rec["label"]]
        return tensor, label_idx
