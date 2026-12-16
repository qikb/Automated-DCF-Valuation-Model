# Microsoft DCF Valuation Model

## Project Overview

This Python discounted cash flow (DCF) model values Microsoft Corporation (`MSFT`) at **June 30, 2024**. Five years of historical financial statements inform the FY2025–FY2029 forecast. The model discounts unlevered free cash flow at an assumed weighted average cost of capital (WACC) and estimates terminal value using perpetual growth.

The base case implies **$206.28 per share**. Three operating scenarios span **$126.35 to $291.44**. The [valuation summary](outputs/valuation_summary.csv) and [sensitivity table](outputs/sensitivity_wacc_terminal_growth.csv) show how much of this estimate depends on the terminal assumptions.

![Of $1,516.8 billion in enterprise value, 22.6% comes from forecast cash flows and 77.4% from terminal value. Adding net cash and dividing by diluted shares gives $206.28 per share.](charts/valuation-bridge.svg)

[Cash flow forecast](#key-outputs) · [Operating history](#historical-financial-analysis) · [Scenarios](#scenario-analysis) · [Sensitivity heatmap](#sensitivity-analysis)

This is a retrospective case study. Microsoft [filed its FY2024 Form 10-K](https://www.sec.gov/Archives/edgar/data/789019/000095017024087843/0000950170-24-087843-index.htm) on July 30, 2024, after the valuation date. The model uses those reported results with June 30 as the discounting date. It does not simulate information available to investors at the June close.

---

## Key Outputs

![Base-case revenue rises from $267.2 billion in FY2025 to $377.2 billion in FY2029. Unlevered cash flow rises from $74.6 billion to $105.3 billion.](charts/cash-flow-forecast.svg)

[Five-year forecast](outputs/forecast_model.csv) in USD billions. Only the last column discounts cash flows to June 30, 2024.

| Fiscal year | Revenue | EBIT | Unlevered FCF | PV of FCF |
|---|---:|---:|---:|---:|
| FY2025 | $267.2 | $117.6 | $74.6 | $68.4 |
| FY2026 | $291.2 | $128.1 | $81.3 | $68.4 |
| FY2027 | $317.4 | $139.7 | $88.6 | $68.4 |
| FY2028 | $346.0 | $152.2 | $96.6 | $68.4 |
| FY2029 | $377.2 | $165.9 | $105.3 | $68.4 |

Free cash flow grows at the same rate as the 9% discount rate, so each forecast year contributes the same present value.

---

## Finance Question

> What is Microsoft's estimated intrinsic equity value based on projected unlevered free cash flow, discount-rate assumptions, and terminal value analysis?

---

## Why Microsoft

Microsoft is a strong company for learning valuation because it is a large, mature, highly profitable technology company with significant free cash flow generation. It also has important cloud and AI-related growth drivers, which makes the company useful for understanding how mature profitability and long-term growth expectations interact in a DCF.

---

## Data Sources

The [historical CSV](data/msft_historical_financials.csv) contains manually entered annual figures. The script runs offline. Dollar figures are in USD millions, shares are in millions and prices are in USD per share. Rates are decimals in the script. Chart labels use A for actual and E for estimate.

| Source | Figures checked |
|---|---|
| [Microsoft 2024 Annual Report](https://www.microsoft.com/investor/reports/ar24/index.html) | FY2022–24 income, weighted-average diluted shares and cash flows, plus FY2023–24 balance sheets |
| [Microsoft 2022 Annual Report](https://www.microsoft.com/investor/reports/ar22/index.html) | FY2022 balance sheet and FY2021 comparatives |
| [Microsoft 2021 Annual Report](https://www.microsoft.com/investor/reports/ar21/index.html) | FY2020–21 income, diluted shares, cash flows and balance sheets |
| [Microsoft 2024 proxy statement](https://www.sec.gov/Archives/edgar/data/789019/000119312524242883/d858775ddef14a.htm) | Closing price of $446.95 on June 28, 2024, the final trading day of FY2024 |

The model uses the cash flow statement's “Depreciation, amortization, and other” line as a historical proxy. It includes other adjustments, so the historical ratio is broader than forecast D&A. Capex is the positive amount spent on additions to property and equipment.

### FY2024 Source Validation

| Metric | FY2024 Value |
|---|---:|
| Revenue | $245,122 million |
| Operating income | $109,433 million |
| Pretax income | $107,787 million |
| Income tax provision | $19,651 million |
| Operating cash flow | $118,548 million |
| Cash and short-term investments | $75,543 million |
| Debt (short-term + current maturities + noncurrent) | $6,693 + $2,249 + $42,688 = $51,630 million |

`CURRENT_SHARE_PRICE` is a manually entered reference price on `MARKET_PRICE_DATE`. Changing it affects the percentage comparison and chart reference line. It has no effect on cash flows or intrinsic value.

---

## Historical Financial Analysis

![FY2020 to FY2024 revenue increased from $143.0 billion to $245.1 billion. EBIT margin rose from 37.0% to 44.6%.](charts/historical-margins.svg)

From 2020 to 2024, Microsoft revenue increased from $143.0 billion to $245.1 billion, representing a historical revenue CAGR of approximately 14.4%. EBIT margin expanded from 37.0% in 2020 to 44.6% in 2024, reflecting strong operating leverage.

FY2024 operating cash flow was $118.5 billion. Capex rose from 10.8% of revenue in FY2020 to 18.1% in FY2024, reaching $44.5 billion. This left $74.1 billion of operating cash flow less capex. That cross-check includes the effects of actual working capital, taxes and other operating cash flow adjustments. The DCF separately estimates cash flow available to both debt and equity holders.

Historical effective tax rate equals the tax provision divided by pretax income. In FY2024, $1,646 million of net other expense reduced operating income to $107,787 million of pretax income. The resulting rate was 18.2%. The forecast applies a separate 18.0% operating tax assumption.

---

## Forecast Assumptions

The tables and graphics use the default inputs near the top of [the script](msft_dcf_model.py). Rerunning it updates the CSVs and PNG charts locally. The [README graphics](charts/) are fixed snapshots of the base assumptions and scenarios.

| Assumption | Base Case |
|---|---:|
| Revenue growth | 9.0% |
| EBIT margin | 44.0% |
| Tax rate | 18.0% |
| D&A as % of revenue | 7.0% |
| Capex as % of revenue | 15.0% |
| NWC investment assumption | 2.0% of revenue growth dollars |
| WACC | 9.0% |
| Terminal growth | 3.0% |

The forecast assumes slower growth than the 14.4% historical CAGR and an EBIT margin near FY2024's 44.6%. The 15% capex assumption implies spending falls from $44.5 billion to $40.1 billion in FY2025 despite revenue growth. This is a key judgment about how quickly infrastructure spending normalizes.

---

## DCF Methodology

The [forecast](outputs/forecast_model.csv) starts with FY2024 revenue. Net operating profit after taxes (NOPAT) excludes financing costs.

```text
Revenue x EBIT margin = EBIT
EBIT x forecast tax rate = estimated cash taxes
EBIT - Cash taxes = NOPAT
Change in NWC = (Revenue this year - Revenue last year) x NWC investment rate
NOPAT + D&A - Capex - Change in NWC = Unlevered Free Cash Flow
```

An increase in net working capital (NWC) uses cash. For FY2025, 2% of the $22.06 billion increase in revenue ties up about $441 million. After reinvestment, forecast unlevered FCF rises from $74.6 billion in FY2025 to $105.3 billion in FY2029.

WACC represents the blended required return of equity and debt investors after the debt tax benefit. This version assumes 9% directly. Cash flows arrive at each fiscal year-end, so FY2025 is discounted once and FY2029 five times. In the base case, constant operating ratios make FCF grow at 9%, exactly offsetting the 9% discount rate. Each year contributes about $68.43 billion in present value.

```text
PV of each forecast FCF = FCF in year t / (1 + WACC)^t
Terminal value at FY2029 = FY2029 FCF x (1 + terminal growth) / (WACC - terminal growth)
PV of terminal value = terminal value at FY2029 / (1 + WACC)^5
Enterprise value = sum of discounted forecast FCF + PV of terminal value
Net debt = total debt - cash and short-term investments
Equity value = enterprise value - net debt
Implied share price = equity value / diluted shares
Implied upside or downside = implied share price / reference price - 1
```

The perpetuity starts with FY2030 FCF. WACC must exceed perpetual growth. Microsoft had $23,913 million in net cash at June 30, so subtracting negative net debt increases equity value by that amount.

---

## Scenario Analysis

![Downside $126.35, base $206.28 and upside $291.44 per share compared with the June 28, 2024 close of $446.95.](charts/scenarios.svg)

The [three scenarios](outputs/scenario_analysis.csv) vary growth, profitability, discount rate and terminal growth together. The downside assumes slower sales, narrower margins and a higher cost of capital. The upside assumes faster growth, margin expansion and lower risk. Tax and reinvestment assumptions stay fixed.

| Scenario | Revenue growth | EBIT margin | WACC | Terminal growth | Value/share | vs. June 28 close |
|---|---:|---:|---:|---:|---:|---:|
| Downside | 5.0% | 40.0% | 10.0% | 2.5% | $126.35 | (71.7%) |
| Base | 9.0% | 44.0% | 9.0% | 3.0% | $206.28 | (53.8%) |
| Upside | 12.0% | 46.0% | 8.5% | 3.5% | $291.44 | (34.8%) |

---

## Sensitivity Analysis

![WACC and terminal growth heatmap. The base case is $206.28 at 9% WACC and 3% terminal growth. Estimates range from $159.37 to $299.72.](charts/wacc-growth.svg)

The grid holds the operating forecast fixed and moves each rate in 0.50 percentage point steps around the base case. At 3% terminal growth, increasing WACC from 9% to 10% lowers implied value from $206.28 to $176.56. At 9% WACC, increasing growth from 3% to 4% raises it to $239.56. The highlighted center equals the base valuation. Undefined rate combinations display as `n.a.`.

[Sensitivity data (CSV)](outputs/sensitivity_wacc_terminal_growth.csv)

<details>
<summary>Show all 25 share prices as a table</summary>

| WACC | 2.00% | 2.50% | 3.00% | 3.50% | 4.00% |
|---:|---:|---:|---:|---:|---:|
| 8.00% | $213.38 | $229.08 | $247.92 | $270.94 | $299.72 |
| 8.50% | $196.75 | $209.79 | $225.20 | $243.69 | $266.30 |
| 9.00% | $182.50 | $193.47 | **$206.28** | $221.41 | $239.56 |
| 9.50% | $170.16 | $179.50 | $190.27 | $202.84 | $217.70 |
| 10.00% | $159.37 | $167.39 | $176.56 | $187.14 | $199.48 |

</details>

---

## Valuation Summary

The following amounts are independently rounded from the June 30, 2024 base case.

| Metric | Value |
|---|---:|
| WACC | 9.0% |
| Terminal growth | 3.0% |
| PV of forecast free cash flows | $342,127 million |
| PV of terminal value | $1,174,637 million |
| Enterprise value | $1,516,765 million |
| Net debt | ($23,913 million) |
| Equity value | $1,540,678 million |
| Diluted shares | 7,469 million |
| Implied share price | $206.28 |
| June 28, 2024 market close | $446.95 |
| Implied upside / downside | (53.8%) |
| PV of terminal value as % of enterprise value | 77.4% |

---

## Interpretation

All three scenarios give values below the June 2024 close. The gap alone cannot establish what investors expected or whether the market was mispriced. The assumptions produce a range of estimates, with 77.4% of base enterprise value coming from cash flows after FY2029.

One operating assumption worth challenging is capital intensity. Holding capex at the FY2024 ratio of 44,477 / 245,122 throughout the forecast lowers the base value from $206.28 to $183.40 per share, all else equal. The model carries the final year's cash flow into perpetuity, so sustained infrastructure spending affects both the explicit forecast and terminal value.

---

## Limitations

- DCF models are highly sensitive to assumptions.
- Terminal value can represent a large share of total enterprise value.
- WACC is an estimate and may vary by methodology.
- Forecast assumptions may be wrong.
- The model uses a simplified company-wide forecast and does not separately model Microsoft’s Productivity and Business Processes, Intelligent Cloud, and More Personal Computing segments.
- The model does not fully capture the market’s expectations for AI infrastructure, Azure growth, margin durability, product mix, capital returns, or management execution.
- All cash and short-term investments are treated as excess. Debt excludes lease liabilities. FY2024 weighted-average diluted shares approximate the share count at valuation.
- This historical case excludes subsequent actual results. A current valuation would require updated financials, forecast years, rates and a new price reference.
- This is not an investment recommendation.

---

## How to Run

Use Python 3.10 or later. From the project folder, install the three dependencies and run the model. No API keys or network connection are needed after installation.

```bash
python3 -m pip install -r requirements.txt
python3 msft_dcf_model.py
```

The terminal prints historical metrics and the valuation. Open [outputs](outputs/) for the regenerated CSVs and charts. The script checks that the base scenario and center sensitivity cell agree with the summary before it writes results.

---

## Project Structure

The SVGs in `charts/` show the published offline case. The PNGs checked into `outputs/` predate this case. Run the script to generate the four current PNGs shown below.

```text
Automated-DCF-Valuation-Model/
│
├── README.md
├── msft_dcf_model.py
├── requirements.txt
├── .gitignore
│
├── charts/                         # SVG figures for this README
├── data/
│   └── msft_historical_financials.csv
│
└── outputs/
    ├── forecast_model.csv
    ├── valuation_summary.csv
    ├── scenario_analysis.csv
    ├── sensitivity_wacc_terminal_growth.csv
    ├── historical_revenue_margin.png
    ├── fcf_forecast.png
    ├── scenario_valuation.png
    └── sensitivity_heatmap.png
```

---

## Future Improvements

- Add exit multiple terminal value method
- Add peer multiples comparison
- Add reverse DCF analysis
- Add segment-level forecast for Productivity and Business Processes, Intelligent Cloud, and More Personal Computing
- Add automated SEC API data pull in a future version
- Add explicit share repurchase assumptions
- Add capex sensitivity analysis for AI/cloud infrastructure investment

---

## Resume Bullet

Built a Python-based DCF valuation model for Microsoft using manually validated historical financial statements, unlevered free cash flow forecasts, WACC assumptions, terminal value analysis, scenario analysis, and valuation sensitivity tables.
