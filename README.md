# Microsoft DCF Valuation Model

I wanted to see what Microsoft was worth at the end of its 2024 fiscal year using the cash I thought the business could generate. My estimate came to **$206.28 a share**. Microsoft closed at **$446.95** on June 28, the last trading day of that fiscal year.

That gap made me look at where my estimate came from. **More than three quarters of it depended on what happens after 2029**, beyond the five years I forecast in detail.

![Of the $1,516.8 billion value of operations, 22.6% comes from the first five years and 77.4% comes from later years.](charts/value-breakdown.png)

## What I started with

I entered five years of [Microsoft financial statements](data/msft_historical_financials.csv) into a spreadsheet-style CSV. From 2020 to 2024, sales grew about 14.4% a year. Microsoft also kept more of each dollar of sales as operating profit, before interest and taxes.

![Revenue rose from $143 billion to $245 billion while operating profit rose from $53 billion to $109 billion.](charts/sales-and-profit.png)

One number I kept coming back to was spending on equipment and other long-term assets. It reached $44.5 billion in 2024, about 18.1% of revenue. I assumed it would settle at 15%. Keeping it at the 2024 share instead lowers my estimate to **$183.40 a share**.

## How I got to $206.28

A discounted cash flow model, or DCF, puts future cash payments in today's dollars. Here, “today” means June 30, 2024. I treated 2025 through 2029 as forecast years, even where later results are now available.

I started with 9% annual sales growth and a 44% operating margin. I took out 18% of operating profit for taxes, added back depreciation and amortization at 7% of sales, then subtracted spending on long-term assets. I also set aside 2% of each year's increase in sales for cash tied up in day-to-day operations.

![Forecast revenue and free cash flow for fiscal years 2025 through 2029.](charts/cash-forecast.png)

The [forecast](outputs/forecast_model.csv) has a result I initially found odd. Cash flow rises from $74.6 billion to $105.3 billion, yet each year contributes about $68.4 billion in present value. That's because cash flow grows at exactly the 9% rate I use to discount it.

| Step | Amount |
|:--|--:|
| First five years of cash flow, discounted | $342.1 billion |
| All later cash flow, discounted | $1,174.6 billion |
| Cash and short-term investments less debt | $23.9 billion |
| Value for shareholders | $1,540.7 billion |
| Diluted shares | 7.469 billion |
| [Value per share](outputs/valuation_summary.csv) | **$206.28** |

The model uses unrounded amounts. For the years after 2029, I assumed cash flow would grow 3% a year. I divided the first year's cash flow after the forecast by the difference between the discount rate and that growth rate, then discounted the result back five years.

## What changes the answer?

I tried [three cases](outputs/scenario_analysis.csv). The discount rate, also called WACC, is the return I assumed shareholders and lenders would require together. I chose the rates rather than estimating them from market data.

| Case | Sales growth | Operating margin | Discount rate | Growth after 2029 | Value per share |
|:--|--:|--:|--:|--:|--:|
| Downside | 5% | 40% | 10% | 2.5% | $126.35 |
| Base | 9% | 44% | 9% | 3% | $206.28 |
| Upside | 12% | 46% | 8.5% | 3.5% | $291.44 |

![All three estimates fall short of the June 28, 2024 close of $446.95.](charts/scenario-values.png)

Changing four assumptions at once makes it hard to tell which one mattered. So I kept the five-year forecast fixed and changed only the two rates in [this table](outputs/sensitivity_wacc_terminal_growth.csv).

![At a 9% discount rate, changing long-term growth from 3% to 4% raises the value from $206.28 to $239.56.](charts/growth-sensitivity.png)

The gap with the market tells me how much my assumptions matter. It doesn't establish that Microsoft was overpriced. I used one growth rate for the whole business, treated all cash and short-term investments as available to shareholders, excluded lease liabilities from debt and used average diluted shares. This is a historical exercise, not a current price target.

## Run the model

From the project folder with Python 3.10 or later:

```bash
python3 -m pip install -r requirements.txt
python3 msft_dcf_model.py
```

The [script](msft_dcf_model.py) runs offline after installation. It prints the valuation and writes CSVs and plots to [outputs](outputs/). The figures on this page are separate snapshots of the example.

## Sources

I used Microsoft's [2021](https://www.microsoft.com/investor/reports/ar21/index.html), [2022](https://www.microsoft.com/investor/reports/ar22/index.html) and [2024](https://www.microsoft.com/investor/reports/ar24/index.html) annual reports. The June 28 closing price comes from the [2024 proxy statement](https://www.sec.gov/Archives/edgar/data/789019/000119312524242883/d858775ddef14a.htm).
