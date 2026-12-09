import io
import os
from contextlib import asynccontextmanager
from datetime import date
from typing import Optional

import pandas as pd
from fastapi import Depends, FastAPI, File, Header, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from backend.analytics import (
    compute_categories,
    compute_hotspots,
    compute_summary,
    compute_trends,
)
from backend.database import (
    create_token,
    create_user,
    decode_token,
    get_filter_options,
    get_prediction_logs,
    get_upload_logs,
    get_user_by_email,
    init_db,
    insert_crime_records,
    load_crime_dataframe,
    log_prediction,
    log_upload,
    verify_password,
)
from backend.ml_model import ml_service
from backend.seed_data import CITY_CATALOG, compute_severity

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FRONTEND_DIR = os.path.join(BASE_DIR, "frontend")

CITY_COORDS = {c["city"].lower(): (c["lat"], c["lon"], c["state"]) for c in CITY_CATALOG}
EXTRA_CITY_COORDS = {
    "chandigarh": (30.7333, 76.7794),
    "ludhiana": (30.9010, 75.8573),
    "amritsar": (31.6340, 74.8723),
    "varanasi": (25.3176, 82.9739),
    "agra": (27.1767, 78.0081),
    "ranchi": (23.3441, 85.3096),
    "guwahati": (26.1445, 91.7362),
    "bhubaneswar": (20.2961, 85.8245),
    "visakhapatnam": (17.6868, 83.2185),
    "vadodara": (22.3072, 73.1812),
    "rajkot": (22.3039, 70.8022),
    "jodhpur": (26.2389, 73.0243),
    "thiruvananthapuram": (8.5241, 76.9366),
    "gwalior": (26.2183, 78.1828),
    "jabalpur": (23.1815, 79.9864),
    "dehradun": (30.3165, 78.0322),
    "shimla": (31.1048, 77.1734),
    "srinagar": (34.0837, 74.7973),
    "raipur": (21.2514, 81.6296),
    "ujjain": (23.1765, 75.7885),
}
STATE_COORDS = {
    "maharashtra": (19.7515, 75.7139),
    "delhi": (28.6139, 77.2090),
    "uttar pradesh": (26.8467, 80.9462),
    "karnataka": (15.3173, 75.7139),
    "tamil nadu": (11.1271, 78.6569),
    "west bengal": (22.9868, 87.8550),
    "gujarat": (22.2587, 71.1924),
    "rajasthan": (27.0238, 74.2179),
    "telangana": (18.1124, 79.0193),
    "madhya pradesh": (22.9734, 78.6569),
    "bihar": (25.0961, 85.3131),
    "kerala": (10.8505, 76.2711),
    "punjab": (31.1471, 75.3412),
    "haryana": (29.0588, 76.0856),
    "assam": (26.2006, 92.9376),
    "odisha": (20.9517, 85.0985),
    "jharkhand": (23.6102, 85.2799),
    "chhattisgarh": (21.2787, 81.8661),
    "uttarakhand": (30.0668, 79.0193),
    "andhra pradesh": (15.9129, 79.7400),
}
ACTIVE_DB_MODE = "sqlite"


def resolve_coordinates(state: str, city: str, lat: Optional[float], lon: Optional[float]):
    if lat is not None and lon is not None:
        return round(float(lat), 6), round(float(lon), 6)
    c_key = city.strip().lower()
    if c_key in CITY_COORDS:
        return CITY_COORDS[c_key][0], CITY_COORDS[c_key][1]
    if c_key in EXTRA_CITY_COORDS:
        return EXTRA_CITY_COORDS[c_key]
    s_key = state.strip().lower()
    if s_key in STATE_COORDS:
        return STATE_COORDS[s_key]
    return 22.9734, 78.6569


@asynccontextmanager
async def lifespan(app: FastAPI):
    global ACTIVE_DB_MODE
    ACTIVE_DB_MODE = init_db()
    df = load_crime_dataframe()
    ml_service.train(df)
    yield


