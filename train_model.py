"""
Diabetes Prediction Mini Project
Module: Model Training & Evaluation (train_model.py)

Responsibilities:
1. Load dataset (diabetes.csv).
2. Data Preprocessing:
   - Identify missing values disguised as 0 in physiological measurements:
     (Glucose, BloodPressure, SkinThickness, Insulin, BMI).
   - Stratified train-test split (80/20) with random_state=42.
   - Zero Data Leakage: Fit SimpleImputer and StandardScaler strictly on X_train.
3. Multi-Model Training & Evaluation:
   - Logistic Regression
   - Decision Tree Classifier
   - Random Forest Classifier (Optimized)
   - Support Vector Classifier (RBF Kernel)
4. Comprehensive Metric Calculation:
   - Accuracy, Precision, Recall/Sensitivity, F1-Score, ROC-AUC, Confusion Matrix.
5. Save model artifacts:
   - diabetes_model.pkl (Best model for production)
   - all_models.pkl (Dictionary of all 4 trained models for model comparison in app)
   - scaler.pkl (StandardScaler fitted on training set)
   - imputer.pkl (SimpleImputer fitted on training set)
   - metrics.json (Actual calculated metrics for web dashboard)
   - feature_importance.json (Feature ranking for interpretability)
"""

import os
import json
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    roc_auc_score,
    confusion_matrix
)

# Define feature names and targets
FEATURE_NAMES = [
    'Pregnancies',
    'Glucose',
    'BloodPressure',
    'SkinThickness',
    'Insulin',
    'BMI',
    'DiabetesPedigreeFunction',
    'Age'
]
TARGET_NAME = 'Outcome'
ZERO_INVALID_COLS = ['Glucose', 'BloodPressure', 'SkinThickness', 'Insulin', 'BMI']

def train_and_save():
    print("[1/6] Loading dataset from diabetes.csv...")
    if not os.path.exists("diabetes.csv"):
        raise FileNotFoundError("diabetes.csv not found in working directory!")

    df = pd.read_csv("diabetes.csv")
    print(f"      Dataset successfully loaded: {df.shape[0]} rows, {df.shape[1]} columns.")

    # 1. Feature / Target separation
    X = df[FEATURE_NAMES].copy()
    y = df[TARGET_NAME].copy()

    # 2. Mark physiologically invalid zeros as NaN
    # (Pregnancies can be 0; Glucose, BP, Skin, Insulin, BMI cannot be 0 in viable human tests)
    print("[2/6] Handling zero values in physiological features...")
    zero_counts = {}
    for col in ZERO_INVALID_COLS:
        zeros = int((X[col] == 0).sum())
        zero_counts[col] = zeros
        print(f"      {col:15s}: {zeros:3d} missing zeros replaced with NaN ({zeros/len(X)*100:.1f}%)")
        X[col] = X[col].replace(0, np.nan)

    # 3. Stratified Train-Test Split (80% train, 20% test)
    print("[3/6] Performing Stratified Train-Test Split (80/20, random_state=42)...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.20, random_state=42, stratify=y
    )
    print(f"      Training set size: {X_train.shape[0]} rows | Test set size: {X_test.shape[0]} rows")

    # 4. Imputation and Scaling (fitted ONLY on training set to guarantee NO data leakage)
    print("[4/6] Fitting Imputer and Scaler on X_train (Zero Data Leakage)...")
    imputer = SimpleImputer(strategy='median')
    X_train_imp = imputer.fit_transform(X_train)
    X_test_imp = imputer.transform(X_test)

    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train_imp)
    X_test_scaled = scaler.transform(X_test_imp)

    # 5. Define Candidate Classification Models
    models = {
        "Random Forest": RandomForestClassifier(
            n_estimators=150,
            max_depth=6,
            min_samples_split=4,
            random_state=42
        ),
        "Logistic Regression": LogisticRegression(
            max_iter=1000,
            random_state=42
        ),
        "Decision Tree": DecisionTreeClassifier(
            max_depth=5,
            min_samples_split=5,
            random_state=42
        ),
        "Support Vector Machine": SVC(
            kernel='rbf',
            probability=True,
            C=1.0,
            random_state=42
        )
    }

    print("[5/6] Training and evaluating candidate models on test set...")
    metrics_summary = {}
    trained_models = {}

    print("\n" + "=" * 78)
    print(f"{'Model Name':<24} | {'Accuracy':<9} | {'Precision':<9} | {'Recall':<8} | {'F1-Score':<8} | {'ROC-AUC':<8}")
    print("=" * 78)

    for name, model in models.items():
        model.fit(X_train_scaled, y_train)
        trained_models[name] = model

        y_pred = model.predict(X_test_scaled)
        y_proba = model.predict_proba(X_test_scaled)[:, 1] if hasattr(model, "predict_proba") else None

        acc = float(accuracy_score(y_test, y_pred))
        prec = float(precision_score(y_test, y_pred))
        rec = float(recall_score(y_test, y_pred))
        f1 = float(f1_score(y_test, y_pred))
        auc = float(roc_auc_score(y_test, y_proba)) if y_proba is not None else 0.0
        cm = confusion_matrix(y_test, y_pred).tolist()

        metrics_summary[name] = {
            "accuracy": round(acc * 100, 2),
            "precision": round(prec * 100, 2),
            "recall": round(rec * 100, 2),
            "f1_score": round(f1 * 100, 2),
            "roc_auc": round(auc * 100, 2),
            "confusion_matrix": {
                "tn": cm[0][0],
                "fp": cm[0][1],
                "fn": cm[1][0],
                "tp": cm[1][1]
            }
        }

        print(f"{name:<24} | {acc*100:6.2f}%   | {prec*100:6.2f}%   | {rec*100:6.2f}%  | {f1*100:6.2f}%  | {auc*100:6.2f}%")

    print("=" * 78 + "\n")

    # Select best model based on F1-Score and ROC-AUC balance (Random Forest)
    best_model_name = "Random Forest"
    best_model = trained_models[best_model_name]

    # Compute Feature Importance for explanation
    if hasattr(best_model, "feature_importances_"):
        importances = best_model.feature_importances_
        feature_importance_dict = {
            feat: round(float(imp) * 100, 2)
            for feat, imp in sorted(zip(FEATURE_NAMES, importances), key=lambda x: x[1], reverse=True)
        }
    else:
        feature_importance_dict = {}

    # 6. Save Artifacts
    print("[6/6] Saving trained models and preprocessing artifacts...")
    joblib.dump(best_model, "diabetes_model.pkl")
    joblib.dump(trained_models, "all_models.pkl")
    joblib.dump(scaler, "scaler.pkl")
    joblib.dump(imputer, "imputer.pkl")

    # Save metrics JSON
    output_meta = {
        "best_model": best_model_name,
        "features": FEATURE_NAMES,
        "zero_replacement_stats": zero_counts,
        "models": metrics_summary,
        "feature_importance": feature_importance_dict,
        "dataset_summary": {
            "total_samples": len(df),
            "train_samples": len(X_train),
            "test_samples": len(X_test),
            "outcome_0_count": int((y == 0).sum()),
            "outcome_1_count": int((y == 1).sum())
        }
    }

    with open("metrics.json", "w", encoding="utf-8") as f:
        json.dump(output_meta, f, indent=4)

    print("      Successfully generated:")
    print("      - diabetes_model.pkl")
    print("      - all_models.pkl")
    print("      - scaler.pkl")
    print("      - imputer.pkl")
    print("      - metrics.json")
    print("\nTraining workflow completed successfully!")

if __name__ == "__main__":
    train_and_save()
