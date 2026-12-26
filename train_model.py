
import os
import joblib
import yfinance as yf
import pandas as pd
import numpy as np

from sklearn.ensemble import RandomForestRegressor, ExtraTreesRegressor, HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score

print("Downloading Gold Price Data...")

os.makedirs("data", exist_ok=True)

gold = yf.download(
    "GC=F",
    period="5y",
    interval="1d",
    auto_adjust=True,
    progress=False
)

if gold.empty:
    raise ValueError("Gold data download failed. Check your internet connection.")

if isinstance(gold.columns, pd.MultiIndex):
    gold.columns = gold.columns.get_level_values(0)

df = gold[["Close"]].copy().dropna()
df["Price"] = df["Close"]

# Features use only previous days' prices
df["Previous_Day"] = df["Price"].shift(1)
df["Previous_2_Days"] = df["Price"].shift(2)
df["Previous_3_Days"] = df["Price"].shift(3)
df["Previous_7_Days"] = df["Price"].shift(7)

df["Moving_Average_7"] = df["Price"].shift(1).rolling(7).mean()
df["Moving_Average_30"] = df["Price"].shift(1).rolling(30).mean()

df = df.dropna()

features = [
    "Previous_Day",
    "Previous_2_Days",
    "Previous_3_Days",
    "Previous_7_Days",
    "Moving_Average_7",
    "Moving_Average_30"
]

X = df[features]
y = df["Price"]

# Chronological split: 70% training, 10% validation, 20% testing
train_end = int(len(df) * 0.70)
val_end = int(len(df) * 0.80)

X_train = X.iloc[:train_end]
y_train = y.iloc[:train_end]

X_val = X.iloc[train_end:val_end]
y_val = y.iloc[train_end:val_end]

X_test = X.iloc[val_end:]
y_test = y.iloc[val_end:]

print("Comparing AI Models...")

models = {
    "Ridge Regression": Ridge(alpha=10),
    "Random Forest": RandomForestRegressor(
        n_estimators=300,
        max_depth=8,
        min_samples_leaf=3,
        random_state=42
    ),
    "Extra Trees": ExtraTreesRegressor(
        n_estimators=300,
        max_depth=8,
        min_samples_leaf=3,
        random_state=42
    ),
    "Gradient Boosting": HistGradientBoostingRegressor(
        max_iter=150,
        learning_rate=0.05,
        l2_regularization=2,
        random_state=42
    )
}

best_name = None
best_model = None
best_validation_r2 = -float("inf")

for name, candidate in models.items():
    candidate.fit(X_train, y_train)
    val_predictions = candidate.predict(X_val)
    score = r2_score(y_val, val_predictions)

    print(name, "Validation R2:", round(score, 4))

    if score > best_validation_r2:
        best_validation_r2 = score
        best_name = name
        best_model = candidate

# Refit selected model using training + validation data
X_final_train = X.iloc[:val_end]
y_final_train = y.iloc[:val_end]

best_model.fit(X_final_train, y_final_train)

# Evaluate only on untouched test data
predictions = best_model.predict(X_test)

mae = mean_absolute_error(y_test, predictions)
r2 = r2_score(y_test, predictions)

# Simple previous-day price baseline for comparison
baseline_predictions = X_test["Previous_Day"]
baseline_r2 = r2_score(y_test, baseline_predictions)
baseline_mae = mean_absolute_error(y_test, baseline_predictions)

# Save model, features and dataset
joblib.dump(best_model, "gold_model.pkl")
joblib.dump(features, "features.pkl")
df.to_csv("data/gold_data.csv")

joblib.dump({
    "mae": float(mae),
    "r2": float(r2),
    "baseline_r2": float(baseline_r2),
    "baseline_mae": float(baseline_mae),
    "model_name": best_name,
    "train_records": len(X_final_train),
    "test_records": len(X_test)
}, "model_metrics.pkl")

print("\nMODEL TRAINED SUCCESSFULLY!")
print("Selected Model:", best_name)
print("Total Records:", len(df))
print("Test MAE:", round(mae, 2))
print("Test R2 Score:", round(r2, 4))
print("Previous-Day Baseline R2:", round(baseline_r2, 4))
print("Model and metrics saved successfully!")