app = FastAPI(
    title="Smart Crime Data Visualization Dashboard API",
    version="1.0.0",
    description="NCRB-inspired Crime Analytics, Hotspot Mapping, and Scikit-learn Prediction Backend",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginRequest(BaseModel):
    email: str
    password: str
    role: Optional[str] = None


class RegisterRequest(BaseModel):
    full_name: str = Field(..., min_length=2, max_length=120)
    email: str = Field(..., min_length=5, max_length=160)
    password: str = Field(..., min_length=6, max_length=128)
    role: str = Field(default="Analyst")
    department: str = Field(default="Crime Analytics Division")


class PredictionRequest(BaseModel):
    state: str
    city: str
    year: int = Field(..., ge=2020, le=2035)
    month: int = Field(..., ge=1, le=12)
    category: str


class CrimeEntryRequest(BaseModel):
    state: str = Field(..., min_length=2, max_length=100)
    city: str = Field(..., min_length=2, max_length=100)
    category: str = Field(..., min_length=2, max_length=80)
    crime_count: int = Field(..., ge=1, le=100000)
    incident_date: Optional[str] = None
    latitude: Optional[float] = Field(default=None, ge=-90.0, le=90.0)
    longitude: Optional[float] = Field(default=None, ge=-180.0, le=180.0)
    severity: Optional[str] = None
    clearance_rate: float = Field(default=62.5, ge=0.0, le=100.0)
    status: str = Field(default="Under Investigation", max_length=60)


def get_optional_user(authorization: Optional[str] = Header(default=None)):
    if not authorization or not authorization.startswith("Bearer "):
        return None
    token = authorization.split(" ", 1)[1].strip()
    return decode_token(token)


@app.get("/api/health")
def health_check():
    df = load_crime_dataframe()
    return {
        "status": "ok",
        "db_mode": ACTIVE_DB_MODE,
        "total_rows": len(df),
        "ml_metrics": ml_service.metrics,
    }


@app.post("/api/auth/login")
def login(payload: LoginRequest):
    user = get_user_by_email(payload.email.strip())
    if not user or not verify_password(payload.password, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Invalid email or password.")

    token_data = {
        "id": user["id"],
        "email": user["email"],
        "full_name": user["full_name"],
        "role": user["role"],
        "department": user["department"],
    }
    token = create_token(token_data)
    return {"token": token, "user": token_data}


@app.post("/api/auth/register")
def register(payload: RegisterRequest):
    allowed_roles = {"Citizen", "Police", "Analyst", "Administrator"}
    role = payload.role if payload.role in allowed_roles else "Analyst"
    existing = get_user_by_email(payload.email.strip())
    if existing:
        raise HTTPException(status_code=409, detail="An account with this email already exists.")

    user = create_user(
        full_name=payload.full_name.strip(),
        email=payload.email.strip().lower(),
        password=payload.password,
        role=role,
        department=payload.department.strip() or "Crime Analytics Division",
    )
    token_data = {
        "id": user["id"],
        "email": user["email"],
        "full_name": user["full_name"],
        "role": user["role"],
        "department": user["department"],
    }
    token = create_token(token_data)
    return {"token": token, "user": token_data}


@app.get("/api/auth/me")
def current_user(user=Depends(get_optional_user)):
    if not user:
        raise HTTPException(status_code=401, detail="Authentication required.")
    return {"user": user}


@app.get("/api/filters")
def filters():
    return get_filter_options()


@app.get("/api/dashboard")
def dashboard_overview(
    state: Optional[str] = Query(default=None),
    city: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    year: Optional[int] = Query(default=None),
    severity: Optional[str] = Query(default=None),
):
    df = load_crime_dataframe(state=state, city=city, category=category, year=year, severity=severity)
    summary = compute_summary(df)
    trends = compute_trends(df)
    hotspots = compute_hotspots(df)
    categories = compute_categories(df)
    recent = df.head(12).to_dict(orient="records") if not df.empty else []

    return {
        "summary": summary,
        "trends": trends,
        "hotspots": hotspots,
        "categories": categories,
        "recent_records": recent,
        "ml_metrics": ml_service.metrics,
    }


@app.get("/api/analytics")
def analytics_data(
    state: Optional[str] = Query(default=None),
    city: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    year: Optional[int] = Query(default=None),
    severity: Optional[str] = Query(default=None),
):
    df = load_crime_dataframe(state=state, city=city, category=category, year=year, severity=severity)
    return {
        "summary": compute_summary(df),
        "trends": compute_trends(df),
        "categories": compute_categories(df),
        "hotspots": compute_hotspots(df),
    }


@app.get("/api/map/config")
def map_config():
    return {
        "google_maps_api_key": os.environ.get("GOOGLE_MAPS_API_KEY", "").strip(),
    }


@app.get("/api/hotspots")
def hotspots_data(
    state: Optional[str] = Query(default=None),
    city: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    year: Optional[int] = Query(default=None),
    severity: Optional[str] = Query(default=None),
):
    df = load_crime_dataframe(state=state, city=city, category=category, year=year, severity=severity)
    return {
        "hotspots": compute_hotspots(df),
        "summary": compute_summary(df),
    }


@app.get("/api/records")
def crime_records(
    state: Optional[str] = Query(default=None),
    city: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    year: Optional[int] = Query(default=None),
    severity: Optional[str] = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=5, le=100),
):
    df = load_crime_dataframe(state=state, city=city, category=category, year=year, severity=severity)
    total = len(df)
    start = (page - 1) * page_size
    end = start + page_size
    items = df.iloc[start:end].to_dict(orient="records") if not df.empty else []
    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": items,
    }


