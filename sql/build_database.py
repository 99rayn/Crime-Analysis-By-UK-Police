"""Load the raw CSV files into a SQLite database: python sql/build_database.py"""
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DB = ROOT / "police.db"
COLUMNS = {
    "street": {"Crime ID": "crime_id", "Longitude": "longitude", "Latitude": "latitude", "Location": "location",
               "LSOA code": "lsoa_code", "LSOA name": "lsoa_name", "Crime type": "crime_type", "Last outcome category": "last_outcome"},
    "outcomes": {"Crime ID": "crime_id", "Outcome type": "outcome_type"},
    "stop-and-search": {"Date": "searched_at", "Age range": "age_range", "Object of search": "reason", "Legislation": "legislation", "Outcome": "outcome"},
}
DB.unlink(missing_ok=True)
with sqlite3.connect(DB) as con:
    for path in sorted((ROOT / "data/raw").rglob("*.csv")):
        match = re.match(r"(\d{4}-\d\d)-(.+)-(street|outcomes|stop-and-search)\.csv$", path.name)
        if match:
            month, force, kind = match.groups()
            frame = pd.read_csv(path, low_memory=False)[list(COLUMNS[kind])].rename(columns=COLUMNS[kind])
            frame.insert(0, "force", force)
            frame.insert(0, "month", month)
            if kind == "street":
                frame["district"] = frame["lsoa_name"].str.replace(r" \d{3}[A-Z]$", "", regex=True)
            frame.to_sql({"stop-and-search": "stop_search"}.get(kind, kind), con, if_exists="append", index=False)
    pd.DataFrame({"month": ["2026-01", "2026-02", "2026-03", "2026-04", "2026-05", "2026-06"], "days": [31, 28, 31, 30, 31, 30]}).to_sql("calendar", con, index=False)
    pd.read_csv(ROOT / "data/reference/london_population_mid2024.csv").to_sql("population", con, index=False)
    con.execute("CREATE INDEX idx_street_id ON street (crime_id)")
    con.execute("CREATE INDEX idx_street_type ON street (crime_type, month)")
    con.execute("CREATE INDEX idx_outcomes_id ON outcomes (crime_id)")
con.close()
print("Created", DB.name)
