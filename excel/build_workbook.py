"""Build the Excel workbook from the Power BI tables: python excel/build_workbook.py
Every total on the Dashboard and analysis sheets is a live formula on the Data sheet."""
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.formatting.rule import DataBarRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as col
from openpyxl.worksheet.datavalidation import DataValidation

ROOT = Path(__file__).resolve().parents[1]
PBI, RES = ROOT / "powerbi/data", ROOT / "results"
fact = pd.read_csv(PBI / "fact_crime.csv").merge(pd.read_csv(PBI / "dim_force.csv")).merge(pd.read_csv(PBI / "dim_crime_type.csv"))
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"]
fact["month"] = fact["month_start"].str[5:7].astype(int).map(lambda m: MONTHS[m - 1])
data = fact.groupby(["month", "force", "crime_type"], sort=False)["records"].sum().reset_index()
data = data.sort_values(["force", "crime_type", "month"], key=lambda s: s.map(MONTHS.index) if s.name == "month" else s)
types, forces = sorted(data["crime_type"].unique()), sorted(data["force"].unique())

NAVY, BLUE, PALE = "16324F", "2A6F97", "EAF1F5"
thin = Border(bottom=Side(style="thin", color="D5DBE0"))
wb = Workbook()


def put(ws, ref, value, fmt=None, bold=False, color="222222", size=10, fill=None, align=None):
    c = ws[ref]
    c.value, c.font = value, Font(name="Arial", size=size, bold=bold, color=color)
    if fmt: c.number_format = fmt
    if fill: c.fill = PatternFill("solid", fgColor=fill)
    if align: c.alignment = Alignment(horizontal=align, vertical="center", wrap_text=True)
    return c


def header(ws, row, names, start=1):
    for i, n in enumerate(names):
        put(ws, f"{col(start + i)}{row}", n, bold=True, color="FFFFFF", fill=NAVY, align="left" if i == 0 else "center")
    ws.row_dimensions[row].height = 30


def sheet(name, title, note, widths):
    ws = wb.create_sheet(name)
    ws.sheet_view.showGridLines = False
    put(ws, "A1", title, bold=True, size=15, color=NAVY)
    put(ws, "A2", note, color="5B6670")
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[col(i)].width = w
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    return ws


def style(chart, title, w, h):
    chart.title, chart.width, chart.height, chart.roundedCorners, chart.legend = title, w, h, False, None
    chart.title.overlay = False
    chart.x_axis.delete = chart.y_axis.delete = False
    for s in chart.series:
        s.graphicalProperties.solidFill = s.graphicalProperties.line.solidFill = BLUE


wb.remove(wb.active)
# ---------------------------------------------------------------- Dashboard
d = sheet("Dashboard", "Police recorded crime, January to June 2026", "Choose a force in the yellow cell. All figures and charts update.", [30, 13, 13, 13, 13, 13, 13, 13, 14])
put(d, "A4", "Force", bold=True)
put(d, "B4", "All forces", bold=True, color="0000FF", fill="FFF2A8", align="center")
d.merge_cells("B4:C4")
pick = DataValidation(type="list", formula1='"All forces,' + ",".join(forces) + '"', allow_blank=False)
d.add_data_validation(pick); pick.add("B4")
put(d, "D4", '=IF(B4="All forces","*",B4)', color="FFFFFF", size=8)
last = len(data) + 4
M, F, T, N = (f"Data!${c}$5:${c}${last}" for c in "ABCD")
for ref, label in (("A6", "Records"), ("C6", "Records per day, January*"), ("E6", "Records per day, June*"), ("G6", "Change*")):
    put(d, ref, label, color="5B6670")
put(d, "A7", "=H27", "#,##0", True, NAVY, 20, align="left")
put(d, "C7", "=B29", "#,##0", True, NAVY, 20, align="left")
put(d, "E7", "=G29", "#,##0", True, NAVY, 20, align="left")
put(d, "G7", "=G29/B29-1", "+0.0%;-0.0%", True, NAVY, 20, align="left")
put(d, "A8", "* Without criminal damage, because Metropolitan Police records for it collapse in May.", color="5B6670", size=9)
d.row_dimensions[7].height = 30
header(d, 12, ["Crime type"] + MONTHS + ["Total", "Change in daily rate"])
for r, t in enumerate(types, 13):
    put(d, f"A{r}", t)
    for i, m in enumerate(MONTHS):
        c = col(2 + i)
        put(d, f"{c}{r}", f"=SUMIFS({N},{M},{c}$12,{F},$D$4,{T},$A{r})", "#,##0")
    put(d, f"H{r}", f"=SUM(B{r}:G{r})", "#,##0", True)
    put(d, f"I{r}", f'=IF(B{r}=0,"n/a",(G{r}/G$28)/(B{r}/B$28)-1)', "+0.0%;-0.0%", align="right")
    for c in "ABCDEFGHI": d[f"{c}{r}"].border = thin
assert r == 26
put(d, "A27", "Total", bold=True)
put(d, "A28", "Days in month")
put(d, "A29", "Records per day*", bold=True)
for i, n in enumerate((31, 28, 31, 30, 31, 30)):
    c = col(2 + i)
    put(d, f"{c}27", f"=SUM({c}13:{c}26)", "#,##0", True)
    put(d, f"{c}28", n, "0", color="0000FF")
    put(d, f"{c}29", f'=({c}27-SUMIFS({c}13:{c}26,$A13:$A26,"Criminal damage and arson"))/{c}28', "#,##0.0", True)