@app.post("/api/records")
def create_crime_record(payload: CrimeEntryRequest):
    state_clean = payload.state.strip().title()
    city_clean = payload.city.strip().title()
    category_clean = payload.category.strip()

    try:
        parsed_date = date.fromisoformat(payload.incident_date) if payload.incident_date else date.today()
    except ValueError:
        raise HTTPException(status_code=400, detail="incident_date must be in YYYY-MM-DD format.")

    lat, lon = resolve_coordinates(state_clean, city_clean, payload.latitude, payload.longitude)
    allowed_sev = {"Low", "Medium", "High", "Critical"}
    sev_clean = (
        payload.severity.strip().title()
        if payload.severity and payload.severity.strip().title() in allowed_sev
        else compute_severity(payload.crime_count, "Medium")
    )

    new_row = {
        "incident_date": parsed_date.isoformat(),
        "year": parsed_date.year,
        "month": parsed_date.month,
        "state": state_clean,
        "city": city_clean,
        "latitude": lat,
        "longitude": lon,
        "category": category_clean,
        "crime_count": int(payload.crime_count),
        "severity": sev_clean,
        "clearance_rate": round(float(payload.clearance_rate), 2),
        "status": payload.status.strip() or "Under Investigation",
    }

    insert_crime_records(pd.DataFrame([new_row]))
    full_df = load_crime_dataframe()
    metrics = ml_service.train(full_df)

    return {
        "message": f"Added {payload.crime_count} {category_clean} cases for {city_clean}, {state_clean}.",
        "record": new_row,
        "ml_metrics": metrics,
    }


@app.post("/api/predict")
def predict_crime(payload: PredictionRequest, user=Depends(get_optional_user)):
    df = load_crime_dataframe()
    result = ml_service.predict(
        df_history=df,
        state=payload.state,
        city=payload.city,
        year=payload.year,
        month=payload.month,
        category=payload.category,
    )
    requester = user["email"] if user else "guest@smartcrime.in"
    log_prediction(
        requested_by=requester,
        state=payload.state,
        city=payload.city,
        target_year=payload.year,
        target_month=payload.month,
        category=payload.category,
        predicted_count=result["predicted_count"],
        risk_level=result["risk_level"],
    )
    return result


@app.get("/api/predict/history")
def prediction_history():
    return {"logs": get_prediction_logs(limit=12), "metrics": ml_service.metrics}


@app.get("/api/upload/logs")
def upload_history():
    return {"logs": get_upload_logs(limit=15)}


