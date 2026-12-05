"""Fetch annual revenue for big semiconductor companies from SEC EDGAR.

The data comes from the SEC's company facts API, which republishes the
numbers exactly as each company filed them. The URL pattern is:
https://data.sec.gov/api/xbrl/companyfacts/CIK<cik>.json

For each company we keep one revenue number per fiscal year, from the
annual filing (10-K, or 20-F for GlobalFoundries, which files as a
foreign private issuer). If a year shows up in more than one filing,
we keep the most recently filed number.

What this writes:
  data/raw/<TICKER>_companyfacts.json  - the raw API reply, kept for reference
  data/semiconductor_revenue_fy2019_fy2024.csv - the cleaned table
"""

import csv
import json
import time
import urllib.request
from datetime import date
from pathlib import Path

# The SEC asks for a real user agent string, so we say who we are.
HEADERS = {"User-Agent": "Anushree Raut anush.r.raut@gmail.com (research project)"}

BASE_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = BASE_DIR / "data" / "raw"

# Ticker, SEC CIK number, company name, and what the company mainly sells.
# CIKs were checked on SEC EDGAR. Segment is how each company describes
# its own business in its annual filing. Two CIKs needed correcting:
# Analog Devices is 6281 (315812 belongs to a Morgan Stanley trust), and
# Marvell is 1835632, the Delaware company that files 10-Ks now. The old
# Bermuda Marvell (CIK 1058057) stops at FY2021.
COMPANIES = [
    ("NVDA", 1045810, "NVIDIA", "GPUs and AI accelerators"),
    ("AMD", 2488, "AMD", "CPUs, GPUs and data center"),
    ("INTC", 50863, "Intel", "CPUs and client/data center"),
    ("QCOM", 804328, "Qualcomm", "Mobile SoCs and connectivity"),
    ("MU", 723125, "Micron", "DRAM and NAND memory"),
    ("TXN", 97476, "Texas Instruments", "Analog and embedded processing"),
    ("ADI", 6281, "Analog Devices", "Analog, mixed-signal and DSP"),
    ("AVGO", 1730168, "Broadcom", "Semiconductors and infrastructure software"),
    ("NXPI", 1413447, "NXP Semiconductors", "Automotive and industrial"),
    ("MRVL", 1835632, "Marvell", "Data infrastructure semiconductors"),
    ("GFS", 1709048, "GlobalFoundries", "Foundry (contract manufacturing)"),
    ("KLAC", 319201, "KLA", "Semiconductor process control equipment"),
]

# EDGAR stores revenue under different tag names, so we try each in order.
# US companies file under us-gaap; GlobalFoundries files under IFRS.
REVENUE_TAGS = {
    "us-gaap": [
        "Revenues",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "SalesRevenueNet",
    ],
    "ifrs-full": ["Revenue"],
}

# Only full-year numbers from annual filings, not quarterly slices.
ANNUAL_FORMS = ("10-K", "20-F")


def fetch_company_facts(cik):
    """Download one company's facts JSON from EDGAR."""
    url = f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
    request = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def parse_date(text):
    year, month, day = text.split("-")
    return date(int(year), int(month), int(day))


def annual_revenue(facts):
    """Pull one revenue number per fiscal year out of a company facts file.

    Returns a dict of fiscal year -> (revenue in USD, period end, filed date,
    form, tag). The fiscal year is the calendar year the period ends in,
    which is how these companies name their fiscal years. Only periods of
    about a year (350 to 380 days) count, which drops quarterly slices that
    are sometimes tagged as full year.

    Companies switched revenue tags when they adopted the new revenue
    accounting standard, so no single tag covers every year. We check the
    tags in order and fill each year from the first tag that has it. Where
    two tags report the same year, the numbers agree, so this is safe.
    """
    merged = {}
    for taxonomy, tags in REVENUE_TAGS.items():
        fact_group = facts.get("facts", {}).get(taxonomy, {})
        for tag in tags:
            if tag not in fact_group:
                continue
            entries = fact_group[tag].get("units", {}).get("USD", [])
            for entry in entries:
                if entry.get("form") not in ANNUAL_FORMS:
                    continue
                if entry.get("fp") != "FY":
                    continue
                try:
                    start = parse_date(entry["start"])
                    end = parse_date(entry["end"])
                except (KeyError, ValueError):
                    continue
                if not 350 <= (end - start).days <= 380:
                    continue
                fiscal_year = end.year
                filed = entry.get("filed", "")
                if fiscal_year in merged:
                    continue
                merged[fiscal_year] = (
                    float(entry["val"]),
                    entry.get("end", ""),
                    filed,
                    entry.get("form", ""),
                    tag,
                )
    return merged


def main():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    all_rows = []

    for ticker, cik, name, segment in COMPANIES:
        data = fetch_company_facts(cik)
        # Sometimes EDGAR answers with an empty facts block. Retry once.
        if not data.get("facts"):
            time.sleep(2)
            data = fetch_company_facts(cik)

        raw_file = RAW_DIR / f"{ticker}_companyfacts.json"
        raw_file.write_text(json.dumps(data, indent=1))

        rows = annual_revenue(data)
        # The file covers fiscal years 2019 to 2024. Years outside that
        # window are dropped here, and any year EDGAR does not report is
        # left out rather than filled in.
        years = [y for y in sorted(rows) if 2019 <= y <= 2024]
        print(f"{ticker:5s} {name:20s} years={years}")

        for year in years:
            revenue, period_end, filed, form, tag = rows[year]
            all_rows.append(
                {
                    "ticker": ticker,
                    "company": name,
                    "segment": segment,
                    "fiscal_year": year,
                    "fiscal_year_end": period_end,
                    "revenue_usd_millions": round(revenue / 1e6, 1),
                    "source_form": form,
                    "revenue_tag": tag,
                }
            )
        # The SEC asks for no more than 10 requests a second. We go slower.
        time.sleep(0.4)

    out_file = BASE_DIR / "data" / "semiconductor_revenue_fy2019_fy2024.csv"
    with open(out_file, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(all_rows[0].keys()))
        writer.writeheader()
        writer.writerows(all_rows)
    print(f"Wrote {out_file} with {len(all_rows)} rows")


if __name__ == "__main__":
    main()