put(d, "H27", "=SUM(B27:G27)", "#,##0", True)
d.conditional_formatting.add("H13:H26", DataBarRule("num", 0, "max", color="9CC3D9"))
line = LineChart(); line.add_data(Reference(d, min_col=2, max_col=7, min_row=29), from_rows=True, titles_from_data=False)
line.set_categories(Reference(d, min_col=2, max_col=7, min_row=12)); style(line, "Records per day*", 15.5, 7.5)
line.series[0].graphicalProperties.line.width = 28000; line.series[0].smooth = False; line.y_axis.scaling.min = 0; line.y_axis.number_format = "#,##0"
d.add_chart(line, "A32")
bar = BarChart(); bar.type = "bar"; bar.add_data(Reference(d, min_col=8, min_row=13, max_row=26), titles_from_data=False)
bar.set_categories(Reference(d, min_col=1, min_row=13, max_row=26)); style(bar, "Records by crime type", 16, 11)
bar.x_axis.scaling.orientation = "maxMin"; bar.gapWidth = 45; bar.x_axis.tickLblSkip = 1; bar.y_axis.number_format = "#,##0"
d.add_chart(bar, "F32")

d.page_setup.fitToHeight = 1

# ---------------------------------------------------------------- Forces
f = sheet("Force comparison", "Crime mix by force", "Share of each force's records, calculated from the Data sheet.", [30] + [16] * 5)
header(f, 4, ["Crime type"] + forces)
for r, t in enumerate(types, 5):
    put(f, f"A{r}", t).border = thin
    for i in range(len(forces)):
        c = col(2 + i)
        put(f, f"{c}{r}", f"=SUMIFS({N},{F},{c}$4,{T},$A{r})/{c}$19", "0.0%").border = thin
put(f, "A19", "Total records", bold=True)
for i in range(len(forces)):
    put(f, f"{col(2 + i)}19", f"=SUMIFS({N},{F},{col(2 + i)}$4)", "#,##0", True)

# ---------------------------------------------------------------- Boroughs
b = sheet("London boroughs", "London boroughs: counts and rates", "Records exclude criminal damage. Rates use residents only, so areas with many visitors look higher.", [28, 16, 14, 18, 15, 15])
header(b, 4, ["Borough", "Population mid-2024", "Records", "Per 1,000 residents", "Rank by count", "Rank by rate"])
rates = pd.read_csv(RES / "q5_borough_rates.csv")
for r, x in enumerate(rates.itertuples(), 5):
    put(b, f"A{r}", x.district); put(b, f"B{r}", x.population_mid2024, "#,##0", color="0000FF"); put(b, f"C{r}", x.records, "#,##0", color="0000FF")
    put(b, f"D{r}", f"=C{r}/B{r}*1000", "0.0", True); put(b, f"E{r}", f"=RANK(C{r},C$5:C$37)", "0"); put(b, f"F{r}", f"=RANK(D{r},D$5:D$37)", "0")
    for c in "ABCDEF": b[f"{c}{r}"].border = thin
put(b, "A38", "London", bold=True); put(b, "B38", "=SUM(B5:B37)", "#,##0", True); put(b, "C38", "=SUM(C5:C37)", "#,##0", True); put(b, "D38", "=C38/B38*1000", "0.0", True)
put(b, "A40", "Population: ONS mid-2024 estimates, taken from citypopulation.de", color="5B6670", size=9)


# ---------------------------------------------------------------- Results from Python
def static(name, title, note, file, names, widths, pct_from):
    ws = sheet(name, title, note, widths); header(ws, 4, names)
    t = pd.read_csv(RES / file)
    for r, row in enumerate(t.itertuples(index=False), 5):
        for i, v in enumerate(row):
            is_pct = pct_from is not None and i >= pct_from
            c = put(ws, f"{col(i + 1)}{r}", v / 100 if is_pct else v, "0.0%" if is_pct else "#,##0")
            c.border = thin
            if isinstance(v, str): c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.freeze_panes = "B5"


static("Outcomes", "Latest outcome by crime type", "Crimes recorded January to March, each counted once. Values calculated in python/analysis.py.", "q6_outcomes_by_crime.csv",
       ["Crime type", "Crimes", "No suspect identified", "Unable to prosecute", "Court stage", "Out-of-court action", "Other closed", "Open or not known"], [30] + [14] * 7, 2)
static("Stop and search", "Search results by age", "Searches with age and result recorded. Low and high give a 95% confidence interval. Values calculated in python/analysis.py.", "q8_search_by_age.csv",
       ["Age", "Searches", "No further action", "Arrest", "No action: low", "No action: high"], [18] + [16] * 5, 2)
static("Data quality", "Data quality checks", "What was found and how the analysis handled it.", "q1_data_quality.csv", ["Issue", "Evidence", "How it was handled"], [44, 52, 40], None)

# ---------------------------------------------------------------- Data
x = sheet("Data", "Monthly records by force and crime type", "Source: data.police.uk, Open Government Licence v3.0", [10, 18, 32, 12])
header(x, 4, ["Month", "Force", "Crime type", "Records"])
for r, row in enumerate(data.itertuples(index=False), 5):
    for i, v in enumerate(row):
        put(x, f"{col(i + 1)}{r}", v, "#,##0" if i == 3 else None)
x.auto_filter.ref, x.freeze_panes = f"A4:D{last}", "A5"
wb.save(ROOT / "excel/police_crime_dashboard.xlsx")
print("Saved excel/police_crime_dashboard.xlsx")
