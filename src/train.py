"""Train the support-message router. Adapted from the workshop repo (see NOTICE.md)."""

import os
import tarfile
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from dataset import load_split

ROOT = Path(__file__).resolve().parents[1]


def main():
    data_path = Path(os.environ.get("TRIAGE_DATA_PATH", ROOT / "data/messages.csv"))
    model_dir = Path(os.environ.get("TRIAGE_MODEL_DIR", ROOT / "artifacts"))
    version = os.environ["TRIAGE_MODEL_VERSION"]

    texts, labels = load_split(data_path, "train")
    model = Pipeline([
        ("tfidf", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True)),
        # Balanced weights stop the small fraud class being outvoted by payments.
        ("classifier", LogisticRegression(C=10, max_iter=2000, class_weight="balanced")),
    ])
    model.fit(texts, labels)

    model_dir.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, model_dir / "message_router.joblib")
    (model_dir / "model-version.txt").write_text(f"{version}\n", encoding="utf-8")
    # A processing job must build the archive itself; a training job does it automatically.
    if archive_path := os.environ.get("TRIAGE_ARCHIVE_PATH"):
        with tarfile.open(archive_path, "w:gz") as archive:
            for name in ("message_router.joblib", "model-version.txt"):
                archive.add(model_dir / name, arcname=name)
    print(f"Trained {version} on {len(texts)} messages")


if __name__ == "__main__":
    main()
