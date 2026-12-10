-- Police recorded crime in London and nearby forces, January to June 2026
-- Written for SQLite 3.25 or later. Build the database first: python sql/build_database.py

-- Q1. Data quality: where does Metropolitan Police criminal damage break?
SELECT month,
       SUM(force = 'metropolitan')  AS met_records,
       SUM(force <> 'metropolitan') AS other_forces
FROM street
WHERE crime_type = 'Criminal damage and arson'
GROUP BY month
ORDER BY month;

-- Q2. Trend: records per day, with change on the previous month
WITH monthly AS (
    SELECT s.month, COUNT(*) * 1.0 / c.days AS per_day
    FROM street s
    JOIN calendar c ON c.month = s.month
    WHERE s.crime_type <> 'Criminal damage and arson'
    GROUP BY s.month, c.days
)
SELECT month,
       ROUND(per_day, 1) AS per_day,
       ROUND(100.0 * (per_day / LAG(per_day) OVER (ORDER BY month) - 1), 1) AS change_on_month_pct,
       ROUND(100.0 * (per_day / FIRST_VALUE(per_day) OVER (ORDER BY month) - 1), 1) AS change_since_jan_pct
FROM monthly
ORDER BY month;

-- Q3. Drivers: which crime types account for the rise?
WITH daily AS (
    SELECT crime_type,
           SUM(month = '2026-01') / 31.0 AS jan_per_day,
           SUM(month = '2026-06') / 30.0 AS jun_per_day
    FROM street
    WHERE crime_type <> 'Criminal damage and arson'
    GROUP BY crime_type
)
SELECT crime_type,
       ROUND(jun_per_day - jan_per_day, 1) AS change_per_day,
       ROUND(100.0 * (jun_per_day / jan_per_day - 1), 1) AS change_pct,
       ROUND(100.0 * (jun_per_day - jan_per_day) / SUM(jun_per_day - jan_per_day) OVER (), 1) AS share_of_net_rise_pct
FROM daily
ORDER BY change_per_day DESC;

-- Q4. Crime mix: the three most common types in each force
WITH ranked AS (
    SELECT force, crime_type, COUNT(*) AS records,
           100.0 * COUNT(*) / SUM(COUNT(*)) OVER (PARTITION BY force) AS share_pct,
           ROW_NUMBER() OVER (PARTITION BY force ORDER BY COUNT(*) DESC) AS position
    FROM street
    GROUP BY force, crime_type
)
SELECT force, position, crime_type, records, ROUND(share_pct, 1) AS share_pct
FROM ranked
WHERE position <= 3
ORDER BY force, position;

-- Q5. Places: London boroughs by rate per 1,000 residents
SELECT p.district,
       COUNT(*) AS records,
       ROUND(1000.0 * COUNT(*) / p.population_mid2024, 1) AS per_1000,
       RANK() OVER (ORDER BY COUNT(*) DESC) AS rank_by_count,
       RANK() OVER (ORDER BY 1.0 * COUNT(*) / p.population_mid2024 DESC) AS rank_by_rate
FROM street s
JOIN population p ON p.district = s.district
WHERE s.crime_type <> 'Criminal damage and arson'
GROUP BY p.district, p.population_mid2024
ORDER BY per_1000 DESC;

-- Q6. Outcomes: results for January to March crimes, each crime counted once
WITH numbered AS (
    SELECT crime_type, last_outcome,
           ROW_NUMBER() OVER (PARTITION BY crime_id ORDER BY rowid) AS copy
    FROM street
    WHERE crime_id IS NOT NULL AND month <= '2026-03'
)
SELECT crime_type,
       COUNT(*) AS crimes,
       ROUND(100.0 * AVG(last_outcome = 'Investigation complete; no suspect identified'), 1) AS no_suspect_pct,
       ROUND(100.0 * AVG(last_outcome = 'Unable to prosecute suspect'), 1) AS unable_to_prosecute_pct,
       ROUND(100.0 * AVG(last_outcome IN ('Awaiting court outcome', 'Court result unavailable', 'Suspect charged as part of another case')), 1) AS court_stage_pct
FROM numbered
WHERE copy = 1
GROUP BY crime_type
ORDER BY no_suspect_pct DESC;

-- Q6b. Outcomes: how quickly did January crimes lead to a charge?
WITH january AS (
    SELECT DISTINCT crime_id FROM street WHERE month = '2026-01' AND crime_id IS NOT NULL
), first_charge AS (
    SELECT crime_id, MIN(month) AS charge_month
    FROM outcomes
    WHERE outcome_type IN ('Suspect charged', 'Suspect charged as part of another case')
    GROUP BY crime_id
)
SELECT c.month AS by_end_of,
       SUM(f.charge_month <= c.month) AS charged,
       ROUND(100.0 * SUM(f.charge_month <= c.month) / (SELECT COUNT(*) FROM january), 2) AS pct_of_january_crimes
FROM calendar c
CROSS JOIN january j
JOIN first_charge f ON f.crime_id = j.crime_id
GROUP BY c.month
ORDER BY c.month;

-- Q7. Stop and search: results by force
SELECT force,
       COUNT(*) AS searches,
       ROUND(100.0 * AVG(outcome = 'A no further action disposal'), 1) AS no_action_pct,
       ROUND(100.0 * AVG(outcome = 'Arrest'), 1) AS arrest_pct
FROM stop_search
WHERE outcome IS NOT NULL
GROUP BY force
ORDER BY no_action_pct DESC;

-- Q8. Stop and search: results by age
SELECT COALESCE(age_range, 'Not recorded') AS age_range,
       COUNT(*) AS searches,
       ROUND(100.0 * AVG(outcome = 'A no further action disposal'), 1) AS no_action_pct,
       ROUND(100.0 * AVG(outcome = 'Arrest'), 1) AS arrest_pct
FROM stop_search
WHERE outcome IS NOT NULL
GROUP BY COALESCE(age_range, 'Not recorded')
ORDER BY searches DESC;
