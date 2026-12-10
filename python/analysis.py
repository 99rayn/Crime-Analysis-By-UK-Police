"""Police recorded crime in London and nearby forces, January to June 2026.

Reads the monthly CSV files from data.police.uk, checks their quality, answers
eight questions and saves tables (results/), charts (charts/) and a Power BI
star schema (powerbi/data/).

Run from the project folder:  python python/analysis.py
"""
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW, RES, CHARTS, PBI = ROOT / "data/raw", ROOT / "results", ROOT / "charts", ROOT / "powerbi/data"
for folder in (RES, CHARTS, PBI):
    folder.mkdir(parents=True, exist_ok=True)

DAYS = pd.Series({"2026-01": 31, "2026-02": 28, "2026-03": 31, "2026-04": 30, "2026-05": 31, "2026-06": 30})
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
FORCES = {"metropolitan": "Metropolitan", "city-of-london": "City of London", "essex": "Essex",
          "hertfordshire": "Hertfordshire", "kent": "Kent"}
DAMAGE, ASB = "Criminal damage and arson", "Anti-social behaviour"
OUTCOME_GROUP = {
    "Investigation complete; no suspect identified": "No suspect identified",
    "Unable to prosecute suspect": "Unable to prosecute",
    "Awaiting court outcome": "Court stage", "Court result unavailable": "Court stage",
    "Suspect charged as part of another case": "Court stage",
    "Local resolution": "Out-of-court action", "Offender given a caution": "Out-of-court action",
    "Offender given penalty notice": "Out-of-court action",
    "Offender given a drugs possession warning": "Out-of-court action",
    "Status update unavailable": "Open or not known", "Under investigation": "Open or not known",
}
GROUPS = ["No suspect identified", "Unable to prosecute", "Court stage", "Out-of-court action", "Other closed", "Open or not known"]
facts = {}  # single figures quoted in the report


def save(table, name):
    table.to_csv(RES / f"{name}.csv", index=False)
    return table


# ---------------------------------------------------------------- 1. Load
def load():
    parts = {"street": [], "outcomes": [], "stop-and-search": []}
    pattern = re.compile(r"(\d{4}-\d\d)-(.+)-(street|outcomes|stop-and-search)\.csv$")
    for path in sorted(RAW.rglob("*.csv")):
        match = pattern.match(path.name)
        if match:
            month, force, kind = match.groups()
            frame = pd.read_csv(path, low_memory=False)
            parts[kind].append(frame.assign(month=month, force=FORCES[force]))
    if not parts["street"]:
        raise SystemExit(f"No data found. Put the monthly folders from data.police.uk in {RAW}")
    facts["files"] = sum(len(v) for v in parts.values())
    return [pd.concat(parts[k], ignore_index=True) for k in parts]


street, outcomes, stops = load()
street["district"] = street["LSOA name"].str.replace(r" \d{3}[A-Z]$", "", regex=True)
street["outcome_group"] = street["Last outcome category"].map(OUTCOME_GROUP)
street.loc[street["outcome_group"].isna() & street["Last outcome category"].notna(), "outcome_group"] = "Other closed"
stops["when"] = pd.to_datetime(stops["Date"], utc=True).dt.tz_convert("Europe/London")
stops["no_action"] = stops["Outcome"].eq("A no further action disposal")
stops["arrest"] = stops["Outcome"].eq("Arrest")
facts.update(street_rows=len(street), outcome_rows=len(outcomes), stop_rows=len(stops))

# ---------------------------------------------------------------- 2. Data quality (Question 1)
def repeats(frame, drop):
    return int(frame.drop(columns=drop, errors="ignore").duplicated().sum())


