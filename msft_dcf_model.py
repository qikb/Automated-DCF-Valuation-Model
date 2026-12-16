"""Microsoft DCF at June 30, 2024. Amounts and shares in millions, prices in USD."""

from __future__ import annotations

import os
import tempfile
from datetime import date
from math import isfinite
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
DATA_PATH = ROOT_DIR / "data" / "msft_historical_financials.csv"
OUTPUTS_DIR = ROOT_DIR / "outputs"
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "msft_dcf_matplotlib"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle
import numpy as np
import pandas as pd


# -----------------------------------------------------------------------------
# Editable base-case assumptions
# -----------------------------------------------------------------------------

BASE_REVENUE_GROWTH = 0.09
BASE_EBIT_MARGIN = 0.44
BASE_TAX_RATE = 0.18
BASE_DA_PCT_REVENUE = 0.07
BASE_CAPEX_PCT_REVENUE = 0.15
BASE_NWC_PCT_REVENUE_GROWTH = 0.02
WACC = 0.09  # Manual discount rate, applied to year-end cash flows.
TERMINAL_GROWTH = 0.03

# Last trading close before fiscal year-end (Microsoft 2024 proxy statement).
VALUATION_DATE = date(2024, 6, 30)
MARKET_PRICE_DATE = date(2024, 6, 28)
CURRENT_SHARE_PRICE = 446.95
FORECAST_YEARS = range(VALUATION_DATE.year + 1, VALUATION_DATE.year + 6)

# The base case always uses the editable inputs above.
DOWNSIDE = dict(revenue_growth=0.05, ebit_margin=0.40, wacc=0.10, terminal_growth=0.025)
UPSIDE = dict(revenue_growth=0.12, ebit_margin=0.46, wacc=0.085, terminal_growth=0.035)


def load_historical_financials() -> pd.DataFrame:
    """Load manually entered Microsoft annual report / 10-K financials."""

    columns = [
        "year", "revenue", "operating_income", "pretax_income", "income_tax_expense",
        "depreciation_amortization", "capital_expenditures", "operating_cash_flow",
        "cash_and_short_term_investments", "total_debt", "diluted_shares",
    ]
    df = pd.read_csv(DATA_PATH, usecols=columns).apply(pd.to_numeric, errors="raise")
    df = df.sort_values("year").reset_index(drop=True)
    invalid = df.columns[~np.isfinite(df).all()]
    if len(invalid):
        raise ValueError(f"Missing or nonfinite data in {', '.join(invalid)}.")
    if df["year"].tolist() != list(range(VALUATION_DATE.year - 4, VALUATION_DATE.year + 1)):
        raise ValueError("Provide one row per fiscal year for the five years through valuation.")
    if (df[["revenue", "diluted_shares"]] <= 0).any().any():
        raise ValueError("Revenue and diluted shares must be positive.")
    nonnegative = [
        "capital_expenditures", "depreciation_amortization",
        "cash_and_short_term_investments", "total_debt",
    ]
    if (df[nonnegative] < 0).any().any():
        raise ValueError("Enter capex, D&A, cash and debt as nonnegative amounts.")
    return df


