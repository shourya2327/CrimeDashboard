from typing import Any, Dict, List
import numpy as np
import pandas as pd

MONTH_NAMES = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]


def compute_summary(df: pd.DataFrame) -> Dict[str, Any]:
    if df.empty:
        return {
            "total_crimes": 0,
            "total_records": 0,
            "avg_clearance": 0.0,
            "high_risk_cities": 0,
            "top_category": "N/A",
            "top_state": "N/A",
            "yoy_growth": 0.0,
            "active_states": 0,
            "active_cities": 0,
            "peak_month": "N/A",
        }

    total_crimes = int(df["crime_count"].sum())
    avg_clearance = round(float(df["clearance_rate"].mean()), 1)

    city_totals = df.groupby("city")["crime_count"].sum()
    high_threshold = float(np.percentile(city_totals.values, 65)) if len(city_totals) > 2 else 0
    high_risk_cities = int((city_totals >= high_threshold).sum())

    top_category = str(df.groupby("category")["crime_count"].sum().idxmax())
    top_state = str(df.groupby("state")["crime_count"].sum().idxmax())

    yearly = df.groupby("year")["crime_count"].sum().sort_index()
    yoy_growth = 0.0
    if len(yearly) >= 2:
        prev_val = float(yearly.iloc[-2])
        curr_val = float(yearly.iloc[-1])
        if prev_val > 0:
            yoy_growth = round(((curr_val - prev_val) / prev_val) * 100, 1)

    peak_m_idx = int(df.groupby("month")["crime_count"].sum().idxmax())
    peak_month = MONTH_NAMES[max(0, min(11, peak_m_idx - 1))]

    return {
        "total_crimes": total_crimes,
        "total_records": int(len(df)),
        "avg_clearance": avg_clearance,
        "high_risk_cities": high_risk_cities,
        "top_category": top_category,
        "top_state": top_state,
        "yoy_growth": yoy_growth,
        "active_states": int(df["state"].nunique()),
        "active_cities": int(df["city"].nunique()),
        "peak_month": peak_month,
    }


def compute_trends(df: pd.DataFrame) -> Dict[str, Any]:
    if df.empty:
        return {"monthly": [], "yearly": [], "seasonal_months": [], "category_trends": []}

    monthly_df = (
        df.groupby(["year", "month"], as_index=False)
        .agg(crime_count=("crime_count", "sum"), clearance_rate=("clearance_rate", "mean"))
        .sort_values(["year", "month"])
    )
    monthly = [
        {
            "label": f"{MONTH_NAMES[int(r['month']) - 1]} {int(r['year'])}",
            "year": int(r["year"]),
            "month": int(r["month"]),
            "crime_count": int(r["crime_count"]),
            "clearance_rate": round(float(r["clearance_rate"]), 1),
        }
        for _, r in monthly_df.iterrows()
    ]

    yearly_df = (
        df.groupby("year", as_index=False)
        .agg(crime_count=("crime_count", "sum"), clearance_rate=("clearance_rate", "mean"))
        .sort_values("year")
    )
    yearly = []
    prev = None
    for _, r in yearly_df.iterrows():
        c = int(r["crime_count"])
        growth = round(((c - prev) / prev) * 100, 1) if prev and prev > 0 else 0.0
        yearly.append({
            "year": int(r["year"]),
            "crime_count": c,
            "clearance_rate": round(float(r["clearance_rate"]), 1),
            "yoy_growth": growth,
        })
        prev = c

    seasonal_df = (
        df.groupby("month", as_index=False)
        .agg(crime_count=("crime_count", "mean"))
        .sort_values("month")
    )
    seasonal_months = [
        {
            "month": int(r["month"]),
            "label": MONTH_NAMES[int(r["month"]) - 1],
            "avg_crime_count": round(float(r["crime_count"]), 1),
        }
        for _, r in seasonal_df.iterrows()
    ]

    cat_year = (
        df.groupby(["year", "category"], as_index=False)["crime_count"]
        .sum()
        .sort_values(["year", "crime_count"], ascending=[True, False])
    )
    category_trends = [
        {
            "year": int(r["year"]),
            "category": str(r["category"]),
            "crime_count": int(r["crime_count"]),
        }
        for _, r in cat_year.iterrows()
    ]

    return {
        "monthly": monthly,
        "yearly": yearly,
        "seasonal_months": seasonal_months,
        "category_trends": category_trends,
    }


