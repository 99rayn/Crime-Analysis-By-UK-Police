# Police Recorded Crime: London and Nearby Counties, 2026

Did recorded crime rise in the first half of 2026, what drove it, and what happens after a crime is recorded? This project analyses 1.5 million records from five police forces: the Metropolitan Police (the Met), City of London, Essex, Hertfordshire and Kent.

**Tools:** Python (pandas, Matplotlib) · SQL (SQLite) · Excel · Power BI (DAX)

**Full report:** [Police_Crime_Analysis_Report.docx](report/Police_Crime_Analysis_Report.docx)

![Recorded incidents per day](charts/01_trend.png)

## Key findings

| Finding | Evidence |
|---|---|
| Recorded incidents rose 20% from January to June | 3,701 to 4,443 a day. The rise is 15% to 21% under five different measures |
| Two categories drove two-thirds of the net rise | Anti-social behaviour 38%, violence and sexual offences 30% |
| Hotspots persist | 1% of small areas hold 12% of records. 76% of January's top areas were still top areas in June |
| Few crimes reach court within months | Crimes from January to March: 47% closed with no suspect identified, 8% at the court stage |
| Two in three searches end in no further action | 66% overall, and 74% for ages 10 to 17 where age was recorded |

## Power BI dashboard

Three pages: overview, places and outcomes, and stop and search. A play button runs through the months, and slicers filter every chart by force and crime type.

![Power BI dashboard overview page](powerbi/dashboard_overview.png)

## A data problem that changes the answer

Met criminal damage records fell from 4,330 in April to 221 in May, while the other four forces stayed level. The publisher does not explain it. Using the data as published would understate the rise, at 16% instead of 20%, so this category is left out of the trend.

![Criminal damage records by month](charts/02_criminal_damage_gap.png)

## More results

| What drove the rise | Outcomes by crime type |
|---|---|
| ![Change in records per day by crime type](charts/03_drivers.png) | ![Latest outcome by crime type](charts/05_outcomes.png) |

| Borough rates | Searches by age |
|---|---|
| ![Records per 1,000 residents](charts/04_borough_rates.png) | ![Searches ending in no further action](charts/07_search_age.png) |

## Skills shown

- **Data quality:** found missing, cut-off and repeated records, then tested how much they affect the results
- **SQL:** CTEs, joins and window functions (`LAG`, `RANK`, `ROW_NUMBER`, `FIRST_VALUE`)
- **Statistics:** rates per 1,000 residents, crime-mix adjustment and confidence intervals
- **Excel:** a dashboard with a force selector, driven by live `SUMIFS` formulas
- **Power BI:** star schema with six relationships, 17 DAX measures, a custom dark theme and month-by-month animation

## What's in this repo

| Folder | Contents |
|---|---|
| `report/` | Word report with charts, recommendations and limitations |
| `python/` | `analysis.py`, which creates every table and chart |
| `sql/` | Database builder, queries and a script that checks SQL against Python |
| `excel/` | Interactive workbook and the script that builds it |
| `powerbi/` | Dashboard file, model tables, DAX measures, themes and [build guide](powerbi/BUILD_GUIDE.md) |
| `charts/`, `results/` | Charts and summary tables |
| `data/reference/` | London population estimates, mid-2024 |

## How to run it

1. Go to [data.police.uk/data](https://data.police.uk/data/) and choose January to June 2026.
2. Select the five forces, and include crime, outcomes, and stop and search data.
3. Unzip the monthly folders into `data/raw/`, then run:

```bash
pip install -r requirements.txt
python python/analysis.py
python sql/build_database.py
python sql/run_queries.py
python excel/build_workbook.py
```

Forces sometimes reissue data, so a new download may give slightly different figures.

## Limitations

- Six months of data can't separate a lasting rise from a seasonal one.
- The figures show recorded crime, which depends on reporting and on how each force records it.
- Borough rates use residents, so areas with many visitors look higher.
- The results are associations and don't show causes.

## Sources

- [data.police.uk](https://data.police.uk/data/). Contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
- Office for National Statistics mid-2024 population estimates, taken from [City Population](https://citypopulation.de/en/uk/admin/E12000007__greater_london).

## Author

**Md Najmul Islam**, Data Analyst, London

[GitHub](https://github.com/99rayn) · [Email](mailto:mdnajmul.islam@outlook.com)
