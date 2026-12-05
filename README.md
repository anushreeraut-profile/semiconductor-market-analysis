# Semiconductor market data analysis, FY2019 to FY2024

The chip industry did not grow evenly over the last six years. It split in two: the companies selling into AI and data centers took off, while memory, analog and the old PC-era leaders mostly stood still or shrank. This project measures that split using the companies' own filings.

## The question

For 12 major semiconductor companies, how did revenue change from FY2019 to FY2024, and how did the AI-exposed companies do against memory and analog?

## What I found

**1. The AI trade rewrote the leaderboard.** NVIDIA grew 39.1% a year, from $11.7B in FY2019 to $60.9B in FY2024, and its share of the 12-company total went from 5.8% to 19.3%. Over the same five years Intel shrank 5.9% a year, from $72.0B to $53.1B, and its share fell from 35.9% to 16.8%. In FY2019 Intel was six times NVIDIA's size. By FY2024 NVIDIA was bigger. The AI and data center group (NVIDIA, AMD, Broadcom, Marvell) grew 250% in total, from $41.0B to $143.8B.

**2. Memory is a cycle, not a trend.** Micron, the only pure memory company here, fell 49.5% in FY2023, from $30.8B to $15.5B, then bounced back 61.6% in FY2024 to $25.1B. Over the full five years it grew just 1.4% a year. Anyone judging memory on a single year gets the wrong answer.

**3. Everything else barely moved.** The analog and industrial group (Texas Instruments, Analog Devices, NXP) grew 29% over five years, and the diversified rest grew 2%. Texas Instruments grew only 1.7% a year. The 12 companies together went from $200.3B to $315.2B, up 57%, but almost all of that growth came from the four AI-exposed companies. For scale, the 12 companies were about half of global chip sales in 2024: global sales were $627.6B that year, per the Semiconductor Industry Association.

![Revenue, FY2019 vs FY2024](charts/revenue_2019_vs_2024.svg)
![Revenue over time](charts/growth_lines.svg)
![FY2024 growth](charts/yoy_growth_2024.svg)
![Growth by group](charts/group_index.svg)

## Data

Company revenue comes from the SEC EDGAR company facts API, which republishes the numbers exactly as filed. Each company contributes one annual revenue figure per fiscal year, taken from its 10-K, except GlobalFoundries, which files a 20-F as a foreign private issuer. Where a company changed revenue tags between filings, the script fills each year from the first tag that reports it (the tags agree where they overlap). Running `scripts/fetch_data.py` downloads the raw API replies into `data/raw/` so anyone can check the numbers.

- SEC EDGAR company facts API: https://data.sec.gov/api/xbrl/companyfacts/CIK{cik}.json
- Global market totals: Semiconductor Industry Association (SIA), based on WSTS data. 2020 $440.4B, 2021 $555.9B, 2022 $573.5B, 2023 $526.8B, 2024 $627.6B (later revised to $630.5B). https://www.semiconductors.org/policies/tax/market-data/page/3/

Data accessed December 5, 2026.

## What is in this repo

- `data/semiconductor_revenue_fy2019_fy2024.csv` : cleaned revenue table, 71 rows (12 companies, FY2019 to FY2024)
- `data/raw/` : the raw EDGAR JSON replies for each company, downloaded when you run `fetch_data.py` (not committed, they are large)
- `scripts/fetch_data.py` : downloads the EDGAR data and builds the CSV
- `scripts/analysis.py` : computes growth rates, shares and group totals, and draws the charts
- `charts/` : the four charts from the analysis
- `sql/analysis.sql` : the same analysis as five SQL queries, verified against SQLite

## How to run it

```bash
pip install -r requirements.txt
python scripts/fetch_data.py   # downloads EDGAR data, builds the CSV
python scripts/analysis.py     # prints the findings, saves charts to charts/
```

The SQL version:

```bash
sqlite3 semiconductor.db
.mode csv
.import data/semiconductor_revenue_fy2019_fy2024.csv revenue
.read sql/analysis.sql
```

## Things to know before quoting the numbers

- **Fiscal years do not line up.** NVIDIA's fiscal year ends in January, Micron's in August, Analog Devices' in November, so "FY2024" is not the same twelve months for every company. The year shown is the calendar year each fiscal year ends in.
- **Marvell has no FY2019 figure.** The current Delaware company (CIK 1835632) only files back to FY2020 on EDGAR; the old Bermuda entity stopped at FY2021. Its growth rate is FY2020 to FY2024, not FY2019 to FY2024.
- **GlobalFoundries reports under IFRS**, not US GAAP, and files a 20-F instead of a 10-K. Its revenue tag is `Revenue` under `ifrs-full`.
- **This is revenue, not profit or market share in units.** A company can grow revenue while losing share in its own market, and these 12 companies are only about half of global chip sales.

## Tech used

Python, pandas, matplotlib, SQL (SQLite).
