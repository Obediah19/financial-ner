import json
import random
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

input_path = BASE_DIR / "processed" / "spacy_training_data.json"

with open(input_path, "r", encoding="utf-8") as f:
    data = json.load(f)

random.seed(42)
random.shuffle(data)

n = len(data)

train_end = int(0.8 * n)
dev_end = int(0.9 * n)

train = data[:train_end]
dev = data[train_end:dev_end]
test = data[dev_end:]

for name, dataset in [
    ("train", train),
    ("dev", dev),
    ("test", test),
]:

    output_path = BASE_DIR / "processed" / f"{name}.json"

    with open(output_path, "w", encoding="utf-8") as f:

        json.dump(
            dataset,
            f,
            indent=4,
            ensure_ascii=False
        )

print("Train:", len(train))
print("Dev:", len(dev))
print("Test:", len(test))