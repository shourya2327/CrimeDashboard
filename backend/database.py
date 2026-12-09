import base64
import hashlib
import hmac
import json
import os
import sqlite3
import tempfile
import threading
import time
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from backend.seed_data import generate_dataset

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_CSV_PATH = os.path.join(BASE_DIR, "data", "ncrb_india_crime_dataset.csv")


def _resolve_sqlite_path() -> str:
    if os.environ.get("VERCEL") or os.environ.get("VERCEL_ENV"):
        return os.path.join(tempfile.gettempdir(), "smart_crime.db")
    data_dir = os.path.join(BASE_DIR, "data")
    try:
        os.makedirs(data_dir, exist_ok=True)
        test_file = os.path.join(data_dir, ".write_test")
        with open(test_file, "w") as fh:
            fh.write("ok")
        os.remove(test_file)
        return os.path.join(data_dir, "smart_crime.db")
    except OSError:
        return os.path.join(tempfile.gettempdir(), "smart_crime.db")


SQLITE_DB_PATH = _resolve_sqlite_path()
SECRET_KEY = os.environ.get("APP_SECRET_KEY", "smart-crime-violet-obsidian-2026-secret")
_DB_INIT_LOCK = threading.Lock()
_DB_INITIALIZED = False


def get_db_mode() -> str:
    return os.environ.get("DB_TYPE", "sqlite").strip().lower()


def hash_password(password: str, salt: Optional[str] = None) -> str:
    if salt is None:
        salt = os.urandom(16).hex()
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return f"{salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        salt, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100_000)
    return hmac.compare_digest(dk.hex(), expected_hex)


def create_token(payload: Dict[str, Any], ttl_seconds: int = 86400) -> str:
    data = dict(payload)
    data["exp"] = int(time.time()) + ttl_seconds
    raw = json.dumps(data, separators=(",", ":"), sort_keys=True).encode("utf-8")
    b64 = base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")
    sig = hmac.new(SECRET_KEY.encode("utf-8"), b64.encode("ascii"), hashlib.sha256).hexdigest()
    return f"{b64}.{sig}"


def decode_token(token: str) -> Optional[Dict[str, Any]]:
    try:
        b64, sig = token.split(".", 1)
        expected_sig = hmac.new(SECRET_KEY.encode("utf-8"), b64.encode("ascii"), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected_sig):
            return None
        padded = b64 + "=" * (-len(b64) % 4)
        data = json.loads(base64.urlsafe_b64decode(padded.encode("ascii")).decode("utf-8"))
        if data.get("exp", 0) < int(time.time()):
            return None
        return data
    except Exception:
        return None


def _get_mysql_connection():
    host = os.environ.get("MYSQL_HOST", "127.0.0.1")
    port = int(os.environ.get("MYSQL_PORT", "3306"))
    user = os.environ.get("MYSQL_USER", "root")
    password = os.environ.get("MYSQL_PASSWORD", "")
    database = os.environ.get("MYSQL_DATABASE", "smart_crime_db")
    try:
        import mysql.connector

        return mysql.connector.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
        )
    except ImportError:
        import pymysql

        return pymysql.connect(
            host=host,
            port=port,
            user=user,
            password=password,
            database=database,
        )


