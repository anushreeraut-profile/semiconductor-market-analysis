-- Semiconductor revenue analysis, FY2019 to FY2024
-- Data: data/semiconductor_revenue_fy2019_fy2024.csv
-- (annual revenue from SEC EDGAR 10-K and 20-F filings, see README.md)
--
-- Load the data into SQLite first:
--   sqlite3 semiconductor.db
--   .mode csv
--   .import data/semiconductor_revenue_fy2019_fy2024.csv revenue
-- The import reads the header row as column names. All queries below
-- assume a table called revenue with these columns:
--   ticker, company, segment, fiscal_year, fiscal_year_end,
--   revenue_usd_millions, source_form, revenue_tag

-- 1. How big is the group, and how did it grow each year?
-- Total revenue of the 12 companies by fiscal year.
SELECT
    fiscal_year,
    COUNT(DISTINCT ticker) AS companies,
    ROUND(SUM(revenue_usd_millions) / 1000, 1) AS total_revenue_billions
FROM revenue
GROUP BY fiscal_year
ORDER BY fiscal_year;

-- 2. Who grew fastest over the five years?
-- Revenue in FY2019 vs FY2024 and the compound annual growth rate.
-- Marvell is left out here because its FY2019 figure is not in the file.
SELECT
    company,
    ROUND(MAX(CASE WHEN fiscal_year = 2019 THEN revenue_usd_millions END) / 1000, 1)
        AS revenue_2019_billions,
    ROUND(MAX(CASE WHEN fiscal_year = 2024 THEN revenue_usd_millions END) / 1000, 1)
        AS revenue_2024_billions,
    ROUND(
        (POWER(
            MAX(CASE WHEN fiscal_year = 2024 THEN revenue_usd_millions END)
            / MAX(CASE WHEN fiscal_year = 2019 THEN revenue_usd_millions END),
            1.0 / 5) - 1) * 100, 1
    ) AS cagr_pct
FROM revenue
WHERE fiscal_year IN (2019, 2024)
GROUP BY company
HAVING revenue_2019_billions IS NOT NULL
ORDER BY cagr_pct DESC;

-- 3. How concentrated is the group now?
-- Each company's share of the 12-company total in FY2024.
SELECT
    company,
    ROUND(revenue_usd_millions / 1000, 1) AS revenue_2024_billions,
    ROUND(
        revenue_usd_millions * 100.0
        / (SELECT SUM(revenue_usd_millions) FROM revenue WHERE fiscal_year = 2024),
        1
    ) AS share_of_total_pct
FROM revenue
WHERE fiscal_year = 2024
ORDER BY share_of_total_pct DESC;

-- 4. AI vs memory vs analog: which part of the industry grew?
-- Total revenue by group in FY2019 and FY2024. Groups follow what each
-- company mainly sells, from its own annual filing.
SELECT
    CASE
        WHEN ticker IN ('NVDA', 'AMD', 'AVGO', 'MRVL') THEN 'AI and data center'
        WHEN ticker IN ('MU') THEN 'Memory'
        WHEN ticker IN ('TXN', 'ADI', 'NXPI') THEN 'Analog and industrial'
        ELSE 'Diversified and other'
    END AS business_group,
    ROUND(SUM(CASE WHEN fiscal_year = 2019 THEN revenue_usd_millions END) / 1000, 1)
        AS revenue_2019_billions,
    ROUND(SUM(CASE WHEN fiscal_year = 2024 THEN revenue_usd_millions END) / 1000, 1)
        AS revenue_2024_billions,
    ROUND(
        (SUM(CASE WHEN fiscal_year = 2024 THEN revenue_usd_millions END)
        / SUM(CASE WHEN fiscal_year = 2019 THEN revenue_usd_millions END) - 1) * 100, 0
    ) AS growth_pct
FROM revenue
WHERE fiscal_year IN (2019, 2024)
GROUP BY business_group
ORDER BY growth_pct DESC;

-- 5. How sharp was the memory downturn?
-- Year-on-year revenue change for Micron, FY2020 to FY2024. Micron is the
-- only pure memory company in the set, so its swings show the memory cycle.
SELECT
    fiscal_year,
    ROUND(revenue_usd_millions / 1000, 1) AS revenue_billions,
    ROUND(
        (revenue_usd_millions
        / LAG(revenue_usd_millions) OVER (ORDER BY fiscal_year) - 1) * 100, 1
    ) AS yoy_change_pct
FROM revenue
WHERE ticker = 'MU'
ORDER BY fiscal_year;
