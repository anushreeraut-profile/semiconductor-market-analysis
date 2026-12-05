"""Analyse semiconductor revenue, FY2019 to FY2024.

Reads the CSV built by scripts/fetch_data.py and answers three questions:
  1. Who grew, and who shrank, over the six years?
  2. How did the AI-exposed companies do against memory and analog?
  3. How concentrated has the group become?

It prints the answers and saves four charts to charts/.

Run it from the project folder:
  python scripts/analysis.py
"""

import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "data" / "semiconductor_revenue_fy2019_fy2024.csv"
CHARTS_DIR = BASE_DIR / "charts"

# How each company is grouped for the AI vs memory vs analog comparison.
# The grouping follows what each company mainly sells, from its own 10-K.
GROUPS = {
    "AI and data center": ["NVDA", "AMD", "AVGO", "MRVL"],
    "Memory": ["MU"],
    "Analog and industrial": ["TXN", "ADI", "NXPI"],
    "Diversified and other": ["INTC", "QCOM", "GFS", "KLAC"],
}

plt.rcParams["figure.figsize"] = (10, 6)
plt.rcParams["font.size"] = 11


def load_data():
    df = pd.read_csv(DATA_FILE)
    df["revenue_usd_billions"] = df["revenue_usd_millions"] / 1000
    return df


def add_growth(df):
    """Year-on-year growth and 5-year growth, per company."""
    df = df.sort_values(["ticker", "fiscal_year"])
    df["yoy_growth_pct"] = (
        df.groupby("ticker")["revenue_usd_billions"].pct_change() * 100
    )
    return df


def cagr(start_value, end_value, years):
    return ((end_value / start_value) ** (1 / years) - 1) * 100


def chart_revenue_2019_vs_2024(df):
    """Grouped bars: each company's revenue in FY2019 and FY2024."""
    pivot = df.pivot(index="ticker", columns="fiscal_year", values="revenue_usd_billions")
    pivot = pivot.sort_values(2024, ascending=True)
    ax = pivot[[2019, 2024]].plot(kind="barh")
    ax.set_xlabel("Revenue ($ billions)")
    ax.set_ylabel("")
    ax.set_title("Revenue, FY2019 vs FY2024")
    ax.legend(["FY2019", "FY2024"])
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "revenue_2019_vs_2024.png", dpi=150)
    plt.savefig(CHARTS_DIR / "revenue_2019_vs_2024.svg")
    plt.close()


def chart_growth_lines(df):
    """Revenue lines for the five companies that moved the most."""
    tickers = ["NVDA", "AMD", "AVGO", "INTC", "MU"]
    small = df[df["ticker"].isin(tickers)]
    pivot = small.pivot(index="fiscal_year", columns="ticker", values="revenue_usd_billions")
    ax = pivot.plot(marker="o")
    ax.set_xlabel("Fiscal year")
    ax.set_ylabel("Revenue ($ billions)")
    ax.set_title("Revenue over time: the biggest movers")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "growth_lines.png", dpi=150)
    plt.savefig(CHARTS_DIR / "growth_lines.svg")
    plt.close()


def chart_yoy_2024(df):
    """Horizontal bars: FY2024 year-on-year growth for all 12 companies."""
    year = df[df["fiscal_year"] == 2024].sort_values("yoy_growth_pct")
    colors = ["green" if v >= 0 else "red" for v in year["yoy_growth_pct"]]
    ax = year.plot(kind="barh", x="company", y="yoy_growth_pct", color=colors, legend=False)
    ax.set_xlabel("Revenue growth vs FY2023 (%)")
    ax.set_ylabel("")
    ax.set_title("FY2024 revenue growth vs FY2023")
    ax.axvline(0, color="black", linewidth=0.8)
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "yoy_growth_2024.png", dpi=150)
    plt.savefig(CHARTS_DIR / "yoy_growth_2024.svg")
    plt.close()


