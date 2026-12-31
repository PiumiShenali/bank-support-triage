"""Compare scores on seen and unseen messages to look for overfitting or underfitting."""

import sys
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score, recall_score
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dataset import load_split  # noqa: E402

FRAUD = "fraud_security"
train_texts, train_labels = load_split(ROOT / "data/messages.csv", "train")
test_texts, test_labels = load_split(ROOT / "data/messages.csv", "test")
# Same settings as src/train.py.
model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                      LogisticRegression(C=10, max_iter=2000, class_weight="balanced"))


def row(name, labels, predicted):
    fraud = recall_score(labels, predicted, labels=[FRAUD], average=None)[0]
    print(f"| {name} | {accuracy_score(labels, predicted):.3f} | "
          f"{f1_score(labels, predicted, average='macro'):.3f} | {fraud:.3f} |")


print("| Data | Accuracy | Macro F1 | Fraud recall |")
print("|---|---|---|---|")
folds = StratifiedKFold(5, shuffle=True, random_state=42)
cross_validated = cross_val_predict(model, train_texts, train_labels, cv=folds)
model.fit(train_texts, train_labels)
row("Training messages (seen)", train_labels, model.predict(train_texts))
row("5-fold cross-validation (unseen)", train_labels, cross_validated)
row("Test messages (unseen)", test_labels, model.predict(test_texts))
