import json
import random
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

input_path = (
    BASE_DIR
    / "processed"
    / "spacy_training_data_v2.json"
)

with open(input_path, encoding="utf-8") as f:
    data = json.load(f)

random.seed(42)
random.shuffle(data)

n = len(data)

train_end = int(n * 0.8)
dev_end = int(n * 0.9)

train = data[:train_end]
dev = data[train_end:dev_end]
test = data[dev_end:]

for name, dataset in [
    ("train_v2", train),
    ("dev_v2", dev),
    ("test_v2", test),
]:

    with open(
        BASE_DIR / "processed" / f"{name}.json",
        "w",
        encoding="utf-8",
    ) as f:

        json.dump(
            dataset,
            f,
            indent=4,
            ensure_ascii=False,
        )

print("Train:", len(train))
print("Dev:", len(dev))
print("Test:", len(test))