@app.get("/api/upload/template")
def download_csv_template():
    sample = (
        "incident_date,year,month,state,city,latitude,longitude,category,crime_count,severity,clearance_rate,status\n"
        "2025-05-14,2025,5,Maharashtra,Mumbai,19.0760,72.8777,Cyber Crime,132,High,64.5,Under Investigation\n"
        "2025-06-21,2025,6,Delhi,New Delhi,28.6139,77.2090,Theft,158,Critical,58.2,Charge Sheet Filed\n"
        "2025-07-08,2025,7,Karnataka,Bengaluru,12.9716,77.5946,Fraud,94,Medium,71.0,Solved\n"
    )
    return StreamingResponse(
        io.BytesIO(sample.encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=crime_upload_template.csv"},
    )


@app.post("/api/upload")
async def upload_csv(file: UploadFile = File(...), user=Depends(get_optional_user)):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a valid .csv file.")

    raw_bytes = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(raw_bytes))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Failed to parse CSV: {exc}")

    if df.empty:
        raise HTTPException(status_code=400, detail="Uploaded CSV file has no rows.")

    df.columns = [c.strip().lower() for c in df.columns]
    required = {"state", "city", "category", "crime_count"}
    missing = required - set(df.columns)
    if missing:
        raise HTTPException(
            status_code=400,
            detail=f"Missing required CSV columns: {', '.join(sorted(missing))}",
        )

    # Normalize optional columns cleanly
    df = df.dropna(subset=["state", "city", "category", "crime_count"]).copy()
    df["crime_count"] = pd.to_numeric(df["crime_count"], errors="coerce").fillna(1).astype(int).clip(lower=1)

    if "year" not in df.columns:
        if "incident_date" in df.columns:
            parsed_dates = pd.to_datetime(df["incident_date"], errors="coerce")
            df["year"] = parsed_dates.dt.year.fillna(2025).astype(int)
            df["month"] = parsed_dates.dt.month.fillna(1).astype(int)
        else:
            df["year"] = 2025
            df["month"] = 1
    else:
        df["year"] = pd.to_numeric(df["year"], errors="coerce").fillna(2025).astype(int)

    if "month" not in df.columns:
        df["month"] = 1
    else:
        df["month"] = pd.to_numeric(df["month"], errors="coerce").fillna(1).astype(int).clip(1, 12)

    if "incident_date" not in df.columns:
        df["incident_date"] = df.apply(
            lambda r: f"{int(r['year']):04d}-{int(r['month']):02d}-15", axis=1
        )
    else:
        df["incident_date"] = df["incident_date"].fillna("2025-01-15").astype(str)

    if "latitude" not in df.columns or "longitude" not in df.columns:
        lats, lons = [], []
        for _, r in df.iterrows():
            c_key = str(r["city"]).strip().lower()
            lat, lon, _ = CITY_COORDS.get(c_key, (22.9734, 78.6569, ""))
            lats.append(lat)
            lons.append(lon)
        df["latitude"] = lats
        df["longitude"] = lons
    else:
        df["latitude"] = pd.to_numeric(df["latitude"], errors="coerce").fillna(22.9734)
        df["longitude"] = pd.to_numeric(df["longitude"], errors="coerce").fillna(78.6569)

    if "severity" not in df.columns:
        df["severity"] = df["crime_count"].apply(lambda c: compute_severity(int(c), "Medium"))
    else:
        df["severity"] = df["severity"].fillna("Medium").astype(str)

    if "clearance_rate" not in df.columns:
        df["clearance_rate"] = 62.5
    else:
        df["clearance_rate"] = pd.to_numeric(df["clearance_rate"], errors="coerce").fillna(62.5)

    if "status" not in df.columns:
        df["status"] = "Under Investigation"
    else:
        df["status"] = df["status"].fillna("Under Investigation").astype(str)

    inserted = insert_crime_records(df)
    uploader = user["email"] if user else "guest@smartcrime.in"
    log_upload(file.filename, uploader, inserted, "Completed")

    # Retrain ML model with newly added records
    full_df = load_crime_dataframe()
    metrics = ml_service.train(full_df)

    return {
        "message": f"Successfully imported {inserted} crime records and retrained ML models.",
        "rows_imported": inserted,
        "ml_metrics": metrics,
    }


@app.get("/api/reports/export")
def export_report(
    format: str = Query(default="csv"),
    state: Optional[str] = Query(default=None),
    city: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    year: Optional[int] = Query(default=None),
    severity: Optional[str] = Query(default=None),
):
    df = load_crime_dataframe(state=state, city=city, category=category, year=year, severity=severity)
    if format.lower() == "json":
        return JSONResponse(
            content={
                "summary": compute_summary(df),
                "hotspots": compute_hotspots(df),
                "records": df.head(500).to_dict(orient="records"),
            }
        )

    csv_buf = io.StringIO()
    df.to_csv(csv_buf, index=False)
    return StreamingResponse(
        io.BytesIO(csv_buf.getvalue().encode("utf-8")),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=smart_crime_report.csv"},
    )


if os.path.isdir(os.path.join(FRONTEND_DIR, "css")):
    app.mount("/css", StaticFiles(directory=os.path.join(FRONTEND_DIR, "css")), name="css")
if os.path.isdir(os.path.join(FRONTEND_DIR, "js")):
    app.mount("/js", StaticFiles(directory=os.path.join(FRONTEND_DIR, "js")), name="js")


@app.get("/")
def serve_index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))