asb_rows = street["Crime type"].eq(ASB)
asb_repeat = street.duplicated(["month", "force", "Longitude", "Latitude", "Location", "LSOA code", "Crime type"]) & asb_rows
met_damage = street[(street["Crime type"] == DAMAGE) & (street["force"] == "Metropolitan")].groupby("month").size()
essex = stops[stops["force"] == "Essex"].groupby("month")["when"].agg(["size", lambda s: s.dt.day.max()])
herts_midnight = stops[stops["force"] == "Hertfordshire"]["when"].dt.hour.eq(0).mean() * 100
normal = met_damage[:"2026-04"].sum() / DAYS[:"2026-04"].sum()
missing = normal * DAYS["2026-05":].sum() - met_damage["2026-05":].sum()
facts.update(met_damage_apr=int(met_damage["2026-04"]), met_damage_may=int(met_damage["2026-05"]),
             met_damage_jun=int(met_damage["2026-06"]), met_damage_missing=int(round(missing, -2)),
             asb_repeat_rows=int(asb_repeat.sum()), asb_repeat_pct=asb_repeat.sum() / asb_rows.sum() * 100)
ids = street[street["Crime ID"].notna()]
quality = [
    ("Met criminal damage falls sharply in May", f"{met_damage['2026-04']:,} in April, {met_damage['2026-05']:,} in May", "Category left out of trends"),
    ("Met stop and search file missing for March", f"{stops[(stops.force == 'Metropolitan') & (stops.month == '2026-03')].shape[0]} rows", "No monthly search trend reported"),
    ("Essex stop and search appears cut off", f"{essex['size'].iloc[0]:,} rows in each month from January to May; last day {int(essex.iloc[:5, 1].min())} to {int(essex.iloc[:5, 1].max())}", "Essex volumes not compared"),
    ("Hertfordshire search times not recorded", f"{herts_midnight:.1f}% timed in the midnight hour", "Left out of time-of-day analysis"),
    ("Anti-social behaviour has no crime ID", f"{int(street['Crime ID'].isna().sum()):,} rows", "Left out of outcome analysis"),
    ("Repeated anti-social behaviour rows", f"{int(asb_repeat.sum()):,} rows ({facts['asb_repeat_pct']:.1f}%)", "Kept; trend also tested without them"),
    ("Crime IDs used more than once", f"{len(ids) - ids['Crime ID'].nunique():,} extra rows", "Counted once in outcome analysis"),
    ("Street rows with no location", f"{int(street['LSOA code'].isna().sum()):,} rows ({street['LSOA code'].isna().mean() * 100:.1f}%)", "Left out of place analysis"),
    ("Searches with no age recorded", f"{int(stops['Age range'].isna().sum()):,} rows ({stops['Age range'].isna().mean() * 100:.1f}%)", "Left out of age analysis"),
]
save(pd.DataFrame(quality, columns=["issue", "evidence", "treatment"]), "q1_data_quality")

# ---------------------------------------------------------------- 3. Trend (Question 2)
def per_day(frame):
    return frame.groupby("month").size().reindex(DAYS.index, fill_value=0) / DAYS


def pct(new, old):
    return (new / old - 1) * 100


core = street[street["Crime type"] != DAMAGE]
daily = per_day(core)
save(pd.DataFrame({"month": DAYS.index, "records": core.groupby("month").size().values, "days": DAYS.values, "per_day": daily.round(1).values}), "q2_trend")
facts.update(trend_jan=daily.iloc[0], trend_jun=daily.iloc[-1], trend_change=pct(daily.iloc[-1], daily.iloc[0]))

tests = []
for label, frame in (("All records as published", street), ("Main measure: without criminal damage", core),
                     ("Also without repeated anti-social behaviour rows", core[~asb_repeat.reindex(core.index)]),
                     ("Also without any anti-social behaviour", core[core["Crime type"] != ASB]),
                     ("Main measure, without the Met", core[core["force"] != "Metropolitan"])):
    d = per_day(frame)
    tests.append((label, d.iloc[0], d.iloc[3], d.iloc[-1], pct(d.iloc[3], d.iloc[0]), pct(d.iloc[-1], d.iloc[0])))
sensitivity = save(pd.DataFrame(tests, columns=["measure", "jan_per_day", "apr_per_day", "jun_per_day", "jan_to_apr_pct", "jan_to_jun_pct"]).round(1), "q2_sensitivity")

