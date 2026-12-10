"""Run every query, print the results and check them against the Python tables:
python sql/run_queries.py"""
import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
text = (ROOT / "sql/queries.sql").read_text(encoding="utf-8") + "\n"
blocks = re.findall(r"-- (Q\d\w?)\. ([^\n]+)\n(.*?;)\n", text, flags=re.S)
con = sqlite3.connect(ROOT / "police.db")
out = {}
for name, title, query in blocks:
    out[name] = pd.read_sql(query, con)
    print(f"\n{name}. {title}\n{out[name].to_string(index=False)}")
con.close()


def check(name, key, column, file, file_key, file_column):
    mine = out[name].set_index(key)[column]
    other = pd.read_csv(RES / file).set_index(file_key)[file_column]
    if key == "force":
        mine.index = mine.index.str.replace("-", " ").str.title().str.replace(" Of ", " of ")
    gap = (mine - other.reindex(mine.index)).abs().max()
    assert mine.index.isin(other.index).all() and gap <= 0.11, f"{name} {column} differs by {gap}"
    print(f"  {name} {column}: matches {file}")


print("\nChecking SQL against Python")
check("Q2", "month", "per_day", "q2_trend.csv", "month", "per_day")
check("Q3", "crime_type", "change_per_day", "q3_drivers.csv", "crime_type", "change_per_day")
check("Q5", "district", "per_1000", "q5_borough_rates.csv", "district", "per_1000")
check("Q6", "crime_type", "no_suspect_pct", "q6_outcomes_by_crime.csv", "Crime type", "No suspect identified")
check("Q6", "crime_type", "court_stage_pct", "q6_outcomes_by_crime.csv", "Crime type", "Court stage")
check("Q6b", "by_end_of", "charged", "q6_charge_speed.csv", "by_end_of", "charged")
check("Q7", "force", "no_action_pct", "q7_search_by_force.csv", "force", "no_action_pct")
