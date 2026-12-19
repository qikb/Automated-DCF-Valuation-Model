# Microsoft | Discounted cash flow valuation

Microsoft made **$46 billion more in operating profit** in FY2026 than in FY2024. But after paying cash for property and equipment, it had **$7 billion less** left over. I wanted to know how much Microsoft could be worth if sales kept growing and spending eventually slowed down.

| My estimate per share | June 30, 2026 close | Difference | Bear case | Bull case |
| ---: | ---: | ---: | ---: | ---: |
| **$395.37** | $373.02 | +6.0% | $348.05 | $453.42 |

**My takeaway:** I wouldn't put much weight on that 6% gap. Raising the discount rate by just half a percentage point cuts my estimate to $358.09, below the closing price.

This is a June 30, 2026 valuation using the full-year results and management commentary released afterward. It isn't a live price target or a claim about what investors knew that day.

![How I got from the value of Microsoft's operations to the value of one share](charts/value-breakdown.png?v=fy26)

## Why I started with spending

In FY2026, Microsoft generated $182.9 billion in cash from operations and spent $115.9 billion buying property and equipment. That left $67.0 billion. The chart shows why I didn't want to forecast cash flow by just growing last year's profit.

![Cash from operations, cash purchases and cash left over from FY2024 to FY2026](charts/sales-and-profit.png?v=fy26)

For the valuation, I count equipment Microsoft gets through finance leases too. I also count equipment it received but hasn't paid for yet. Adding $24.6 billion in new finance leases and a $19.8 billion increase in unpaid purchases brings estimated FY2026 investment to **$160.4 billion**, about 48% of sales.

## What I expect over the next ten years

I forecast three businesses separately. Intelligent Cloud grew about 30% in FY2026, while More Personal Computing shrank about 1%. Using one growth rate for both would miss what's changing inside Microsoft.

| $ billions, except percentages | FY2026 actual | FY2027 estimate | FY2031 estimate | FY2036 estimate |
| --- | ---: | ---: | ---: | ---: |
| Productivity and Business Processes | 140.0 | 159.6 | 245.5 | 325.3 |
| Intelligent Cloud | 137.8 | 175.0 | 356.3 | 515.4 |
| More Personal Computing | 54.1 | 53.0 | 58.2 | 66.5 |
| **Total sales** | **331.8** | **387.6** | **660.0** | **907.1** |
| Operating profit | 155.2 | 179.5 | 300.7 | 420.4 |
| Operating margin | 46.8% | 46.3% | 45.6% | 46.3% |
| Investment including finance leases | 160.4 | 197.7 | 244.2 | 235.8 |
| Investment as a share of sales | 48.3% | 51.0% | 37.0% | 26.0% |

**Why does the forecast start at just $5.6 billion in cash?** The $67.0 billion above measures cash from operations less cash purchases. For the DCF, I start with operating profit after tax and subtract what the business needs to reinvest, including assets financed through leases. These are different measures.

In FY2027 I get $143.6 billion of profit after tax. I add back $60.8 billion of depreciation and amortization, subtract $197.7 billion of new assets and allow $1.1 billion for working capital. That leaves **$5.6 billion** for lenders and shareholders.

![After-tax operating profit versus free cash flow to the firm by fiscal year](charts/cash-forecast.png?v=fy26)

The biggest bet I'm making is that Microsoft can keep selling more cloud services without having to build new capacity at the same pace. Spending still reaches about $236 billion in FY2036. It takes up less of each dollar of sales.

## What would change my answer?

I kept the discount rate and long-term growth rate the same in all three cases. In the bear case, Intelligent Cloud grows 4 percentage points more slowly each year, its operating margin is 3 points lower, and Microsoft invests 3 more cents per dollar of sales. The bull case reverses those changes. The differences apply through FY2031 and fade to zero by FY2036.

![Three operating scenarios compared with the closing price](charts/scenario-values.png?v=fy26)

I also worked backward from $373.02. Changing **only cloud growth**, I get that price if growth starts at **24.7% instead of 27%**. The 2.28-point gap lasts five years and then fades. That's one way to explain the price, not the only one.

About **73% of the value of operations comes from cash after FY2036**. That's why I show a range instead of relying on one number. Read across a row to change long-term growth, or down a column to change the return investors require.

![Sensitivity of value per share to the discount rate and long-term growth](charts/growth-sensitivity.png?v=fy26)

<details>
<summary><strong>Where the forecast assumptions came from</strong></summary>

- **First-year check.** Management expected double-digit growth in revenue and operating income, less than a one-point drop in operating margin and a tax rate near 20%. My FY2027 numbers are 16.8%, 15.6%, a 0.46-point decline and 20%, respectively. My $197.7 billion investment estimate is not company guidance.
- **Sales and margins.** FY2027 growth starts at 14% for Productivity, 27% for Intelligent Cloud and -2% for More Personal Computing. By FY2036 the rates are 3.5%, 4% and 2.5%. I assume cloud margins recover from 40% to 43% as capacity fills. The [forecast table](outputs/forecast_model.csv) shows every year.
- **Equipment.** I start with $313.1 billion in net property and equipment. I add half the year's new investment to the opening balance, then apply a 14% depreciation rate to that sum. That's close to FY2026 depreciation relative to the average asset balance. This is a blended estimate, not a separate replacement schedule for every server and building. I hold equipment payables flat after FY2026.
- **Other costs.** I follow Microsoft's amortization schedule for five years and spread the remaining $8.8 billion over the next five. Working capital absorbs 2% of additional sales. I keep stock compensation and operating lease costs in expenses. I assume no major acquisitions.
- **Limitations.** Microsoft changed the expected useful life of certain buildings starting in FY2027. That also changes which leases count as investment. My model uses a simplified asset schedule, so I would revisit it as new spending and lease data come in.

</details>

<details>
<summary><strong>How the math gets to $395.37 per share</strong></summary>

I discount each year's free cash flow back to June 30, 2026. A dollar that arrives later is worth less today.

| Step | Calculation |
| --- | --- |
| Cost of equity | 4.44% Treasury yield + 1.05 assumed beta x 4.5% assumed market premium = 9.165% |
| Cost of debt after tax | (4.44% + 0.75% assumed borrowing spread) x (1 - 20%) = 4.152% |
| Weighted average cost of capital (WACC) | 96.29% equity and 3.71% debt including finance leases = **8.98%** |
| Cash after the forecast | I assume 3% growth and a 23% return on new investment. That means reinvesting 3 / 23, or 13.0%, of profit after tax. |
| Terminal value | FY2037 cash of $301.2 billion divided by (WACC - growth), equivalent to 12.0 times FY2036 operating profit |
| Value today | $808.1 billion from FY2027-36 + $2,132.3 billion from later years = $2,940.4 billion |
| From operations to shareholders | Add $76.8 billion of cash and short-term investments and $36.3 billion of other investments. Subtract $40.3 billion of debt and $66.6 billion of finance leases. |
| Per share | $2,946.7 billion of equity / 7.453 billion diluted shares = **$395.37** |

I use the closing price and 7.427 billion shares outstanding for the market value of equity in the financing weights. For the per-share result I use average diluted shares as an approximation. I treat all cash as available and use the book values of debt and other investments as proxies. These are simplifications. The calculations use unrounded amounts.

</details>

## Run it

With Python 3.9 or newer, run these commands from the project folder:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python msft_dcf_model.py
.venv/bin/python -m unittest -v
```

After installation the model runs offline. To try different assumptions, edit `Inputs` in [msft_dcf_model.py](msft_dcf_model.py). It rewrites the [tables](outputs/) and [charts](charts/) in this folder. The text above describes the published case. The tests include a check against its original price. The charts use EB Garamond when available and a bundled Matplotlib serif font otherwise.

[Historical inputs](data/msft_historical_financials.csv) · [Forecast](outputs/forecast_model.csv) · [Valuation](outputs/valuation_summary.csv) · [Cases](outputs/scenario_analysis.csv) · [Sensitivity](outputs/sensitivity_wacc_terminal_growth.csv)

The CSVs use millions of U.S. dollars and millions of shares. Rates are decimals unless marked with a percent sign.

## Sources

- [Microsoft FY2026 annual report](https://www.microsoft.com/investor/reports/ar26/index.html): consolidated statements, segment results, equipment, amortization and finance leases. The [FY2025 report](https://www.microsoft.com/investor/reports/ar25/index.html) includes the opening equipment payable for FY2024.
- [Microsoft FY2026 fourth-quarter call](https://www.microsoft.com/en-us/investor/events/fy-2026/earnings-fy-2026-q4): management's FY2027 outlook and lease accounting changes.
- [Federal Reserve, 10-year Treasury yield](https://fred.stlouisfed.org/data/DGS10) and [June 30 MSFT close in an SEC filing](https://www.sec.gov/Archives/edgar/data/831001/000095010326010238/dp249726_424b2-us26n4172d.htm): dated market inputs. The forecasts and other assumptions are mine.