# ---------------------------------------------------------------- 4. What drove the rise (Question 3)
by_type = pd.DataFrame({t: per_day(f) for t, f in core.groupby("Crime type")}).T
drivers = pd.DataFrame({"crime_type": by_type.index, "jan_per_day": by_type.iloc[:, 0].values, "jun_per_day": by_type.iloc[:, -1].values})
drivers["change_per_day"] = drivers["jun_per_day"] - drivers["jan_per_day"]
drivers["change_pct"] = pct(drivers["jun_per_day"], drivers["jan_per_day"])
drivers["share_of_net_rise_pct"] = drivers["change_per_day"] / drivers["change_per_day"].sum() * 100
drivers = save(drivers.sort_values("change_per_day", ascending=False).round(1), "q3_drivers")
force_daily = pd.DataFrame({f: per_day(x) for f, x in core.groupby("force")}).T
save(pd.DataFrame({"force": force_daily.index, "jan_per_day": force_daily.iloc[:, 0].values, "jun_per_day": force_daily.iloc[:, -1].values,
                   "change_pct": pct(force_daily.iloc[:, -1], force_daily.iloc[:, 0]).values}).round(1), "q3_force_change")

# ---------------------------------------------------------------- 5. Crime mix by force (Question 4)
mix = pd.crosstab(street["Crime type"], street["force"])
save(mix.reset_index(), "q4_mix_counts")
mix_pct = (mix / mix.sum() * 100).round(1)
save(mix_pct.reset_index(), "q4_mix_percent")

# ---------------------------------------------------------------- 6. Places (Question 5)
population = pd.read_csv(ROOT / "data/reference/london_population_mid2024.csv")
london = core[core["district"].isin(population["district"])].groupby("district").size().rename("records").reset_index()
rates = population.merge(london, on="district")
rates["per_1000"] = rates["records"] / rates["population_mid2024"] * 1000
rates["rank_by_count"] = rates["records"].rank(ascending=False).astype(int)
rates["rank_by_rate"] = rates["per_1000"].rank(ascending=False).astype(int)
rates = save(rates.sort_values("per_1000", ascending=False).round(1), "q5_borough_rates")
facts["london_rate"] = rates["records"].sum() / rates["population_mid2024"].sum() * 1000

located = core[core["LSOA code"].notna()]
area_month = located.groupby(["LSOA code", "month"]).size().unstack(fill_value=0)
area_total = area_month.sum(axis=1).sort_values(ascending=False)
n1, n10 = int(len(area_total) * .01), int(len(area_total) * .10)
top_jan, top_jun = (set(area_month[m].nlargest(n1).index) for m in ("2026-01", "2026-06"))
facts.update(areas=len(area_total), top1_n=n1, top1_share=area_total.head(n1).sum() / area_total.sum() * 100,
             top10_share=area_total.head(n10).sum() / area_total.sum() * 100,
             hotspot_overlap=len(top_jan & top_jun) / n1 * 100,
             hotspot_rank_corr=area_month["2026-01"].corr(area_month["2026-06"], method="spearman"))
names = located.drop_duplicates("LSOA code").set_index("LSOA code")["LSOA name"]
leading = located.groupby("LSOA code")["Crime type"].agg(lambda s: s.value_counts().index[0])
save(pd.DataFrame({"lsoa_code": area_total.index[:20], "lsoa_name": names[area_total.index[:20]].values,
                   "records": area_total.values[:20], "most_common_type": leading[area_total.index[:20]].values}), "q5_hotspots")
theft = located[located["Crime type"] == "Theft from the person"]
facts["westminster_person_theft"] = theft["district"].eq("Westminster").mean() * 100

# ---------------------------------------------------------------- 7. Outcomes (Question 6)
crimes = ids.drop_duplicates("Crime ID")
early = crimes[crimes["month"] <= "2026-03"]
facts["early_crimes"] = len(early)


