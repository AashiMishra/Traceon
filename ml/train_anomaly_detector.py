
import pandas as pd
import numpy as np
import joblib

from pathlib import Path
from sklearn.ensemble import IsolationForest
from sklearn.metrics import (
    precision_score,
    recall_score,
    f1_score,
    confusion_matrix
)

# --------------------------------------------------
# 1. FILE PATHS
# --------------------------------------------------

BASE_DIR = Path(__file__).parent

DATASET_PATH = BASE_DIR / "dataset" / "features.csv"
OUTPUT_PATH = BASE_DIR / "dataset" / "evaluation_results.csv"
MODEL_DIR = BASE_DIR / "models"
MODEL_PATH = MODEL_DIR / "isolation_forest.joblib"

# --------------------------------------------------
# 2. LOAD DATASET
# --------------------------------------------------

print("\nLoading dataset...")

df = pd.read_csv(
    DATASET_PATH,
    parse_dates=["timestamp"]
)

df = df.sort_values("timestamp").reset_index(drop=True)

print("Total windows:", len(df))
print("\nLabel distribution:")
print(df["label"].value_counts())

# --------------------------------------------------
# 3. SELECT FEATURES
# --------------------------------------------------

# Excluding req_count and hour because they may
# introduce misleading patterns in this experiment.

features = [
    "error_rate",
    "avg_rt",
    "p95_rt"
]

X = df[features].copy()

# Log transformation reduces the effect of
# extremely large response-time values.

X["avg_rt"] = np.log1p(X["avg_rt"])
X["p95_rt"] = np.log1p(X["p95_rt"])

y = df["label"].astype(int)

# --------------------------------------------------
# 4. TIME-BASED TRAIN-TEST SPLIT
# --------------------------------------------------

print("\nSplitting dataset...")

split = int(len(df) * 0.70)

# Avoid starting the test set in the middle
# of an anomaly episode.

while split < len(df) and df.loc[split, "label"] == 1:
    split += 1

if split >= len(df):
    raise ValueError(
        "No test data remains after adjusting the split."
    )

train_idx = df.index[:split]
test_idx = df.index[split:]

print("Training windows:", len(train_idx))
print("Testing windows:", len(test_idx))

# --------------------------------------------------
# 5. TRAIN ONLY ON NORMAL WINDOWS
# --------------------------------------------------

normal_idx = train_idx[
    df.loc[train_idx, "label"].values == 0
]

if len(normal_idx) == 0:
    raise ValueError("No normal training windows available.")

print("Normal training windows:", len(normal_idx))

model = IsolationForest(
    n_estimators=200,
    random_state=42,
    contamination="auto"
)

model.fit(X.loc[normal_idx])

print("\nIsolation Forest trained successfully!")

# --------------------------------------------------
# 6. CALCULATE ANOMALY THRESHOLD
# --------------------------------------------------

# Higher scores indicate more anomalous observations.

normal_scores = -model.score_samples(X.loc[normal_idx])

threshold = np.percentile(normal_scores, 99)

print("Anomaly threshold:", round(threshold, 4))

# --------------------------------------------------
# 7. PREDICT ON TEST DATA
# --------------------------------------------------

test = df.loc[test_idx].copy()

test_X = X.loc[test_idx]

test_scores = -model.score_samples(test_X)

test["if_pred"] = (
    test_scores > threshold
).astype(int)

# --------------------------------------------------
# 8. RULE-BASED BASELINE
# --------------------------------------------------

test["rule_pred"] = (
    (test["error_rate"] > 0.2) |
    (test["p95_rt"] > 3000)
).astype(int)

# --------------------------------------------------
# 9. HYBRID DETECTOR
# --------------------------------------------------

# Flag anomaly if either detector identifies it.

test["hybrid_pred"] = (
    test["rule_pred"] | test["if_pred"]
).astype(int)

print("\nHybrid detector created successfully!")

# --------------------------------------------------
# 10. EVALUATION OF ALL THREE DETECTORS
# --------------------------------------------------

results = []

detectors = [
    ("Rule Based", "rule_pred"),
    ("Isolation Forest", "if_pred"),
    ("Hybrid", "hybrid_pred")
]

for name, prediction_column in detectors:

    predictions = test[prediction_column]

    precision = precision_score(
        test["label"],
        predictions,
        zero_division=0
    )

    recall = recall_score(
        test["label"],
        predictions,
        zero_division=0
    )

    f1 = f1_score(
        test["label"],
        predictions,
        zero_division=0
    )

    matrix = confusion_matrix(
        test["label"],
        predictions,
        labels=[0, 1]
    )

    results.append({
        "model": name,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "true_negatives": int(matrix[0][0]),
        "false_positives": int(matrix[0][1]),
        "false_negatives": int(matrix[1][0]),
        "true_positives": int(matrix[1][1])
    })

    print(f"\n{name}")
    print("-------------------------")
    print(f"Precision: {precision:.4f}")
    print(f"Recall:    {recall:.4f}")
    print(f"F1 Score:  {f1:.4f}")
    print("Confusion matrix:")
    print(matrix)

# --------------------------------------------------
# 11. EVALUATE EACH FAULT TYPE
# --------------------------------------------------

print("\nRecall by fault type:")

fault_results = (
    test[test["label"] == 1]
    .groupby("fault_type")[
        ["rule_pred", "if_pred", "hybrid_pred"]
    ]
    .mean()
)

print(fault_results.round(4))

# --------------------------------------------------
# 12. CHECK MISSED HYBRID ANOMALIES
# --------------------------------------------------

missed = test[
    (test["label"] == 1) &
    (test["hybrid_pred"] == 0)
]

print("\nMissed hybrid anomalies:")

if missed.empty:
    print("No anomalous windows missed by the hybrid detector.")
else:
    print(
        missed[
            [
                "timestamp",
                "error_rate",
                "avg_rt",
                "p95_rt",
                "fault_type"
            ]
        ].to_string(index=False)
    )

# --------------------------------------------------
# 13. SAVE RESULTS AND MODEL
# --------------------------------------------------

MODEL_DIR.mkdir(parents=True, exist_ok=True)

results_df = pd.DataFrame(results)

results_df.to_csv(
    OUTPUT_PATH,
    index=False
)

joblib.dump(model, MODEL_PATH)

print("\nEvaluation results saved to:")
print(OUTPUT_PATH)

print("\nIsolation Forest model saved to:")
print(MODEL_PATH)

print("\nStep 2 evaluation completed!")
