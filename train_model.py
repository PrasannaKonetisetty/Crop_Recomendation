from pathlib import Path
import json
import sys
import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score, classification_report, confusion_matrix,
    precision_recall_fscore_support
)
from sklearn.model_selection import train_test_split
from sklearn.naive_bayes import GaussianNB
from sklearn.neighbors import KNeighborsClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

ROOT = Path(__file__).resolve().parent
DATA_PATH = ROOT / "data" / "Crop_recommendation.csv"
ARTIFACTS = ROOT / "artifacts"
FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
TARGET = "label"


def load_dataset():
    if not DATA_PATH.exists():
        raise FileNotFoundError(
            f"Dataset not found: {DATA_PATH}\n"
            "Download the Kaggle Crop Recommendation Dataset and place it at "
            "data/Crop_recommendation.csv. See README.md."
        )
    df = pd.read_csv(DATA_PATH)
    df.columns = [str(c).strip().lower() for c in df.columns]
    required = [c.lower() for c in FEATURES] + [TARGET]
    missing = [c for c in required if c not in df.columns]
    if missing:
        raise ValueError(f"Dataset is missing required columns: {missing}. Found: {list(df.columns)}")

    df = df[required].copy()
    for col in [c.lower() for c in FEATURES]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df[TARGET] = df[TARGET].astype("string").str.strip()
    df = df.dropna()
    df = df[df[TARGET] != ""]
    if df.empty:
        raise ValueError("No usable rows remain after cleaning the dataset.")
    return df


def main():
    try:
        df = load_dataset()
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        raise SystemExit(1)

    x = df[[c.lower() for c in FEATURES]]
    y = df[TARGET].astype(str)
    if y.nunique() < 2:
        raise ValueError("The dataset must contain at least two crop classes.")

    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.20, random_state=42, stratify=y
    )

    models = {
        "Decision Tree": DecisionTreeClassifier(random_state=42),
        "Random Forest": RandomForestClassifier(
            n_estimators=300, random_state=42, class_weight="balanced",
            n_jobs=-1
        ),
        "KNN": Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", KNeighborsClassifier(n_neighbors=5))
        ]),
        "SVM": Pipeline([
            ("scaler", StandardScaler()),
            ("classifier", SVC(kernel="rbf", probability=True, random_state=42))
        ]),
        "Gaussian Naive Bayes": GaussianNB(),
        "MLP Neural Network": Pipeline([
    ("scaler", StandardScaler()),
    ("classifier", MLPClassifier(
        hidden_layer_sizes=(64, 32),
        max_iter=1000,
        early_stopping=False,
        random_state=42
    ))
]),
    }

    results = {}
    fitted = {}
    for name, model in models.items():
        print(f"Training {name}...")
        model.fit(x_train, y_train)
        predictions = model.predict(x_test)
        precision, recall, f1, _ = precision_recall_fscore_support(
            y_test, predictions, average="weighted", zero_division=0
        )
        results[name] = {
            "accuracy": round(float(accuracy_score(y_test, predictions)), 4),
            "precision_weighted": round(float(precision), 4),
            "recall_weighted": round(float(recall), 4),
            "f1_weighted": round(float(f1), 4),
        }
        fitted[name] = model
        print(f"  Accuracy: {results[name]['accuracy']:.4f}")

    # The Random Forest model is the main API model for a strong, interpretable
    # tabular baseline. The comparison results are retained for reporting.
    best_model = fitted["Random Forest"]
    final_predictions = best_model.predict(x_test)
    ARTIFACTS.mkdir(parents=True, exist_ok=True)
    joblib.dump(best_model, ARTIFACTS / "crop_model.joblib")

    metadata = {
        "model_name": "Random Forest",
        "features": FEATURES,
        "classes": sorted(str(v) for v in y.unique()),
        "dataset_rows_after_cleaning": int(len(df)),
        "number_of_classes": int(y.nunique()),
        "train_rows": int(len(x_train)),
        "test_rows": int(len(x_test)),
        "split": "80% train / 20% test",
        "random_state": 42,
        "metrics": results,
        "classification_report": classification_report(
            y_test, final_predictions, output_dict=True, zero_division=0
        ),
    }
    (ARTIFACTS / "model_metrics.json").write_text(
        json.dumps(metadata, indent=2), encoding="utf-8"
    )

    labels = sorted(y.unique())
    cm = confusion_matrix(y_test, final_predictions, labels=labels)
    plt.figure(figsize=(14, 11))
    sns.heatmap(cm, cmap="Greens", xticklabels=labels, yticklabels=labels)
    plt.title("Random Forest - Confusion Matrix")
    plt.xlabel("Predicted crop")
    plt.ylabel("Actual crop")
    plt.xticks(rotation=90)
    plt.yticks(rotation=0)
    plt.tight_layout()
    plt.savefig(ARTIFACTS / "confusion_matrix.png", dpi=160)
    plt.close()

    print("\nModel comparison (weighted metrics):")
    for name, metric in results.items():
        print(
            f"{name:22s} accuracy={metric['accuracy']:.4f} "
            f"precision={metric['precision_weighted']:.4f} "
            f"recall={metric['recall_weighted']:.4f} "
            f"f1={metric['f1_weighted']:.4f}"
        )
    print(f"\nSaved model and metrics in: {ARTIFACTS}")


if __name__ == "__main__":
    main()
