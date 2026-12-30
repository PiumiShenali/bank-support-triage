"""Build data/messages.csv from the published Banking77 CSV files.

Usage: python scripts/prepare_data.py TRAIN_CSV TEST_CSV
The published train/test split is preserved in a `split` column.
"""

import csv
import json
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    mapping = json.loads((ROOT / "config/intent_to_team.json").read_text(encoding="utf-8"))
    team_of = {intent: team for team, intents in mapping.items() for intent in intents}
    if len(team_of) != sum(map(len, mapping.values())):
        raise SystemExit("An intent is mapped to more than one team.")

    rows, seen, dropped = [], set(), 0
    # Test rows are read first, so a duplicate can never leak from test into train.
    for split, path in (("test", sys.argv[2]), ("train", sys.argv[1])):
        with open(path, newline="", encoding="utf-8") as source:
            for row in csv.DictReader(source):
                text = " ".join(row["text"].split())
                key = text.casefold()
                if key in seen:
                    dropped += 1
                    continue
                seen.add(key)
                rows.append((text, team_of[row["category"]], split))

    rows.sort(key=lambda row: row[2] == "test")
    with (ROOT / "data/messages.csv").open("w", newline="", encoding="utf-8") as output:
        writer = csv.writer(output, lineterminator="\n")
        writer.writerow(["text", "label", "split"])
        writer.writerows(rows)
    print(f"Dropped {dropped} duplicate messages")
    for split in ("train", "test"):
        print(split, dict(Counter(r[1] for r in rows if r[2] == split)))


if __name__ == "__main__":
    main()
