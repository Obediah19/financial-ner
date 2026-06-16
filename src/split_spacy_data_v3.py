import json
import random
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

random.seed(42)

with open(
    BASE_DIR / "processed" / "spacy_training_axis_v3.json",
    encoding="utf-8"
) as f:
    data = json.load(f)

random.shuffle(data)

n = len(data)

train = data[:int(0.8*n)]
dev = data[int(0.8*n):int(0.9*n)]
test = data[int(0.9*n):]

for name, dataset in [
    ("train_v3.json", train),
    ("dev_v3.json", dev),
    ("test_v3.json", test),
]:
    with open(
        BASE_DIR / "processed" / name,
        "w",
        encoding="utf-8"
    ) as f:
        json.dump(
            dataset,
            f,
            indent=4,
            ensure_ascii=False
        )

print("Train:", len(train))
print("Dev:", len(dev))
print("Test:", len(test))