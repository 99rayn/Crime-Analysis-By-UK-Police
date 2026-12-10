# Measures, one at a time

For each block: select **Modeling > New measure**, delete the text in the formula bar, paste one block and press **Enter**. Work from top to bottom, because later measures use earlier ones.

**1. Total Records**

```dax
Total Records =
SUM ( fact_crime[records] )
```

**2. Days in Period**

```dax
Days in Period =
SUM ( dim_month[days] )
```

**3. Trend Records**

```dax
Trend Records =
CALCULATE ( [Total Records], dim_crime_type[use_in_trend] = "Yes" )
```

**4. Trend Records per Day**

```dax
Trend Records per Day =
DIVIDE ( [Trend Records], [Days in Period] )
```

**5. January per Day**

```dax
January per Day =
CALCULATE ( [Trend Records per Day], ALL ( dim_month ), dim_month[month_number] = 1 )
```

**6. June per Day**

```dax
June per Day =
CALCULATE ( [Trend Records per Day], ALL ( dim_month ), dim_month[month_number] = 6 )
```

**7. Change Jan to Jun %**

```dax
Change Jan to Jun % =
DIVIDE ( [June per Day] - [January per Day], [January per Day] )
```

**8. Population**

```dax
Population =
SUM ( dim_district[population_mid2024] )
```

**9. London Trend Records**

```dax
London Trend Records =
CALCULATE ( [Trend Records], KEEPFILTERS ( dim_district[population_mid2024] > 0 ) )
```

**10. Rate per 1000 Residents**

```dax
Rate per 1000 Residents =
DIVIDE ( [London Trend Records], [Population] ) * 1000
```

**11. Crimes Jan to Mar**

```dax
Crimes Jan to Mar =
CALCULATE (
    [Total Records],
    KEEPFILTERS ( dim_month[month_number] <= 3 ),
    KEEPFILTERS ( fact_crime[outcome_group] <> "No outcome published" )
)
```

**12. No Suspect %**

```dax
No Suspect % =
DIVIDE (
    CALCULATE ( [Crimes Jan to Mar], KEEPFILTERS ( fact_crime[outcome_group] = "No suspect identified" ) ),
    [Crimes Jan to Mar]
)
```

**13. Court Stage %**

```dax
Court Stage % =
DIVIDE (
    CALCULATE ( [Crimes Jan to Mar], KEEPFILTERS ( fact_crime[outcome_group] = "Court stage" ) ),
    [Crimes Jan to Mar]
)
```

**14. Total Searches**

```dax
Total Searches =
SUM ( fact_search[searches] )
```

**15. Searches with Outcome**

```dax
Searches with Outcome =
CALCULATE ( [Total Searches], KEEPFILTERS ( fact_search[outcome] <> "Not recorded" ) )
```

**16. No Further Action %**

```dax
No Further Action % =
DIVIDE (
    CALCULATE ( [Total Searches], KEEPFILTERS ( fact_search[outcome] = "A no further action disposal" ) ),
    [Searches with Outcome]
)
```

**17. Arrest %**

```dax
Arrest % =
DIVIDE (
    CALCULATE ( [Total Searches], KEEPFILTERS ( fact_search[outcome] = "Arrest" ) ),
    [Searches with Outcome]
)
```

Trend measures leave out criminal damage, because Metropolitan Police records for it collapse in May. Outcome measures use January to March crimes, so cases have had time to progress.
