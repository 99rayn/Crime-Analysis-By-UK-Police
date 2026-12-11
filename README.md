# Police Recorded Crime: London and Nearby Counties, 2026

Did recorded crime rise in the first half of 2026, what drove it, and what happens after a crime is recorded? This project analyses 1.5 million records from five police forces: the Metropolitan Police (the Met), City of London, Essex, Hertfordshire and Kent.

**Tools:** Python (pandas, Matplotlib) · SQL (SQLite) · Excel · Power BI (DAX)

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

Three pages: overview, places and outcomes, and stop and search. Slicers filter every chart by force and crime type. Download [Police_Crime_analysis.pbix](Police_Crime_analysis.pbix) to open it in Power BI Desktop.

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
- **Power BI:** star schema with six relationships, DAX measures and a custom theme

## What's in this repo

| File or folder | Contents |
|---|---|
| `python/analysis.py` | Loads the files, checks data quality and creates every results table |
| `sql/queries.sql` | The same questions in SQL, using CTEs and window functions |
| `police_crime_dashboard.xlsx` | Excel dashboard with a force selector and live formulas |
| `Police_Crime_analysis.pbix` | Power BI dashboard |
| `measures.dax`, `theme.json` | Power BI measures and colour theme |
| `q1_` to `q8_*.csv` | Results for each of the eight questions |
| `key_figures.csv` | Single figures quoted in the findings |
| `charts/` | The charts shown in this README |

## How to run it

1. Go to [data.police.uk/data](https://data.police.uk/data/) and choose January to June 2026.
2. Select the five forces, and include crime, outcomes, and stop and search data.
3. Unzip the monthly folders into `data/raw/`.
4. Save London borough populations as `data/reference/london_population_mid2024.csv`, with the columns `district` and `population_mid2024`.
5. Run:

```bash
pip install pandas numpy matplotlib
python python/analysis.py
```

The results are saved to a `results/` folder. To run `sql/queries.sql`, load the same files into SQLite tables named `street`, `outcomes`, `stop_search`, `calendar` and `population`.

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