def _raw_connection() -> Tuple[Any, str]:
    mode = get_db_mode()
    if mode == "mysql":
        try:
            return _get_mysql_connection(), "mysql"
        except Exception:
            pass
    os.makedirs(os.path.dirname(SQLITE_DB_PATH), exist_ok=True)
    conn = sqlite3.connect(SQLITE_DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn, "sqlite"


def ensure_db_initialized() -> str:
    global _DB_INITIALIZED
    if _DB_INITIALIZED:
        return get_db_mode()
    with _DB_INIT_LOCK:
        if _DB_INITIALIZED:
            return get_db_mode()
        mode = init_db()
        _DB_INITIALIZED = True
        return mode


def get_connection() -> Tuple[Any, str]:
    ensure_db_initialized()
    return _raw_connection()


def init_db() -> str:
    """Create tables if missing, seed demo users and NCRB-style crime dataset."""
    global _DB_INITIALIZED
    conn, active_mode = _raw_connection()
    cur = conn.cursor()

    if active_mode == "sqlite":
        cur.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'Analyst',
                department TEXT DEFAULT 'Crime Analytics Division',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS crime_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_date TEXT NOT NULL,
                year INTEGER NOT NULL,
                month INTEGER NOT NULL,
                state TEXT NOT NULL,
                city TEXT NOT NULL,
                latitude REAL NOT NULL,
                longitude REAL NOT NULL,
                category TEXT NOT NULL,
                crime_count INTEGER NOT NULL DEFAULT 1,
                severity TEXT NOT NULL DEFAULT 'Medium',
                clearance_rate REAL NOT NULL DEFAULT 60.0,
                status TEXT NOT NULL DEFAULT 'Under Investigation',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE INDEX IF NOT EXISTS idx_state_city ON crime_records (state, city);
            CREATE INDEX IF NOT EXISTS idx_year_month ON crime_records (year, month);
            CREATE INDEX IF NOT EXISTS idx_category ON crime_records (category);

            CREATE TABLE IF NOT EXISTS upload_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                uploaded_by TEXT NOT NULL,
                rows_imported INTEGER NOT NULL DEFAULT 0,
                status TEXT NOT NULL DEFAULT 'Completed',
                uploaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );

            CREATE TABLE IF NOT EXISTS prediction_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                requested_by TEXT NOT NULL,
                state TEXT NOT NULL,
                city TEXT NOT NULL,
                target_year INTEGER NOT NULL,
                target_month INTEGER NOT NULL,
                category TEXT NOT NULL,
                predicted_count REAL NOT NULL,
                risk_level TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            );
            """
        )

    placeholder = "%s" if active_mode == "mysql" else "?"

    # Seed demo accounts if users table is empty
    cur.execute("SELECT COUNT(*) FROM users")
    user_count = cur.fetchone()[0]
    if user_count == 0:
        demo_users = [
            ("Dr. Aarav Sharma", "admin@smartcrime.in", hash_password("Admin@123"), "Administrator", "Central Crime Command"),
            ("Priya Nair", "analyst@smartcrime.in", hash_password("Analyst@123"), "Analyst", "Predictive Intelligence Unit"),
            ("Insp. Vikram Rathore", "officer@smartcrime.in", hash_password("Police@123"), "Police", "Urban Patrol & Response"),
            ("Ananya Verma", "citizen@smartcrime.in", hash_password("Citizen@123"), "Citizen", "Public Safety Portal"),
        ]
        cur.executemany(
            f"INSERT INTO users (full_name, email, password_hash, role, department) VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder})",
            demo_users,
        )

    # Seed crime records from CSV if empty
    cur.execute("SELECT COUNT(*) FROM crime_records")
    record_count = cur.fetchone()[0]
    if record_count == 0:
        if os.path.exists(DATA_CSV_PATH):
            df = pd.read_csv(DATA_CSV_PATH)
        else:
            fallback_csv = os.path.join(tempfile.gettempdir(), "ncrb_india_crime_dataset.csv")
            df = generate_dataset(fallback_csv)
        _bulk_insert_df(cur, df, placeholder)

    conn.commit()
    cur.close()
    conn.close()
    _DB_INITIALIZED = True
    return active_mode


def _bulk_insert_df(cur: Any, df: pd.DataFrame, placeholder: str) -> int:
    cols = [
        "incident_date",
        "year",
        "month",
        "state",
        "city",
        "latitude",
        "longitude",
        "category",
        "crime_count",
        "severity",
        "clearance_rate",
        "status",
    ]
    rows = [
        (
            str(r[0]),
            int(r[1]),
            int(r[2]),
            str(r[3]),
            str(r[4]),
            float(r[5]),
            float(r[6]),
            str(r[7]),
            int(r[8]),
            str(r[9]),
            float(r[10]),
            str(r[11]),
        )
        for r in df[cols].itertuples(index=False, name=None)
    ]
    cur.executemany(
        f"""
        INSERT INTO crime_records
        (incident_date, year, month, state, city, latitude, longitude, category, crime_count, severity, clearance_rate, status)
        VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder})
        """,
        rows,
    )
    return len(rows)


def insert_crime_records(df: pd.DataFrame) -> int:
    conn, mode = get_connection()
    cur = conn.cursor()
    placeholder = "%s" if mode == "mysql" else "?"
    count = _bulk_insert_df(cur, df, placeholder)
    conn.commit()
    cur.close()
    conn.close()
    return count


def load_crime_dataframe(
    state: Optional[str] = None,
    city: Optional[str] = None,
    category: Optional[str] = None,
    year: Optional[int] = None,
    severity: Optional[str] = None,
) -> pd.DataFrame:
    conn, mode = get_connection()
    placeholder = "%s" if mode == "mysql" else "?"
    clauses = ["1=1"]
    params: List[Any] = []

    if state and state.lower() != "all":
        clauses.append(f"state = {placeholder}")
        params.append(state)
    if city and city.lower() != "all":
        clauses.append(f"city = {placeholder}")
        params.append(city)
    if category and category.lower() != "all":
        clauses.append(f"category = {placeholder}")
        params.append(category)
    if year:
        clauses.append(f"year = {placeholder}")
        params.append(int(year))
    if severity and severity.lower() != "all":
        clauses.append(f"severity = {placeholder}")
        params.append(severity)

    query = (
        "SELECT id, incident_date, year, month, state, city, latitude, longitude, "
        "category, crime_count, severity, clearance_rate, status "
        f"FROM crime_records WHERE {' AND '.join(clauses)} "
        "ORDER BY year DESC, month DESC, id DESC"
    )
    cur = conn.cursor()
    cur.execute(query, params)
    rows = cur.fetchall()
    cols = [desc[0] for desc in cur.description]
    cur.close()
    conn.close()
    if not rows:
        return pd.DataFrame(columns=cols)
    return pd.DataFrame([tuple(r) for r in rows], columns=cols)


def get_filter_options() -> Dict[str, Any]:
    df = load_crime_dataframe()
    if df.empty:
        return {"states": [], "cities": [], "cities_by_state": {}, "categories": [], "years": [], "severities": []}
    cities_by_state = (
        df.groupby("state")["city"]
        .unique()
        .apply(lambda arr: sorted(arr.tolist()))
        .to_dict()
    )
    return {
        "states": sorted(df["state"].unique().tolist()),
        "cities": sorted(df["city"].unique().tolist()),
        "cities_by_state": cities_by_state,
        "categories": sorted(df["category"].unique().tolist()),
        "years": sorted([int(y) for y in df["year"].unique().tolist()], reverse=True),
        "severities": ["Low", "Medium", "High", "Critical"],
    }


def get_user_by_email(email: str) -> Optional[Dict[str, Any]]:
    conn, mode = get_connection()
    placeholder = "%s" if mode == "mysql" else "?"
    cur = conn.cursor()
    cur.execute(
        f"SELECT id, full_name, email, password_hash, role, department, created_at FROM users WHERE LOWER(email) = LOWER({placeholder})",
        (email,),
    )
    row = cur.fetchone()
    cur.close()
    conn.close()
    if not row:
        return None
    return {
        "id": row[0],
        "full_name": row[1],
        "email": row[2],
        "password_hash": row[3],
        "role": row[4],
        "department": row[5],
        "created_at": str(row[6]),
    }


def create_user(full_name: str, email: str, password: str, role: str, department: str) -> Dict[str, Any]:
    conn, mode = get_connection()
    placeholder = "%s" if mode == "mysql" else "?"
    pw_hash = hash_password(password)
    cur = conn.cursor()
    cur.execute(
        f"INSERT INTO users (full_name, email, password_hash, role, department) VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder})",
        (full_name, email, pw_hash, role, department),
    )
    conn.commit()
    cur.close()
    conn.close()
    return get_user_by_email(email)  # type: ignore


def log_upload(filename: str, uploaded_by: str, rows_imported: int, status: str = "Completed") -> None:
    conn, mode = get_connection()
    placeholder = "%s" if mode == "mysql" else "?"
    cur = conn.cursor()
    cur.execute(
        f"INSERT INTO upload_logs (filename, uploaded_by, rows_imported, status) VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder})",
        (filename, uploaded_by, rows_imported, status),
    )
    conn.commit()
    cur.close()
    conn.close()


def get_upload_logs(limit: int = 15) -> List[Dict[str, Any]]:
    conn, mode = get_connection()
    placeholder = "%s" if mode == "mysql" else "?"
    cur = conn.cursor()
    cur.execute(
        f"SELECT id, filename, uploaded_by, rows_imported, status, uploaded_at FROM upload_logs ORDER BY id DESC LIMIT {placeholder}",
        (limit,),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {
            "id": r[0],
            "filename": r[1],
            "uploaded_by": r[2],
            "rows_imported": r[3],
            "status": r[4],
            "uploaded_at": str(r[5]),
        }
        for r in rows
    ]


def log_prediction(
    requested_by: str,
    state: str,
    city: str,
    target_year: int,
    target_month: int,
    category: str,
    predicted_count: float,
    risk_level: str,
) -> None:
    conn, mode = get_connection()
    placeholder = "%s" if mode == "mysql" else "?"
    cur = conn.cursor()
    cur.execute(
        f"""
        INSERT INTO prediction_logs
        (requested_by, state, city, target_year, target_month, category, predicted_count, risk_level)
        VALUES ({placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder}, {placeholder})
        """,
        (requested_by, state, city, target_year, target_month, category, predicted_count, risk_level),
    )
    conn.commit()
    cur.close()
    conn.close()


def get_prediction_logs(limit: int = 10) -> List[Dict[str, Any]]:
    conn, mode = get_connection()
    placeholder = "%s" if mode == "mysql" else "?"
    cur = conn.cursor()
    cur.execute(
        f"""
        SELECT id, requested_by, state, city, target_year, target_month, category, predicted_count, risk_level, created_at
        FROM prediction_logs ORDER BY id DESC LIMIT {placeholder}
        """,
        (limit,),
    )
    rows = cur.fetchall()
    cur.close()
    conn.close()
    return [
        {
            "id": r[0],
            "requested_by": r[1],
            "state": r[2],
            "city": r[3],
            "target_year": r[4],
            "target_month": r[5],
            "category": r[6],
            "predicted_count": float(r[7]),
            "risk_level": r[8],
            "created_at": str(r[9]),
        }
        for r in rows
    ]
