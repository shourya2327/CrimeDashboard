import math
from typing import Any, Dict, List
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


class CrimeMLService:
    """Scikit-learn Regression + Classification engine for crime count and risk prediction."""

    def __init__(self) -> None:
        self.reg_pipeline: Pipeline | None = None
        self.clf_pipeline: Pipeline | None = None
        self.metrics: Dict[str, Any] = {}
        self.quantiles: Dict[str, float] = {"q33": 45.0, "q66": 82.0, "q88": 118.0}
        self.trained_rows: int = 0

    @staticmethod
    def _build_features(df: pd.DataFrame) -> pd.DataFrame:
        feats = pd.DataFrame()
        feats["year"] = df["year"].astype(int)
        feats["month"] = df["month"].astype(int)
        feats["month_sin"] = np.sin(2 * math.pi * feats["month"] / 12.0)
        feats["month_cos"] = np.cos(2 * math.pi * feats["month"] / 12.0)
        feats["state"] = df["state"].astype(str)
        feats["city"] = df["city"].astype(str)
        feats["category"] = df["category"].astype(str)
        return feats

    def _risk_from_count(self, count: float) -> str:
        if count >= self.quantiles["q88"]:
            return "Critical"
        if count >= self.quantiles["q66"]:
            return "High"
        if count >= self.quantiles["q33"]:
            return "Medium"
        return "Low"

    def train(self, df: pd.DataFrame) -> Dict[str, Any]:
        if df.empty or len(df) < 25:
            self.metrics = {
                "status": "Insufficient data",
                "r2_score": 0.0,
                "mae": 0.0,
                "classifier_accuracy": 0.0,
                "trained_rows": len(df),
            }
            return self.metrics

        X = self._build_features(df)
        y_reg = df["crime_count"].astype(float)

        q33, q66, q88 = np.percentile(y_reg.values, [33, 66, 88])
        self.quantiles = {"q33": float(q33), "q66": float(q66), "q88": float(q88)}
        y_clf = y_reg.apply(self._risk_from_count)

        cat_cols = ["state", "city", "category"]
        num_cols = ["year", "month", "month_sin", "month_cos"]

        preprocessor_reg = ColumnTransformer(
            transformers=[
                ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
                ("num", "passthrough", num_cols),
            ]
        )
        preprocessor_clf = ColumnTransformer(
            transformers=[
                ("cat", OneHotEncoder(handle_unknown="ignore"), cat_cols),
                ("num", "passthrough", num_cols),
            ]
        )

        self.reg_pipeline = Pipeline([
            ("prep", preprocessor_reg),
            ("model", RandomForestRegressor(n_estimators=120, max_depth=14, random_state=42, n_jobs=-1)),
        ])
        self.clf_pipeline = Pipeline([
            ("prep", preprocessor_clf),
            ("model", RandomForestClassifier(n_estimators=120, max_depth=14, random_state=42, n_jobs=-1)),
        ])

        X_train, X_test, yr_train, yr_test, yc_train, yc_test = train_test_split(
            X, y_reg, y_clf, test_size=0.2, random_state=42
        )

        self.reg_pipeline.fit(X_train, yr_train)
        self.clf_pipeline.fit(X_train, yc_train)

        yr_pred = self.reg_pipeline.predict(X_test)
        yc_pred = self.clf_pipeline.predict(X_test)

        # Refit on full data after evaluation for best production accuracy
        r2 = round(float(r2_score(yr_test, yr_pred)), 3)
        mae = round(float(mean_absolute_error(yr_test, yr_pred)), 2)
        acc = round(float(accuracy_score(yc_test, yc_pred)) * 100, 1)

        self.reg_pipeline.fit(X, y_reg)
        self.clf_pipeline.fit(X, y_clf)
        self.trained_rows = len(df)

        self.metrics = {
            "status": "Active & Trained",
            "regressor": "RandomForestRegressor (120 trees)",
            "classifier": "RandomForestClassifier (120 trees)",
            "r2_score": r2,
            "mae": mae,
            "classifier_accuracy": acc,
            "trained_rows": self.trained_rows,
            "thresholds": {k: round(v, 1) for k, v in self.quantiles.items()},
        }
        return self.metrics

    def predict(
        self,
        df_history: pd.DataFrame,
        state: str,
        city: str,
        year: int,
        month: int,
        category: str,
    ) -> Dict[str, Any]:
        if self.reg_pipeline is None or self.clf_pipeline is None:
            self.train(df_history)

        sample = pd.DataFrame([{
            "year": int(year),
            "month": int(month),
            "state": state,
            "city": city,
            "category": category,
        }])
        X_in = self._build_features(sample)

        pred_count = max(1.0, float(self.reg_pipeline.predict(X_in)[0]))  # type: ignore
        pred_risk = str(self.clf_pipeline.predict(X_in)[0])  # type: ignore

        proba_map: Dict[str, float] = {}
        if hasattr(self.clf_pipeline, "predict_proba"):
            classes = self.clf_pipeline.classes_
            probs = self.clf_pipeline.predict_proba(X_in)[0]
            proba_map = {str(c): round(float(p) * 100, 1) for c, p in zip(classes, probs)}

        confidence = round(max(proba_map.values()) if proba_map else 82.0, 1)

        # 6-month forward forecast starting from (year, month)
        forecast: List[Dict[str, Any]] = []
        cur_y, cur_m = int(year), int(month)
        for step in range(6):
            row_df = pd.DataFrame([{
                "year": cur_y,
                "month": cur_m,
                "state": state,
                "city": city,
                "category": category,
            }])
            val = max(1.0, float(self.reg_pipeline.predict(self._build_features(row_df))[0]))  # type: ignore
            forecast.append({
                "label": f"{MONTH_NAMES[cur_m - 1]} {cur_y}",
                "year": cur_y,
                "month": cur_m,
                "predicted_count": round(val, 1),
                "risk_level": self._risk_from_count(val),
            })
            cur_m += 1
            if cur_m > 12:
                cur_m = 1
                cur_y += 1

        # Historical average comparison for context
        hist_slice = df_history[
            (df_history["state"] == state)
            & (df_history["city"] == city)
            & (df_history["category"] == category)
        ]
        if hist_slice.empty:
            hist_slice = df_history[df_history["city"] == city]
        hist_avg = round(float(hist_slice["crime_count"].mean()), 1) if not hist_slice.empty else round(pred_count, 1)
        delta_pct = round(((pred_count - hist_avg) / hist_avg) * 100, 1) if hist_avg > 0 else 0.0
        trend_direction = "Rising" if delta_pct > 4.0 else ("Declining" if delta_pct < -4.0 else "Stable")

        # Category risk ranking for that city at target year/month
        all_cats = sorted(df_history["category"].unique().tolist())
        cat_rows = pd.DataFrame([
            {"year": int(year), "month": int(month), "state": state, "city": city, "category": c}
            for c in all_cats
        ])
        cat_preds = self.reg_pipeline.predict(self._build_features(cat_rows))  # type: ignore
        category_outlook = sorted(
            [
                {
                    "category": c,
                    "predicted_count": round(max(1.0, float(p)), 1),
                    "risk_level": self._risk_from_count(float(p)),
                }
                for c, p in zip(all_cats, cat_preds)
            ],
            key=lambda x: x["predicted_count"],
            reverse=True,
        )

        # Recommendations for police/analyst action
        recommendations = [
            f"Deploy targeted {category.lower()} prevention units in {city} during {MONTH_NAMES[int(month) - 1]} {year}.",
            f"Projected trend is {trend_direction.lower()} ({delta_pct:+.1f}% vs city historical baseline of {hist_avg}).",
            f"Highest predicted threat category in {city}: {category_outlook[0]['category']} (~{category_outlook[0]['predicted_count']} cases)."
            if category_outlook else "Monitor regional patterns weekly.",
        ]

        return {
            "state": state,
            "city": city,
            "year": int(year),
            "month": int(month),
            "month_label": MONTH_NAMES[int(month) - 1],
            "category": category,
            "predicted_count": round(pred_count, 1),
            "risk_level": pred_risk,
            "confidence": confidence,
            "risk_probabilities": proba_map,
            "historical_avg": hist_avg,
            "delta_pct": delta_pct,
            "trend_direction": trend_direction,
            "forecast_6m": forecast,
            "category_outlook": category_outlook,
            "recommendations": recommendations,
            "model_metrics": self.metrics,
        }


ml_service = CrimeMLService()
