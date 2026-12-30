"""Simulate a labelling mistake: send most fraud training rows to the cards team.

The test split is untouched. Usage: corrupt_labels.py OUTPUT_CSV
"""

import csv
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
rng = random.Random(42)
with (ROOT / "data/messages.csv").open(newline="", encoding="utf-8") as source:
    rows = list(csv.DictReader(source))
changed = 0
for row in rows:
    if row["split"] == "train" and row["label"] == "fraud_security" and rng.random() < 0.6:
        row["label"] = "cards"
        changed += 1
with open(sys.argv[1], "w", newline="", encoding="utf-8") as output:
    writer = csv.DictWriter(output, ["text", "label", "split"], lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
print(f"Relabelled {changed} fraud training messages as cards")
