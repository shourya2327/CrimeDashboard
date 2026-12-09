# Smart Crime Data Visualization Dashboard (#94)

**AEGIS CrimeViz** — A full-stack Data Analytics + Machine Learning web dashboard built with **HTML5, CSS3, JavaScript, Python FastAPI, Pandas, NumPy, Scikit-learn, Chart.js, Leaflet, and MySQL/SQLite** in a dark **obsidian-black, purple, and electric-violet** command-center theme.

## Key Features
- **Authentication & Role Portal**: Sign In / Register for *Analyst*, *Police*, *Administrator*, and *Citizen* roles with 1-click viva demo credentials.
- **Navigation Bar & Collapsible Menubar**: Top command navbar with global quick search, live ML indicator, alert notifications, user profile dropdown, and a collapsible purple-violet-black sidebar menubar.
- **Crime Analytics Dashboard**: KPI cards, monthly crime trajectory, category distribution, top hotspot cities, and recent records.
- **Deep Trend Explorer**: Monthly, yearly, and seasonal pattern toggles plus state-wise rankings and severity breakdown.
- **Interactive Crime Hotspot Map**: Spatial Leaflet map (with built-in SVG grid fallback) showing city risk scores and dominant offenses.
- **ML Crime Prediction Studio**: Scikit-learn `RandomForestRegressor` (expected crime count) and `RandomForestClassifier` (risk level + 6-month forward forecast + category outlook).
- **CSV Upload & Validation**: Drag-and-drop CSV importer with client-side preview, schema validation, database ingestion, and automatic ML model retraining.
- **Reports & Export**: Paginated filtered records table with CSV, JSON, and printable PDF export.

## Quick Start (Windows / Mac / Linux)

1. Install dependencies (if not already installed):
   ```bash
   pip install -r requirements.txt
   ```
2. Run the application:
   ```bash
   python run.py
   ```
3. Open your browser at:
   `http://127.0.0.1:8000`

### Demo Login Credentials
- **Analyst**: `analyst@smartcrime.in` / `Analyst@123`
- **Administrator**: `admin@smartcrime.in` / `Admin@123`
- **Police**: `officer@smartcrime.in` / `Police@123`
- **Citizen**: `citizen@smartcrime.in` / `Citizen@123`

## Switching to MySQL
By default, the app uses a local SQLite database (`data/smart_crime.db`) so it runs immediately with zero setup. To connect MySQL:
1. Run `backend/schema.sql` in MySQL Workbench / CLI.
2. Copy `.env.example` to `.env` and set `DB_TYPE=mysql` along with your `MYSQL_*` credentials.
