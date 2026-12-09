import os
import random
from datetime import date
import pandas as pd

CITY_CATALOG = [
    {"state": "Maharashtra", "city": "Mumbai", "lat": 19.0760, "lon": 72.8777, "base": 145},
    {"state": "Maharashtra", "city": "Pune", "lat": 18.5204, "lon": 73.8567, "base": 96},
    {"state": "Maharashtra", "city": "Nagpur", "lat": 21.1458, "lon": 79.0882, "base": 68},
    {"state": "Delhi", "city": "New Delhi", "lat": 28.6139, "lon": 77.2090, "base": 165},
    {"state": "Uttar Pradesh", "city": "Lucknow", "lat": 26.8467, "lon": 80.9462, "base": 98},
    {"state": "Uttar Pradesh", "city": "Noida", "lat": 28.5355, "lon": 77.3910, "base": 84},
    {"state": "Uttar Pradesh", "city": "Kanpur", "lat": 26.4499, "lon": 80.3319, "base": 79},
    {"state": "Karnataka", "city": "Bengaluru", "lat": 12.9716, "lon": 77.5946, "base": 128},
    {"state": "Karnataka", "city": "Mysuru", "lat": 12.2958, "lon": 76.6394, "base": 44},
    {"state": "Tamil Nadu", "city": "Chennai", "lat": 13.0827, "lon": 80.2707, "base": 102},
    {"state": "Tamil Nadu", "city": "Coimbatore", "lat": 11.0168, "lon": 76.9558, "base": 52},
    {"state": "West Bengal", "city": "Kolkata", "lat": 22.5726, "lon": 88.3639, "base": 112},
    {"state": "Gujarat", "city": "Ahmedabad", "lat": 23.0225, "lon": 72.5714, "base": 88},
    {"state": "Gujarat", "city": "Surat", "lat": 21.1702, "lon": 72.8311, "base": 72},
    {"state": "Rajasthan", "city": "Jaipur", "lat": 26.9124, "lon": 75.7873, "base": 94},
    {"state": "Rajasthan", "city": "Udaipur", "lat": 24.5854, "lon": 73.7125, "base": 42},
    {"state": "Telangana", "city": "Hyderabad", "lat": 17.3850, "lon": 78.4867, "base": 114},
    {"state": "Madhya Pradesh", "city": "Indore", "lat": 22.7196, "lon": 75.8577, "base": 76},
    {"state": "Madhya Pradesh", "city": "Bhopal", "lat": 23.2599, "lon": 77.4126, "base": 64},
    {"state": "Bihar", "city": "Patna", "lat": 25.5941, "lon": 85.1376, "base": 92},
    {"state": "Kerala", "city": "Kochi", "lat": 9.9312, "lon": 76.2673, "base": 58},
]

CATEGORIES = [
    ("Theft", 1.25, "Medium"),
    ("Cyber Crime", 1.15, "High"),
    ("Assault", 0.85, "High"),
    ("Robbery", 0.70, "Critical"),
    ("Burglary", 0.78, "Medium"),
    ("Fraud", 0.92, "High"),
    ("Vehicle Theft", 0.95, "Medium"),
    ("Harassment", 0.62, "High"),
]

STATUSES = ["Solved", "Under Investigation", "Charge Sheet Filed", "Pending"]


def compute_severity(count: int, default_sev: str) -> str:
    if count >= 145:
        return "Critical"
    if count >= 95:
        return "High"
    if count >= 48:
        return "Medium"
    if count < 28:
        return "Low"
    return default_sev


def generate_dataset(csv_path: str) -> pd.DataFrame:
    """Generate a deterministic NCRB-inspired multi-year Indian crime dataset."""
    rng = random.Random(42)
    rows = []

    for year in range(2020, 2026):
        # Cyber crime grows faster year-over-year, traditional theft stays seasonal
        year_factor = 1.0 + (year - 2020) * 0.045
        for month in range(1, 13):
            # Seasonal wave: summer & festive months tend to spike
            seasonal = 1.0 + 0.14 * (
                1 if month in (5, 6, 10, 11, 12) else (-0.08 if month in (2, 7, 8) else 0.02)
            )
            for loc in CITY_CATALOG:
                # Sample 4 to 6 categories per city-month so dataset stays ~6,500 rich rows
                selected_cats = rng.sample(CATEGORIES, k=5)
                for cat_name, cat_weight, base_sev in selected_cats:
                    cyber_boost = 1.0 + (0.12 * (year - 2020)) if cat_name in ("Cyber Crime", "Fraud") else 1.0
                    noise = rng.uniform(0.82, 1.18)
                    expected = loc["base"] * 0.55 * cat_weight * year_factor * seasonal * cyber_boost * noise
                    count = max(8, int(round(expected)))
                    severity = compute_severity(count, base_sev)
                    clearance = round(rng.uniform(44.0, 86.0), 2)
                    status = rng.choices(STATUSES, weights=[0.42, 0.28, 0.20, 0.10])[0]
                    day = rng.randint(1, 28)

                    rows.append({
                        "incident_date": date(year, month, day).isoformat(),
                        "year": year,
                        "month": month,
                        "state": loc["state"],
                        "city": loc["city"],
                        "latitude": round(loc["lat"] + rng.uniform(-0.025, 0.025), 6),
                        "longitude": round(loc["lon"] + rng.uniform(-0.025, 0.025), 6),
                        "category": cat_name,
                        "crime_count": count,
                        "severity": severity,
                        "clearance_rate": clearance,
                        "status": status,
                    })

    df = pd.DataFrame(rows)
    os.makedirs(os.path.dirname(csv_path), exist_ok=True)
    df.to_csv(csv_path, index=False)
    return df