def calculate_historical_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Calculate historical ratios that inform the forecast."""

    historical = df.copy()
    historical["revenue_growth"] = historical["revenue"].pct_change(fill_method=None)
    historical["ebit_margin"] = historical["operating_income"] / historical["revenue"]
    historical["effective_tax_rate"] = (
        historical["income_tax_expense"] / historical["pretax_income"].replace(0, np.nan)
    )
    # Microsoft's historical cash flow line also includes "other" adjustments.
    historical["da_pct_revenue"] = historical["depreciation_amortization"] / historical["revenue"]
    historical["capex_pct_revenue"] = historical["capital_expenditures"] / historical["revenue"]
    historical["operating_cash_flow_margin"] = (
        historical["operating_cash_flow"] / historical["revenue"]
    )
    historical["free_cash_flow_cross_check"] = (
        historical["operating_cash_flow"] - historical["capital_expenditures"]
    )
    return historical


def build_forecast(
    historical_df: pd.DataFrame,
    revenue_growth: float | None = None,
    ebit_margin: float | None = None,
    tax_rate: float | None = None,
    da_pct_revenue: float | None = None,
    capex_pct_revenue: float | None = None,
    nwc_pct_revenue_growth: float | None = None,
) -> pd.DataFrame:
    """Build the 2025-2029 unlevered free cash flow forecast."""

    revenue_growth = BASE_REVENUE_GROWTH if revenue_growth is None else revenue_growth
    ebit_margin = BASE_EBIT_MARGIN if ebit_margin is None else ebit_margin
    tax_rate = BASE_TAX_RATE if tax_rate is None else tax_rate
    da_pct_revenue = BASE_DA_PCT_REVENUE if da_pct_revenue is None else da_pct_revenue
    capex_pct_revenue = BASE_CAPEX_PCT_REVENUE if capex_pct_revenue is None else capex_pct_revenue
    if nwc_pct_revenue_growth is None:
        nwc_pct_revenue_growth = BASE_NWC_PCT_REVENUE_GROWTH

    if not -1 < revenue_growth <= 1 or not -1 <= ebit_margin <= 1:
        raise ValueError("Check growth and EBIT margin. Enter percentages as decimals.")
    if not all(0 <= rate <= 1 for rate in (tax_rate, da_pct_revenue, capex_pct_revenue)):
        raise ValueError("Enter tax, D&A and capex rates as decimals between 0 and 1.")
    if not -1 <= nwc_pct_revenue_growth <= 1:
        raise ValueError("Enter working capital investment as a decimal between -1 and 1.")

    latest_revenue = float(historical_df.iloc[-1]["revenue"])
    records = []

    for year in FORECAST_YEARS:
        revenue = latest_revenue * (1 + revenue_growth)
        revenue_growth_dollars = revenue - latest_revenue
        ebit = revenue * ebit_margin
        cash_taxes = ebit * tax_rate
        nopat = ebit - cash_taxes
        depreciation_amortization = revenue * da_pct_revenue
        capital_expenditures = revenue * capex_pct_revenue
        change_in_nwc = revenue_growth_dollars * nwc_pct_revenue_growth
        unlevered_free_cash_flow = (
            nopat + depreciation_amortization - capital_expenditures - change_in_nwc
        )

        records.append(
            {
                "year": year,
                "revenue": revenue,
                "revenue_growth": revenue_growth,
                "ebit": ebit,
                "ebit_margin": ebit_margin,
                "cash_taxes": cash_taxes,
                "nopat": nopat,
                "depreciation_amortization": depreciation_amortization,
                "capital_expenditures": capital_expenditures,
                "change_in_nwc": change_in_nwc,
                "unlevered_free_cash_flow": unlevered_free_cash_flow,
            }
        )

        latest_revenue = revenue

    return pd.DataFrame(records)


def discount_forecast(forecast: pd.DataFrame, wacc: float) -> pd.DataFrame:
    """Discount each fiscal year-end cash flow to the valuation date."""

    if forecast["year"].tolist() != list(FORECAST_YEARS):
        raise ValueError("Expected one cash flow per forecast year in chronological order.")
    if not np.isfinite(forecast["unlevered_free_cash_flow"]).all():
        raise ValueError("All forecast cash flows must be finite.")
    periods = forecast["year"] - VALUATION_DATE.year
    factors = 1 / (1 + wacc) ** periods
    return forecast.assign(
        discount_factor=factors, pv_fcf=forecast["unlevered_free_cash_flow"] * factors
    )


def value_business(
    forecast_df: pd.DataFrame,
    historical_df: pd.DataFrame,
    wacc: float | None = None,
    terminal_growth: float | None = None,
) -> dict[str, float | str]:
    """Calculate DCF valuation using the perpetuity-growth method."""

    wacc = WACC if wacc is None else wacc
    terminal_growth = TERMINAL_GROWTH if terminal_growth is None else terminal_growth
    if not 0 < wacc < 1 or not -1 < terminal_growth < wacc:
        raise ValueError("Use decimal rates with positive WACC above terminal growth.")
    if not isfinite(CURRENT_SHARE_PRICE) or CURRENT_SHARE_PRICE <= 0:
        raise ValueError("The reference share price must be positive and finite.")
    if MARKET_PRICE_DATE > VALUATION_DATE:
        raise ValueError("The reference price cannot be later than the valuation date.")

    forecast = discount_forecast(forecast_df, wacc)
    final_year_fcf = float(forecast.iloc[-1]["unlevered_free_cash_flow"])
    if final_year_fcf <= 0:
        raise ValueError("A growing perpetuity requires sustainable positive terminal FCF.")
    terminal_value = final_year_fcf * (1 + terminal_growth) / (wacc - terminal_growth)
    pv_terminal_value = terminal_value * float(forecast.iloc[-1]["discount_factor"])
    pv_forecast_fcf = float(forecast["pv_fcf"].sum(skipna=False))
    enterprise_value = pv_forecast_fcf + pv_terminal_value
    if not isfinite(enterprise_value) or enterprise_value <= 0:
        raise ValueError("Check cash flows and rates. Enterprise value must be positive and finite.")

    latest_balance_sheet = historical_df.iloc[-1]
    if latest_balance_sheet["year"] != VALUATION_DATE.year:
        raise ValueError("The closing balance sheet must match the valuation date.")
    net_debt = (
        float(latest_balance_sheet["total_debt"])
        - float(latest_balance_sheet["cash_and_short_term_investments"])
    )
    equity_value = enterprise_value - net_debt
    diluted_shares = float(latest_balance_sheet["diluted_shares"])
    if not isfinite(net_debt) or not isfinite(diluted_shares) or diluted_shares <= 0:
        raise ValueError("Check net debt and diluted shares before computing value per share.")
    implied_share_price = equity_value / diluted_shares
    implied_upside_downside = implied_share_price / CURRENT_SHARE_PRICE - 1
    terminal_value_pct_enterprise_value = pv_terminal_value / enterprise_value

    return {
        "Valuation Date": VALUATION_DATE.isoformat(),
        "WACC": wacc,
        "Terminal Growth": terminal_growth,
        "PV of Forecast Free Cash Flows": pv_forecast_fcf,
        "Terminal Value at Forecast End": terminal_value,
        "PV of Terminal Value": pv_terminal_value,
        "Enterprise Value": enterprise_value,
        "Total Debt": float(latest_balance_sheet["total_debt"]),
        "Cash and Short-Term Investments": float(latest_balance_sheet["cash_and_short_term_investments"]),
        "Net Debt": net_debt,
        "Equity Value": equity_value,
        "Diluted Shares": diluted_shares,
        "Implied Share Price": implied_share_price,
        "Market Price Date": MARKET_PRICE_DATE.isoformat(),
        "Current Market Price": CURRENT_SHARE_PRICE,
        "Implied Upside / Downside": implied_upside_downside,
        "Terminal Value as % of Enterprise Value": terminal_value_pct_enterprise_value,
    }


def build_scenario_analysis(historical_df: pd.DataFrame) -> pd.DataFrame:
    """Build downside, base, and upside valuation cases."""

    base = dict(
        revenue_growth=BASE_REVENUE_GROWTH, ebit_margin=BASE_EBIT_MARGIN,
        wacc=WACC, terminal_growth=TERMINAL_GROWTH,
    )
    cases = {"Downside": DOWNSIDE, "Base": base, "Upside": UPSIDE}
    rows = []
    for scenario_name, assumptions in cases.items():
        scenario_forecast = build_forecast(
            historical_df,
            revenue_growth=assumptions["revenue_growth"],
            ebit_margin=assumptions["ebit_margin"],
        )
        valuation = value_business(
            scenario_forecast,
            historical_df,
            wacc=assumptions["wacc"],
            terminal_growth=assumptions["terminal_growth"],
        )
        rows.append(
            {
                "Scenario": scenario_name,
                "Revenue Growth": assumptions["revenue_growth"],
                "EBIT Margin": assumptions["ebit_margin"],
                "WACC": assumptions["wacc"],
                "Terminal Growth": assumptions["terminal_growth"],
                "Implied Share Price": valuation["Implied Share Price"],
                "Upside / Downside": valuation["Implied Upside / Downside"],
            }
        )

    return pd.DataFrame(rows)


def build_sensitivity_table(base_forecast: pd.DataFrame, historical_df: pd.DataFrame) -> pd.DataFrame:
    """Build WACC vs. terminal growth implied share price sensitivity."""

    # Shift both axes with the base case in 50 basis point steps.
    offsets = [-0.01, -0.005, 0.0, 0.005, 0.01]
    wacc_values = [round(WACC + step, 12) for step in offsets]
    terminal_growth_values = [round(TERMINAL_GROWTH + step, 12) for step in offsets]
    rows = []

    for wacc in wacc_values:
        row = {"WACC": f"{wacc:.2%}"}
        for terminal_growth in terminal_growth_values:
            label = f"{terminal_growth:.2%}"
            # An undefined perpetuity should not prevent valid cells from being shown.
            if not 0 < wacc < 1 or not -1 < terminal_growth < wacc:
                row[label] = np.nan
                continue
            valuation = value_business(
                base_forecast,
                historical_df,
                wacc=wacc,
                terminal_growth=terminal_growth,
            )
            row[label] = valuation["Implied Share Price"]
        rows.append(row)

    return pd.DataFrame(rows)


def save_historical_revenue_margin_chart(historical_metrics: pd.DataFrame) -> None:
    """Create historical revenue and EBIT margin chart."""

    fig, revenue_axis = plt.subplots(figsize=(9, 5))
    margin_axis = revenue_axis.twinx()

    years = historical_metrics["year"].astype(int).astype(str) + "A"
    bars = revenue_axis.bar(
        years, historical_metrics["revenue"] / 1000,
        width=0.6, color="#3572a8", label="Revenue (left)",
    )
    margins = historical_metrics["ebit_margin"]
    line, = margin_axis.plot(
        years, margins, color="#ac460c", marker="o", linewidth=2,
        label="EBIT margin (right)",
    )
    revenue_axis.bar_label(bars, fmt="$%.1f", padding=-20, color="white", fontweight="bold")
    revenue_axis.set_ylim(0, bars.datavalues.max() * 1.55)
    margin_axis.set_ylim(margins.min() - 0.24, margins.max() + 0.09)
    for i, margin in enumerate(margins):
        margin_axis.annotate(f"{margin:.1%}", (i, margin), xytext=(0, 9),
                             textcoords="offset points", ha="center", color=line.get_color())
    revenue_axis.set_title("Microsoft historical revenue and EBIT margin", pad=14)
    revenue_axis.set_ylabel("Revenue (USD billions)")
    margin_axis.set_ylabel("EBIT margin")
    margin_axis.yaxis.set_major_formatter("{x:.0%}")
    revenue_axis.set_axisbelow(True)
    revenue_axis.grid(axis="y", alpha=0.2)
    revenue_axis.legend(handles=[bars, line], loc="upper left", ncol=2, frameon=False)
    fig.tight_layout()
    fig.savefig(OUTPUTS_DIR / "historical_revenue_margin.png", dpi=150)
    plt.close(fig)


def save_fcf_forecast_chart(forecast_df: pd.DataFrame) -> None:
    """Create forecast revenue and unlevered FCF chart."""

    fig, axis = plt.subplots(figsize=(9, 5))
    years = forecast_df["year"].astype(str) + "E"
    revenue = forecast_df["revenue"] / 1000
    axis.plot(years, revenue, color="#3572a8", marker="o", linewidth=2, label="Revenue")
    for i, amount in enumerate(revenue):
        axis.annotate(f"${amount:.1f}", (i, amount), xytext=(0, 10),
                      textcoords="offset points", ha="center", color="#205280")
    bars = axis.bar(
        years, forecast_df["unlevered_free_cash_flow"] / 1000,
        width=0.55, color="#157768", label="Unlevered FCF",
    )
    axis.bar_label(bars, fmt="$%.1f", padding=5, color="#12564b", fontweight="bold")
    axis.set_title(f"Microsoft revenue and unlevered FCF forecast (FY{VALUATION_DATE.year} base)", pad=14)
    axis.set_ylabel("USD billions")
    axis.margins(y=0.2)
    axis.set_axisbelow(True)
    axis.grid(axis="y", alpha=0.2)
    axis.legend(loc="upper left", ncol=2, frameon=False)
    fig.tight_layout()
    fig.savefig(OUTPUTS_DIR / "fcf_forecast.png", dpi=150)
    plt.close(fig)


def save_scenario_chart(scenario_df: pd.DataFrame) -> None:
    """Create implied share price by scenario chart."""

    fig, axis = plt.subplots(figsize=(9, 5))
    bars = axis.bar(
        scenario_df["Scenario"],
        scenario_df["Implied Share Price"],
        width=0.55, color=["#a95a43", "#3572a8", "#157768"],
    )
    axis.bar_label(bars, fmt="$%.2f", padding=5, fontweight="bold")
    axis.axhline(
        CURRENT_SHARE_PRICE,
        color="#555555",
        linestyle="--",
        linewidth=1.5,
        label=f"MSFT close on {MARKET_PRICE_DATE} (${CURRENT_SHARE_PRICE:,.2f})",
    )
    axis.set_title(f"Microsoft implied share price by scenario (FY{VALUATION_DATE.year} base)", pad=14)
    axis.set_ylabel("USD per share")
    axis.yaxis.set_major_formatter("${x:,.0f}")
    axis.margins(y=0.15)
    axis.set_axisbelow(True)
    axis.grid(axis="y", alpha=0.2)
    axis.legend(loc="upper right", frameon=False)
    fig.tight_layout()
    fig.savefig(OUTPUTS_DIR / "scenario_valuation.png", dpi=150)
    plt.close(fig)


def save_sensitivity_heatmap(sensitivity_df: pd.DataFrame) -> None:
    """Create WACC vs. terminal growth heatmap."""

    values = sensitivity_df.set_index("WACC")
    matrix = values.to_numpy(dtype=float)

    fig, axis = plt.subplots(figsize=(9, 6))
    image = axis.imshow(matrix, cmap="Blues", aspect="auto")
    axis.set_title(f"Microsoft implied share price sensitivity (FY{VALUATION_DATE.year} base)", pad=14)
    axis.set_xlabel("Terminal growth")
    axis.set_ylabel("WACC")
    axis.set_xticks(np.arange(values.shape[1]))
    axis.set_xticklabels(values.columns)
    axis.set_yticks(np.arange(values.shape[0]))
    axis.set_yticklabels(values.index)

    for (row, col), price in np.ndenumerate(matrix):
        valid = np.isfinite(price)
        axis.text(
            col, row, f"${price:.2f}" if valid else "n.a.",
            ha="center", va="center", fontsize=11,
            color="white" if valid and image.norm(price) > 0.6 else "#112434",
            fontweight="bold" if row == col == 2 else "normal",
        )
    axis.add_patch(Rectangle((1.5, 1.5), 1, 1, fill=False, ec="#ac460c", lw=2.5))

    colorbar = fig.colorbar(image, ax=axis)
    colorbar.set_label("USD per share")
    fig.tight_layout()
    fig.savefig(OUTPUTS_DIR / "sensitivity_heatmap.png", dpi=150)
    plt.close(fig)


def main() -> None:
    """Run the complete simplified Microsoft DCF model."""

    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)

    historical_df = load_historical_financials()
    historical_metrics = calculate_historical_metrics(historical_df)
    forecast_df = build_forecast(historical_df)
    valuation_summary = pd.DataFrame([value_business(forecast_df, historical_df)])
    scenario_analysis = build_scenario_analysis(historical_df)
    sensitivity_table = build_sensitivity_table(forecast_df, historical_df)

    valuation = valuation_summary.iloc[0]
    base_price = scenario_analysis.set_index("Scenario").at["Base", "Implied Share Price"]
    center_price = sensitivity_table.set_index("WACC").at[f"{WACC:.2%}", f"{TERMINAL_GROWTH:.2%}"]
    if not np.allclose(
        [base_price, center_price], valuation["Implied Share Price"], rtol=0, atol=0.000001
    ):
        raise ValueError("The summary, base scenario and center sensitivity price disagree.")

    tables = {
        "forecast_model.csv": discount_forecast(forecast_df, WACC),
        "valuation_summary.csv": valuation_summary,
        "scenario_analysis.csv": scenario_analysis,
        "sensitivity_wacc_terminal_growth.csv": sensitivity_table,
    }
    for filename, table in tables.items():
        table.to_csv(OUTPUTS_DIR / filename, index=False, float_format="%.12g", na_rep="n.a.")

    save_historical_revenue_margin_chart(historical_metrics)
    save_fcf_forecast_chart(forecast_df)
    save_scenario_chart(scenario_analysis)
    save_sensitivity_heatmap(sensitivity_table)

    print(f"Microsoft DCF at {VALUATION_DATE} (historical case study)")
    ratios = {
        "revenue_growth": "Growth", "ebit_margin": "EBIT margin",
        "effective_tax_rate": "Tax rate", "da_pct_revenue": "D&A and other / sales",
        "capex_pct_revenue": "Capex / sales", "operating_cash_flow_margin": "OCF margin",
    }
    history = historical_metrics.set_index("year")
    display = history[list(ratios)].rename(columns=ratios)
    display["OCF - capex ($M)"] = history["free_cash_flow_cross_check"].map("{:,.0f}".format)
    formatters = {name: "{:.1%}".format for name in ratios.values()}
    print(display.to_string(na_rep="n.a.", formatters=formatters))
    print(f"\nWACC {WACC:.2%} | Terminal growth {TERMINAL_GROWTH:.2%}")
    print(f"Base-case implied share price: ${valuation['Implied Share Price']:,.2f}")
    print(f"MSFT closing price on {MARKET_PRICE_DATE}: ${CURRENT_SHARE_PRICE:,.2f}")
    print(f"Implied upside / downside: {valuation['Implied Upside / Downside']:.1%}")
    print(f"PV of terminal value / EV: {valuation['Terminal Value as % of Enterprise Value']:.1%}")
    print(f"Outputs saved to: {OUTPUTS_DIR}")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        raise SystemExit(f"DCF run failed. {error}") from None
