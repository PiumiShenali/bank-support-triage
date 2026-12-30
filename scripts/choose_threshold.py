"""Compare routing thresholds with 5-fold cross-validation on the training split only."""

import sys
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import make_pipeline

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from dataset import load_split  # noqa: E402

texts, labels = load_split(ROOT / "data/messages.csv", "train")
labels = np.array(labels)
# Same settings as src/train.py.
model = make_pipeline(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True),
                      LogisticRegression(C=10, max_iter=2000, class_weight="balanced"))
folds = StratifiedKFold(5, shuffle=True, random_state=42)
scores = cross_val_predict(model, texts, labels, cv=folds, method="predict_proba")
predicted, confidence = np.unique(labels)[scores.argmax(1)], scores.max(1)
fraud = labels == "fraud_security"

print("| Threshold | Routed automatically | Accuracy when routed | Fraud messages auto-routed to the wrong team |")
print("|---|---|---|---|")
for threshold in (0.4, 0.5, 0.6, 0.7, 0.8):
    routed = confidence >= threshold
    wrong = routed & (predicted != labels)
    print(f"| {threshold:.2f} | {routed.mean():.1%} | {1 - wrong.sum() / routed.sum():.1%} | {(wrong & fraud).sum() / fraud.sum():.1%} |")
