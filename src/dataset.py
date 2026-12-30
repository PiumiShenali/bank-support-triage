"""Read the published train/test split shared by training and evaluation."""

import csv


def load_split(path, split):
    with open(path, newline="", encoding="utf-8") as data:
        rows = [row for row in csv.DictReader(data) if row["split"] == split]
    if not rows:
        raise ValueError(f"No {split} rows in {path}")
    return [row["text"] for row in rows], [row["label"] for row in rows]