def compute_hotspots(df: pd.DataFrame) -> List[Dict[str, Any]]:
    if df.empty:
        return []

    grouped = df.groupby(["state", "city"], as_index=False).agg(
        latitude=("latitude", "mean"),
        longitude=("longitude", "mean"),
        total_crimes=("crime_count", "sum"),
        avg_clearance=("clearance_rate", "mean"),
        records=("id", "count"),
    )

    # Dominant category per city
    cat_dom = (
        df.groupby(["state", "city", "category"], as_index=False)["crime_count"]
        .sum()
        .sort_values("crime_count", ascending=False)
        .drop_duplicates(subset=["state", "city"])
        .set_index(["state", "city"])["category"]
        .to_dict()
    )

    max_crime = float(grouped["total_crimes"].max()) or 1.0
    hotspots: List[Dict[str, Any]] = []
    for _, r in grouped.sort_values("total_crimes", ascending=False).iterrows():
        total = int(r["total_crimes"])
        score = round((total / max_crime) * 100, 1)
        if score >= 75:
            risk_level = "Critical"
        elif score >= 52:
            risk_level = "High"
        elif score >= 30:
            risk_level = "Medium"
        else:
            risk_level = "Low"

        hotspots.append({
            "state": str(r["state"]),
            "city": str(r["city"]),
            "latitude": round(float(r["latitude"]), 5),
            "longitude": round(float(r["longitude"]), 5),
            "total_crimes": total,
            "avg_clearance": round(float(r["avg_clearance"]), 1),
            "records": int(r["records"]),
            "dominant_category": str(cat_dom.get((r["state"], r["city"]), "Theft")),
            "risk_score": score,
            "risk_level": risk_level,
        })
    return hotspots


def compute_categories(df: pd.DataFrame) -> Dict[str, Any]:
    if df.empty:
        return {"categories": [], "states": [], "severities": []}

    total_all = float(df["crime_count"].sum()) or 1.0
    cat_df = (
        df.groupby("category", as_index=False)
        .agg(
            total_crimes=("crime_count", "sum"),
            avg_clearance=("clearance_rate", "mean"),
            incident_rows=("id", "count"),
        )
        .sort_values("total_crimes", ascending=False)
    )
    categories = [
        {
            "category": str(r["category"]),
            "total_crimes": int(r["total_crimes"]),
            "share_pct": round((float(r["total_crimes"]) / total_all) * 100, 1),
            "avg_clearance": round(float(r["avg_clearance"]), 1),
            "incident_rows": int(r["incident_rows"]),
        }
        for _, r in cat_df.iterrows()
    ]

    state_df = (
        df.groupby("state", as_index=False)
        .agg(
            total_crimes=("crime_count", "sum"),
            avg_clearance=("clearance_rate", "mean"),
            cities=("city", "nunique"),
        )
        .sort_values("total_crimes", ascending=False)
    )
    states = [
        {
            "state": str(r["state"]),
            "total_crimes": int(r["total_crimes"]),
            "share_pct": round((float(r["total_crimes"]) / total_all) * 100, 1),
            "avg_clearance": round(float(r["avg_clearance"]), 1),
            "cities": int(r["cities"]),
        }
        for _, r in state_df.iterrows()
    ]

    sev_df = (
        df.groupby("severity", as_index=False)["crime_count"]
        .sum()
        .sort_values("crime_count", ascending=False)
    )
    severities = [
        {
            "severity": str(r["severity"]),
            "total_crimes": int(r["crime_count"]),
            "share_pct": round((float(r["crime_count"]) / total_all) * 100, 1),
        }
        for _, r in sev_df.iterrows()
    ]

    return {"categories": categories, "states": states, "severities": severities}