def outcome_table(frame, by):
    table = pd.crosstab(frame[by], frame["outcome_group"], normalize="index").reindex(columns=GROUPS, fill_value=0) * 100
    table.insert(0, "crimes", frame.groupby(by).size())
    return table


overall = early["outcome_group"].value_counts(normalize=True) * 100
save(overall.reindex(GROUPS).round(1).rename_axis("outcome").reset_index(name="percent"), "q6_outcomes_overall")
by_crime = outcome_table(early, "Crime type").sort_values("No suspect identified", ascending=False)
save(by_crime.round(1).reset_index(), "q6_outcomes_by_crime")

# Force comparison, adjusted so every force has the same crime mix
weights = early["Crime type"].value_counts(normalize=True)
rows = []
for force, frame in early.groupby("force"):
    court = frame["outcome_group"].eq("Court stage")
    nosus = frame["outcome_group"].eq("No suspect identified")
    rows.append((force, len(frame), nosus.mean() * 100, (nosus.groupby(frame["Crime type"]).mean() * weights).sum() * 100,
                 court.mean() * 100, (court.groupby(frame["Crime type"]).mean() * weights).sum() * 100))
save(pd.DataFrame(rows, columns=["force", "crimes", "no_suspect_pct", "no_suspect_adjusted_pct", "court_pct", "court_adjusted_pct"]).round(1), "q6_outcomes_by_force")

# How quickly January crimes led to a charge
charged = outcomes[outcomes["Outcome type"].isin(["Suspect charged", "Suspect charged as part of another case"])].groupby("Crime ID")["month"].min()
january = crimes[crimes["month"] == "2026-01"]
first_charge = january["Crime ID"].map(charged)
cumulative = [(m, int((first_charge <= m).sum()), (first_charge <= m).mean() * 100) for m in DAYS.index]
save(pd.DataFrame(cumulative, columns=["by_end_of", "charged", "percent_of_january_crimes"]).round(2), "q6_charge_speed")
facts["january_crimes"] = len(january)

# ---------------------------------------------------------------- 8. Stop and search (Questions 7 and 8)
known = stops[stops["Outcome"].notna()]


def search_table(frame, by):
    t = frame.groupby(by, observed=True).agg(searches=("no_action", "size"), no_action_pct=("no_action", "mean"), arrest_pct=("arrest", "mean")).reset_index()
    z, n, p = 1.96, t["searches"], t["no_action_pct"]  # Wilson 95% interval
    centre, half = (p + z**2 / (2 * n)) / (1 + z**2 / n), z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    t["no_action_low"], t["no_action_high"] = centre - half, centre + half
    t.iloc[:, 2:] = t.iloc[:, 2:] * 100
    return t.round(1)


facts.update(no_action=known["no_action"].mean() * 100, arrest=known["arrest"].mean() * 100, stops_known=len(known),
             no_action_age_missing=known[known["Age range"].isna()]["no_action"].mean() * 100)
save(search_table(known, "force"), "q7_search_by_force")
reasons = search_table(known, "Object of search")
save(reasons[reasons["searches"] >= 1000].sort_values("searches", ascending=False), "q7_search_by_reason")
save(search_table(known[known["Age range"].isin(["10-17", "18-24", "25-34", "over 34"])], "Age range"), "q8_search_by_age")
timed = known[known["force"].isin(["Metropolitan", "Kent"])]
hours = search_table(timed.assign(hour=timed["when"].dt.hour), "hour")
save(hours, "q8_search_by_hour")
facts["search_15_17"] = timed["when"].dt.hour.between(15, 17).mean() * 100
facts["drug_search"] = stops["Legislation"].str.startswith("Misuse of Drugs", na=False).mean() * 100

save(pd.DataFrame([(k, round(float(v), 2)) for k, v in facts.items()], columns=["measure", "value"]), "key_figures")

