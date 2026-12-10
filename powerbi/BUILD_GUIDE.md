# Build the Power BI dashboard

The data model, measures and theme are ready. Follow these steps in Power BI Desktop to create the `.pbix` file.

## 1. Load the data

1. Select **Home > Get data > Text/CSV**.
2. Load all six files from `powerbi/data`, one at a time.
3. In `dim_month`, check that `month_start` is a Date. Do the same in both fact tables.

## 2. Create the relationships

In **Model view**, delete any relationships Power BI guessed, then create these. Each one is many-to-one with a single filter direction, from the dimension to the fact table.

| Fact table column | Dimension column |
|---|---|
| `fact_crime[month_start]` | `dim_month[month_start]` |
| `fact_crime[force_key]` | `dim_force[force_key]` |
| `fact_crime[crime_key]` | `dim_crime_type[crime_key]` |
| `fact_crime[district_key]` | `dim_district[district_key]` |
| `fact_search[month_start]` | `dim_month[month_start]` |
| `fact_search[force_key]` | `dim_force[force_key]` |

Then select `dim_month[month_name]` and choose **Column tools > Sort by column > month_number**.

## 3. Add the measures and theme

**Quick way: all measures at once**

1. Open **DAX query view**, the last icon on the left side of Power BI Desktop.
2. Delete any text in the query, then paste everything from `measures_paste_once.dax`.
3. Select **Run** and compare the results with the totals in step 5.
4. Select **Update model with changes** to add all 17 measures.

**Other way: one at a time**

Follow `MEASURES.md`. Each measure needs its own **New measure**. Pasting two into one formula bar gives a "syntax is incorrect" error.

**Then:**

1. Format the measures ending in `%` as percentages.
2. Select **View > Themes > Browse for themes** and choose `theme_dark.json`, or `theme.json` for a light version.

## 4. Build three pages

**Page 1: Overview**

| Visual | Fields |
|---|---|
| Cards | `Total Records`, `Trend Records per Day`, `Change Jan to Jun %` |
| Line chart | X: `month_name`, Y: `Trend Records per Day` |
| Bar chart | Y: `crime_type`, X: `Total Records` |
| Slicer | `force` |

**Page 2: Places and outcomes**

| Visual | Fields |
|---|---|
| Bar chart | Y: `district`, X: `Rate per 1000 Residents`. Filter to the top 15 |
| 100% stacked bar chart | Y: `crime_type`, X: `Crimes Jan to Mar`, Legend: `outcome_group` |
| Slicers | `force`, `crime_type` |

**Page 3: Stop and search**

| Visual | Fields |
|---|---|
| Cards | `Total Searches`, `No Further Action %`, `Arrest %` |
| Bar chart | Y: `age`, X: `No Further Action %` |
| Column chart | X: `hour`, Y: `Total Searches`. Filter `force` to Metropolitan and Kent |
| Slicer | `force` |

## 5. Check the totals

With no filters selected, you should see:

| Measure | Value |
|---|---|
| `Total Records` | 775,948 |
| `January per Day` | 3,700.8 |
| `June per Day` | 4,442.6 |
| `Change Jan to Jun %` | 20.0% |
| `Rate per 1000 Residents` | 58.6 |
| `No Suspect %` | 46.3% |
| `Court Stage %` | 8.1% |
| `Total Searches` | 80,615 |
| `No Further Action %` | 65.7% |
| `Arrest %` | 17.8% |

`No Suspect %` can differ slightly from the report, because a few crime IDs appear twice in these tables.

Save the file as `powerbi/police_crime_dashboard.pbix` and add a screenshot to the README.