def chart_group_index(df):
    """Indexed revenue by group (FY2019 = 100), so growth rates are comparable."""
    df["group"] = df["ticker"].apply(
        lambda t: next(g for g, members in GROUPS.items() if t in members)
    )
    totals = df.groupby(["fiscal_year", "group"])["revenue_usd_billions"].sum().reset_index()
    pivot = totals.pivot(index="fiscal_year", columns="group", values="revenue_usd_billions")
    indexed = pivot.div(pivot.loc[2019]) * 100
    ax = indexed.plot(marker="o")
    ax.set_xlabel("Fiscal year")
    ax.set_ylabel("Revenue, indexed (FY2019 = 100)")
    ax.set_title("Growth by group: AI, memory, analog, and the rest")
    plt.tight_layout()
    plt.savefig(CHARTS_DIR / "group_index.png", dpi=150)
    plt.savefig(CHARTS_DIR / "group_index.svg")
    plt.close()


def main():
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    df = add_growth(load_data())

    # 1. Total revenue of the 12 companies, FY2019 vs FY2024
    totals = df.groupby("fiscal_year")["revenue_usd_billions"].sum()
    print(f"Total revenue of the 12 companies:")
    print(f"  FY2019: ${totals[2019]:.1f}B")
    print(f"  FY2024: ${totals[2024]:.1f}B")
    print(f"  Change: {((totals[2024] / totals[2019]) - 1) * 100:.0f}%")

    # 2. Five-year growth per company, FY2019 to FY2024
    print("\nFive-year growth, FY2019 to FY2024:")
    first = df[df["fiscal_year"] == 2019].set_index("ticker")["revenue_usd_billions"]
    last = df[df["fiscal_year"] == 2024].set_index("ticker")["revenue_usd_billions"]
    growth = []
    for ticker in last.index:
        if ticker in first.index:
            rate = cagr(first[ticker], last[ticker], 5)
            growth.append((ticker, rate, first[ticker], last[ticker]))
    for ticker, rate, start, end in sorted(growth, key=lambda x: -x[1]):
        print(f"  {ticker:5s} {rate:6.1f}% per year   ${start:.1f}B -> ${end:.1f}B")
    # Marvell has no FY2019 in the file, so it gets a four-year rate instead.
    mrvl = df[df["ticker"] == "MRVL"].set_index("fiscal_year")["revenue_usd_billions"]
    print(f"  MRVL  {cagr(mrvl[2020], mrvl[2024], 4):6.1f}% per year   ${mrvl[2020]:.1f}B -> ${mrvl[2024]:.1f}B (FY2020 to FY2024)")

    # 3. Share of the 12-company total, FY2019 vs FY2024
    print("\nShare of the 12-company total:")
    for ticker in ["NVDA", "INTC", "AVGO"]:
        share_2019 = first[ticker] / totals[2019] * 100
        share_2024 = last[ticker] / totals[2024] * 100
        print(f"  {ticker:5s} {share_2019:.1f}% -> {share_2024:.1f}%")

    # 4. Group totals, FY2019 vs FY2024
    df["group"] = df["ticker"].apply(
        lambda t: next(g for g, members in GROUPS.items() if t in members)
    )
    group_totals = df.groupby(["group", "fiscal_year"])["revenue_usd_billions"].sum()
    print("\nGroup revenue, FY2019 vs FY2024:")
    for group in GROUPS:
        start = group_totals[(group, 2019)]
        end = group_totals[(group, 2024)]
        print(f"  {group:24s} ${start:.1f}B -> ${end:.1f}B ({((end / start) - 1) * 100:+.0f}%)")

    # 5. The memory cycle: Micron's FY2023 drop
    mu = df[df["ticker"] == "MU"].set_index("fiscal_year")
    print(f"\nMicron FY2023: ${mu.loc[2023, 'revenue_usd_billions']:.1f}B, "
          f"{mu.loc[2023, 'yoy_growth_pct']:.1f}% vs FY2022, "
          f"then {mu.loc[2024, 'yoy_growth_pct']:+.1f}% in FY2024")

    chart_revenue_2019_vs_2024(df)
    chart_growth_lines(df)
    chart_yoy_2024(df)
    chart_group_index(df)
    print(f"\nSaved 4 charts to {CHARTS_DIR}")


if __name__ == "__main__":
    main()