# ---------------------------------------------------------------- 9. Charts
NAVY, BLUE, GREY, RED, TEAL, GOLD = "#16324F", "#2A6F97", "#B8C0C8", "#C8553D", "#3C8D7D", "#D9A441"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.edgecolor": "#8A949E", "axes.titleweight": "bold", "axes.titlesize": 12, "axes.titlelocation": "left", "axes.titlepad": 14})


def finish(fig, name):
    for axis in fig.axes:
        if axis.get_ylabel().startswith(("Records", "Searches")):
            axis.yaxis.set_major_formatter("{x:,.0f}")
    fig.tight_layout()
    fig.savefig(CHARTS / f"{name}.png", dpi=200, facecolor="white")
    plt.close(fig)


def hbar(ax, labels, values, fmt, colors):
    bars = ax.barh(labels, values, color=colors)
    ax.invert_yaxis()
    ax.bar_label(bars, [fmt(v) for v in values], padding=4, fontsize=9)
    ax.spines[["left", "bottom"]].set_visible(False)
    ax.tick_params(left=False, bottom=False, labelbottom=False)
    ax.margins(x=.12)


fig, ax = plt.subplots(figsize=(8, 3.8))
ax.plot(MONTHS, daily.values, color=NAVY, marker="o", lw=2.5)
for i, v in enumerate(daily.values):
    ax.annotate(f"{v:,.0f}", (i, v), xytext=(0, 9), textcoords="offset points", ha="center", fontsize=9)
ax.set(ylim=(0, 5200), ylabel="Records per day", title="Recorded incidents per day, excluding criminal damage")
finish(fig, "01_trend")

fig, ax = plt.subplots(figsize=(8, 3.8))
other_damage = street[(street["Crime type"] == DAMAGE) & (street["force"] != "Metropolitan")].groupby("month").size()
ax.plot(MONTHS, met_damage.values, color=RED, marker="o", lw=2.5)
ax.plot(MONTHS, other_damage.values, color="#7C8791", marker="o", lw=2.5)
ax.text(2.0, met_damage.iloc[2] + 230, "Metropolitan Police", color=RED, ha="center")
ax.text(5.0, other_damage.iloc[5] + 230, "Other four forces", color="#5B6670", ha="right")
ax.set(ylim=(0, 5200), ylabel="Records per month", title="Criminal damage and arson records")
finish(fig, "02_criminal_damage_gap")

fig, ax = plt.subplots(figsize=(8, 4.8))
hbar(ax, drivers["crime_type"], drivers["change_per_day"], lambda v: f"{v:+,.0f}", [BLUE if v > 0 else GREY for v in drivers["change_per_day"]])
ax.set_title("Change in records per day, January to June")
finish(fig, "03_drivers")

fig, ax = plt.subplots(figsize=(8, 4.4))
shown = rates.sort_values("per_1000", ascending=False)
shown = shown[shown["district"] != "City of London"].head(11)
hbar(ax, shown["district"], shown["per_1000"], lambda v: f"{v:.0f}", [NAVY if d == "Westminster" else BLUE for d in shown["district"]])
ax.axvline(facts["london_rate"], color=RED, lw=1.5, ls="--")
ax.text(facts["london_rate"] + 1.5, 10.75, f"London average {facts['london_rate']:.0f}", color=RED, fontsize=9, va="top")
ax.set_ylim(11.3, -.6)
ax.set_title("Records per 1,000 residents, highest boroughs")
finish(fig, "04_borough_rates")

fig, ax = plt.subplots(figsize=(8, 5.4))
left, palette = np.zeros(len(by_crime)), [NAVY, BLUE, TEAL, GOLD, "#DDE2E6", GREY]
for group, colour in zip(GROUPS, palette):
    ax.barh(by_crime.index, by_crime[group], left=left, color=colour, label=group, edgecolor="white", lw=.6)
    left += by_crime[group].values
ax.invert_yaxis()
ax.set(xlim=(0, 100), xlabel="Share of crimes recorded January to March (%)", title="Latest outcome by crime type")
ax.legend(ncol=3, loc="upper center", bbox_to_anchor=(.35, -.13), frameon=False, fontsize=9)
finish(fig, "05_outcomes")

