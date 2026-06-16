import json
import random
from pathlib import Path

random.seed(42)

BASE_DIR = Path(__file__).resolve().parent.parent

input_path = BASE_DIR / "processed" / "spacy_training_data_v5.json"

with open(input_path, encoding="utf-8") as f:
    data = json.load(f)

random.shuffle(data)

n = len(data)

train_end = int(n * 0.80)
dev_end = int(n * 0.90)

train = data[:train_end]
dev = data[train_end:dev_end]
test = data[dev_end:]

for name, dataset in [
    ("train_v5", train),
    ("dev_v5", dev),
    ("test_v5", test),
]:
    with open(
        BASE_DIR / "processed" / f"{name}.json",
        "w",
        encoding="utf-8",
    ) as f:
        json.dump(dataset, f, indent=2, ensure_ascii=False)

print(f"Train: {len(train)}")
print(f"Dev: {len(dev)}")
print(f"Test: {len(test)}")