fig, ax = plt.subplots(figsize=(8, 3.6))
speed = [c[2] for c in cumulative]
bars = ax.bar(["Jan", "by Feb", "by Mar", "by Apr", "by May", "by Jun"], speed, color=TEAL)
ax.bar_label(bars, [f"{v:.1f}%" for v in speed], padding=3)
ax.set(ylabel="Share with a charge (%)", ylim=(0, max(speed) * 1.2), title="January crimes with a suspect charged, by month")
finish(fig, "06_charge_speed")

ages = pd.read_csv(RES / "q8_search_by_age.csv")
fig, ax = plt.subplots(figsize=(8, 3.4))
hbar(ax, ages["Age range"].str.replace("over 34", "35 and over"), ages["no_action_pct"], lambda v: f"{v:.1f}%", [NAVY, BLUE, BLUE, BLUE])
ax.set_title("Searches ending in no further action, by age")
finish(fig, "07_search_age")

fig, ax = plt.subplots(figsize=(8, 3.6))
ax.bar(hours["hour"], hours["searches"], color=[NAVY if 15 <= h <= 17 else GREY for h in hours["hour"]])
ax.set(xticks=range(0, 24, 3), xticklabels=[f"{h:02d}:00" for h in range(0, 24, 3)], ylabel="Searches", title="Searches by hour, Metropolitan Police and Kent")
finish(fig, "08_search_hour")

# ---------------------------------------------------------------- 10. Power BI star schema
def dimension(values, key, name):
    return pd.DataFrame({key: range(1, len(values) + 1), name: values})


dim_force = dimension(sorted(FORCES.values()), "force_key", "force")
dim_crime = dimension(sorted(street["Crime type"].unique()), "crime_key", "crime_type")
dim_crime["use_in_trend"] = dim_crime["crime_type"].ne(DAMAGE).map({True: "Yes", False: "No"})
dim_district = dimension(sorted(street["district"].fillna("Not recorded").unique()), "district_key", "district")
dim_district = dim_district.merge(population, on="district", how="left").astype({"population_mid2024": "Int64"})
dim_month = pd.DataFrame({"month_start": [f"{m}-01" for m in DAYS.index], "month_name": MONTHS, "month_number": range(1, 7), "days": DAYS.values})
for name, table in (("dim_force", dim_force), ("dim_crime_type", dim_crime), ("dim_district", dim_district), ("dim_month", dim_month)):
    table.to_csv(PBI / f"{name}.csv", index=False)


def keyed(frame):
    frame = frame.merge(dim_force, on="force").drop(columns="force")
    return frame.assign(month_start=frame["month"] + "-01").drop(columns="month")


fact = street.assign(district=street["district"].fillna("Not recorded"), outcome_group=street["outcome_group"].fillna("No outcome published"))
fact = fact.rename(columns={"Crime type": "crime_type"}).groupby(["month", "force", "district", "crime_type", "outcome_group"]).size().rename("records").reset_index()
fact = keyed(fact).merge(dim_crime[["crime_key", "crime_type"]], on="crime_type").merge(dim_district[["district_key", "district"]], on="district")
fact[["month_start", "force_key", "district_key", "crime_key", "outcome_group", "records"]].to_csv(PBI / "fact_crime.csv", index=False)
search = stops.assign(age=stops["Age range"].fillna("Not recorded"), reason=stops["Object of search"].fillna("Not recorded"), outcome=stops["Outcome"].fillna("Not recorded"),
                      hour=stops["when"].dt.hour)
search = keyed(search.groupby(["month", "force", "hour", "age", "reason", "outcome"]).size().rename("searches").reset_index())
search[["month_start", "force_key", "hour", "age", "reason", "outcome", "searches"]].to_csv(PBI / "fact_search.csv", index=False)
assert fact["records"].sum() == len(street) and search["searches"].sum() == len(stops)
print(f"Done: {facts['files']} files, {len(street) + len(outcomes) + len(stops):,} rows")
