"""Microsoft DCF at June 30, 2026. USD millions except per-share data; rates are decimals."""
from __future__ import annotations

from dataclasses import dataclass, replace
import os
from pathlib import Path
from shutil import copyfile

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent
SEGMENTS = ("productivity", "cloud", "pc")
YEARS = range(2027, 2037)


# 1. Inputs. Each row runs from FY27 to FY36. See README for sources and rationale.
@dataclass(frozen=True)
class Inputs:
    """Operating assumptions and June 30 financing inputs for one valuation."""

    productivity_growth: tuple = (.14, .13, .12, .11, .095, .08, .07, .06, .045, .035)
    cloud_growth: tuple = (.27, .24, .21, .18, .15, .12, .095, .075, .055, .04)
    pc_growth: tuple = (-.02, .01, .025, .03, .03, .03, .03, .025, .025, .025)
    productivity_margin: tuple = (.60, .60, .595, .59, .585, .58, .575, .57, .565, .56)
    cloud_margin: tuple = (.40, .39, .39, .395, .40, .41, .42, .425, .43, .43)
    pc_margin: tuple = (.26, .25, .25, .25, .25, .25, .25, .25, .25, .25)
    investment_rate: tuple = (.51, .485, .45, .41, .37, .34, .315, .295, .275, .26)
    depreciation_rate: float = .14
    working_capital_rate: float = .02
    tax_rate: float = .20
    terminal_growth: float = .03
    terminal_return: float = .23
    treasury: float = .0444
    beta: float = 1.05
    equity_premium: float = .045
    credit_spread: float = .0075
    close: float = 373.02
    basic_shares: float = 7427
    cash_and_short_term: float = 76843
    other_investments: float = 36348
    current_debt: float = 9227
    long_term_debt: float = 31067
    finance_leases: float = 66594
    opening_ppe: float = 313076
    # Note 9 lists five annual amounts and $8,822m thereafter; spread the rest evenly.
    amortization: tuple = (3097, 2141, 1944, 1477, 1128) + (8822 / 5,) * 5


def history(path=ROOT / "data/msft_historical_financials.csv"):
    """Read the annual report extract, reconcile both segment totals and return history."""
    h = pd.read_csv(path, index_col="fiscal_year")
    if h.index.tolist() != [2024, 2025, 2026] or not np.isfinite(h.to_numpy()).all():
        raise ValueError("Expected complete FY2024-26 inputs in chronological order.")
    for field, total in [("sales", "revenue"), ("ebit", "ebit")]:
        if not (sum(h[f"{s}_{field}"] for s in SEGMENTS) == h[total]).all():
            raise ValueError(f"Segment {field} does not match the reported total.")
    if (h[["revenue", "diluted_shares", "cash_capex"]] <= 0).any().any():
        raise ValueError("Sales, diluted shares and spending must be positive.")
    h["operating_margin"] = h.ebit / h.revenue
    h["cash_after_capex"] = h.operating_cash_flow - h.cash_capex
    if not np.array_equal(h.pp_e_payables_open.values[1:], h.pp_e_payables_close.values[:-1]):
        raise ValueError("PP&E payable balances do not roll forward.")
    h["investment"] = (h.cash_capex + h.finance_lease_additions
                       + h.pp_e_payables_close - h.pp_e_payables_open)
    h["investment_rate"] = h.investment / h.revenue
    return h


def funding(a):
    """Use an Inputs case to return financing weights, rates and balance sheet adjustments."""
    debt = a.current_debt + a.long_term_debt + a.finance_leases
    equity = a.close * a.basic_shares
    if not (equity > 0 and debt >= 0 and 0 <= a.tax_rate < 1):
        raise ValueError("Check market capitalization, debt and tax rate.")
    weight = debt / (debt + equity)
    ke = a.treasury + a.beta * a.equity_premium
    kd = (a.treasury + a.credit_spread) * (1 - a.tax_rate)
    return dict(market_cap=equity, debt_including_leases=debt, debt_weight=weight,
                cost_of_equity=ke, after_tax_debt_cost=kd, wacc=(1-weight)*ke + weight*kd,
                cash_and_short_term=a.cash_and_short_term, other_investments=a.other_investments,
                net_adjustment=a.cash_and_short_term + a.other_investments - debt)


# 2. Forecast. Growth drives sales; investment and depreciation roll forward net assets.
def forecast(last, a):
    """Project ten fiscal years from the last reported row and assumptions; return annual cash flows."""
    paths = [getattr(a, f"{s}_{k}") for s in SEGMENTS for k in ("growth", "margin")]
    paths.extend([a.investment_rate, a.amortization])
    if any(len(p) != len(YEARS) or not np.isfinite(p).all() for p in paths):
        raise ValueError("Each forecast assumption needs ten finite numbers.")
    if not (0 < a.depreciation_rate < 1 and min(a.investment_rate) >= 0 and a.opening_ppe > 0):
        raise ValueError("Check depreciation, investment and net PP&E.")
    prior, ppe, rows = last, a.opening_ppe, []
    for i, year in enumerate(YEARS):
        r = {"fiscal_year": year}
        for s in SEGMENTS:
            growth = getattr(a, f"{s}_growth")[i]
            margin = getattr(a, f"{s}_margin")[i]
            if growth <= -1 or not -1 <= margin <= 1:
                raise ValueError(f"Invalid {s} growth or margin in FY{year}.")
            sales = prior[f"{s}_sales"] * (1 + growth)
            r.update({f"{s}_growth": growth, f"{s}_sales": sales,
                      f"{s}_margin": margin, f"{s}_ebit": sales * margin})
        revenue = sum(r[f"{s}_sales"] for s in SEGMENTS)
        ebit = sum(r[f"{s}_ebit"] for s in SEGMENTS)
        nopat = ebit * (1 - a.tax_rate)
        capex = revenue * a.investment_rate[i]
        # Half-year convention for new assets, not for discounting.
        depreciation = (ppe + capex / 2) * a.depreciation_rate
        amort = a.amortization[i]
        wc = (revenue - prior["revenue"]) * a.working_capital_rate
        net_spend = capex - depreciation - amort + wc
        r.update(revenue=revenue, revenue_growth=revenue / prior["revenue"] - 1,
                 ebit=ebit, operating_margin=ebit / revenue, tax=ebit*a.tax_rate,
                 nopat=nopat, opening_ppe=ppe, investment_rate=a.investment_rate[i],
                 capex_including_leases=capex, depreciation=depreciation,
                 closing_ppe=ppe + capex - depreciation, amortization=amort,
                 change_in_working_capital=wc, net_reinvestment=net_spend, fcff=nopat-net_spend)
        rows.append(r)
        prior, ppe = r, r["closing_ppe"]
    return pd.DataFrame(rows).set_index("fiscal_year")


# 3. Valuation. Discount year-end cash flows, then move from operations to common equity.
def value(f, last, a, *, rate=None, growth=None):
    """Value forecast f at optional rate and growth overrides; return a full valuation bridge."""
    capital = funding(a)
    w = capital["wacc"] if rate is None else rate
    g = a.terminal_growth if growth is None else growth
    if not (0 <= g < w and g < a.terminal_return and np.isfinite([w, a.terminal_return]).all()):
        raise ValueError("Growth must be nonnegative and below WACC and the return on new capital.")
    if last.diluted_shares <= 0 or f.nopat.iloc[-1] <= 0:
        raise ValueError("Positive shares and sustainable operating profit are required.")
    discount = (1 + w) ** -np.arange(1., len(f) + 1)
    explicit = f.fcff @ discount
    reinvestment = g / a.terminal_return
    next_profit = f.nopat.iloc[-1] * (1 + g)
    next_cash = next_profit * (1 - reinvestment)
    terminal = next_cash / (w - g)
    pv_terminal = terminal * discount[-1]
    ev = explicit + pv_terminal
    if not np.isfinite(ev) or ev <= 0:
        raise ValueError("Check cash flows and rates: enterprise value must be positive.")
    equity = ev + capital["net_adjustment"]
    price = equity / last.diluted_shares
    capital.update(wacc=w, terminal_growth=g, terminal_return=a.terminal_return,
                   terminal_reinvestment_rate=reinvestment, next_nopat=next_profit,
                   next_fcff=next_cash, terminal_value=terminal,
                   terminal_ev_to_ebit=terminal / f.ebit.iloc[-1],
                   pv_forecast=explicit, pv_terminal=pv_terminal, enterprise_value=ev,
                   terminal_share=pv_terminal / ev, equity_value=equity,
                   diluted_shares=last.diluted_shares, per_share=price, reference_close=a.close,
                   difference_vs_close=price/a.close - 1)
    return capital


# 4. Alternatives. Change operating inputs rather than making every lever move at once.
def operating_case(a, cloud_shift=0., margin_shift=0., spending_shift=0.):
    """Return a case with percentage-point shifts that fade out after FY31."""
    def shift(path, delta):
        """Apply a delta to a yearly path and return the adjusted tuple."""
        return tuple(x + delta * min(1, (9-i)/5) for i, x in enumerate(path))

    return replace(a, cloud_growth=shift(a.cloud_growth, cloud_shift),
                   cloud_margin=shift(a.cloud_margin, margin_shift),
                   investment_rate=shift(a.investment_rate, spending_shift))


def implied_cloud_shift(last, a):
    """Solve for a cloud growth change matching the close; return None if not bracketed."""
    def gap(shift):
        """Return the price gap for a parallel change to cloud growth."""
        case = operating_case(a, cloud_shift=shift)
        return value(forecast(last, case), last, case)["per_share"] - a.close

    low, high = -.15, .20
    if not gap(low) <= 0 <= gap(high):
        return None
    for _ in range(40):
        mid = (low + high) / 2
        if gap(mid) > 0:
            high = mid
        else:
            low = mid
    return (low + high) / 2


def analyze(h, a):
    """Build the forecast, summary, scenarios and two-way sensitivity table for inputs h and a."""
    last = h.iloc[-1]
    f = forecast(last, a)
    result = value(f, last, a)
    result["implied_cloud_growth_shift"] = implied_cloud_shift(last, a)
    w = result["wacc"]
    f["discount_factor"] = (1 + w) ** -np.arange(1., len(f)+1)
    f["pv_fcff"] = f.fcff * f.discount_factor
    cases = []
    for name, delta in [("Bear", (-.04, -.03, .03)), ("Base", (0., 0., 0.)),
                        ("Bull", (.04, .03, -.03))]:
        case = operating_case(a, *delta)
        cf = forecast(last, case)
        v = value(cf, last, case)
        cases.append(dict(case=name, cloud_growth_shift=delta[0], cloud_margin_shift=delta[1],
                          investment_rate_shift=delta[2], fy2031_sales=cf.loc[2031, "revenue"],
                          fy2036_sales=cf.revenue.iloc[-1], fy2036_fcff=cf.fcff.iloc[-1],
                          wacc=w, terminal_growth=a.terminal_growth, per_share=v["per_share"],
                          difference_vs_close=v["difference_vs_close"]))
    rates = w + np.arange(-2, 3) * .005
    growths = a.terminal_growth + np.arange(-2, 3) * .005
    grid = pd.DataFrame([[value(f, last, a, rate=r, growth=g)["per_share"]
                          for g in growths] for r in rates], index=rates, columns=growths)
    grid.index.name = "wacc"
    return f, result, pd.DataFrame(cases).set_index("case"), grid


# 5. Exhibits. All labels and values come from the same run as the CSVs.
def charts(root, h, f, v, cases, grid):
    """Write five matching PNG/SVG exhibits and refresh the legacy output image paths."""
    import matplotlib as mpl
    mpl.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib import font_manager
    from matplotlib.lines import Line2D
    from matplotlib.patches import Ellipse

    navy, teal, blue, pale, gray = "#0a3142", "#105475", "#4b7592", "#a2bdcf", "#556570"
    regular = bold = "EB Garamond" if any(
        face.name == "EB Garamond" for face in font_manager.fontManager.ttflist
    ) else "STIXGeneral"
    if os.getenv("DCF_FONT_DIR"):
        def family(weight):
            """Load a local Garamond cut by weight and return its family name."""
            path = Path(os.environ["DCF_FONT_DIR"]) / f"Book{weight}.ttf"
            font_manager.fontManager.addfont(path)
            return font_manager.FontProperties(fname=path).get_name()
        regular, bold = family(450), family(700)
    mpl.rcParams.update({"font.family": regular, "font.size": 14, "text.parse_math": False,
                         "text.color": navy, "xtick.color": navy, "ytick.color": navy,
                         "axes.edgecolor": navy, "svg.hashsalt": "msft-dcf",
                         "axes.spines.top": False, "axes.spines.right": False,
                         "axes.spines.left": False, "axes.axisbelow": True})
    path = root / "charts"
    path.mkdir(exist_ok=True)

    def plate(title, subtitle, number, note):
        """Lay out a numbered exhibit with its headline, takeaway and footnote; return axes."""
        fig = plt.figure(figsize=(12, 6.4), facecolor="white")
        fig.text(.047, .913, title, size=25, family=bold, weight="bold", color=teal)
        fig.text(.048, .814, subtitle, size=15.5, color=teal)
        for y, width, color in [(.88, 1.65, teal), (.103, .8, pale)]:
            fig.add_artist(Line2D([.045, .955], [y, y], lw=width, color=color))
        fig.text(.047, .046, note, size=11.7, color=gray)
        fig.text(.954, .046, f"Microsoft   /   June 2026     /     {number:02d}",
                 size=12, ha="right", color=teal, family=bold)
        ax = fig.add_axes([.103, .206, .837, .477])
        ax.tick_params(length=0, pad=7)
        ax.grid(axis="y", color="#d6dee2", lw=.65)
        return ax

    def save(ax, png, svg, legacy=None):
        """Export one set of axes under the current and original chart filenames."""
        fig = ax.figure
        fig.savefig(path / (png + ".png"), dpi=180)
        vector = path / (svg + ".svg")
        fig.savefig(vector, metadata={"Date": None})
        # Matplotlib leaves trailing spaces in SVG path data.
        lines = vector.read_text(encoding="utf-8").splitlines()
        vector.write_text("".join(line.rstrip() + "\n" for line in lines), encoding="utf-8")
        if legacy:
            copyfile(path / (png + ".png"), root / "outputs" / (legacy + ".png"))
        plt.close(fig)

    def legend(ax):
        """Place the data series key above the supplied chart."""
        ax.legend(loc="lower center", bbox_to_anchor=(.5, 1.01), ncol=3, frameon=False,
                  fontsize=13, handlelength=1.6)

    ax = plate("What is one Microsoft share worth?",
               f"My estimate is ${v['per_share']:.2f}. The June 30 closing price was ${v['reference_close']:.2f}.",
               1, "Source: Microsoft FY2026 annual report, historical close and model estimates.")
    ax.set_axis_off()
    ax.set_position([.058, .16, .884, .565])
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.text(.5, .9, f"Value of operations today: ${v['enterprise_value']/1000:,.1f} billion",
            size=17, ha="center", family=bold)
    offset = 0
    for key, label, color in [("pv_forecast", "FY2027 to FY2036", blue),
                              ("pv_terminal", "FY2037 onward", navy)]:
        share = v[key] / v["enterprise_value"]
        ax.barh(.59, share, left=offset, height=.39, color=color, edgecolor="white")
        ax.text(offset + share/2, .59, f"{label}\n${v[key]/1000:,.1f} billion  ({share:.1%})",
                color="white", size=16, ha="center", va="center", linespacing=1.5)
        offset += share
    ax.text(.5, .223, f"Add net assets of ${v['net_adjustment']/1000:,.1f} billion"
            f"   =   ${v['equity_value']/1000:,.1f} billion for shareholders",
            ha="center", size=15)
    ax.text(.5, .061, f"Divide by {v['diluted_shares']/1000:.3f} billion diluted shares"
            f"   =   ${v['per_share']:.2f} per share", ha="center", size=17, family=bold)
    save(ax, "value-breakdown", "valuation-bridge")

    ax = plate("Where the cash went",
               "Operating cash flow less cash purchases of property and equipment. Figures in $ billions.",
               2, "Source: Microsoft cash flow statements. Excludes noncash finance lease additions.")
    for i, (key, name, color) in enumerate([("operating_cash_flow", "Operating cash flow", navy),
                                           ("cash_capex", "Cash spent on assets", blue),
                                           ("cash_after_capex", "Cash left over", pale)]):
        amounts = h[key] / 1000
        bars = ax.bar(np.arange(len(h)) + (i-1)*.24, amounts, .221, color=color, label=name)
        ax.bar_label(bars, fmt="%.1f", padding=4, size=13.5)
    ax.set_xticks(range(len(h)), [f"FY{y}" for y in h.index])
    ax.set_ylim(0, h.operating_cash_flow.max()/1000 * 1.2)
    legend(ax)
    save(ax, "sales-and-profit", "historical-margins", "historical_revenue_margin")

    ax = plate("How much profit turns into cash?",
               "The gap between profit and cash is what I expect Microsoft to reinvest each year ($ billions).",
               3, "Source: Base case. Investment includes new finance leases and changes in working capital.")
    profit, cash = f.nopat / 1000, f.fcff / 1000
    ax.bar(f.index - .19, profit, .36, color=pale, label="After-tax operating profit")
    bars = ax.bar(f.index + .19, cash, .36, color=navy, label="Free cash flow to the firm")
    ax.bar_label(bars, fmt="%.1f", padding=4, size=12)
    ax.set_xticks(f.index)
    ax.set_ylim(min(0, cash.min()*1.2), max(cash.max(), profit.max()) * 1.14)
    legend(ax)
    save(ax, "cash-forecast", "cash-flow-forecast", "forecast_revenue_fcf")

    ax = plate("What if cloud demand changes?",
               "The scenarios vary cloud growth, cloud profit margins and spending. Both valuation rates stay fixed.",
               4, "Source: Operating scenarios. The dashed line marks the June 30, 2026 closing price.")
    bars = ax.bar(cases.index, cases.per_share, .49, color=[pale, navy, blue])
    for bar in bars:
        ax.text(bar.get_x()+bar.get_width()/2, bar.get_height()*.65,
                f"${bar.get_height():.2f}", color=navy if bar.get_x() < 0 else "white",
                ha="center", va="center", family=bold, size=17)
    ax.axhline(v["reference_close"], color="#a83737", ls=(0, (4, 3)), lw=1.25)
    ax.set_xlim(-.61, 2.94)
    ax.set_ylim(0, max(cases.per_share.max(), v["reference_close"])*1.19)
    ax.text(2.9, v["reference_close"], f"Close  ${v['reference_close']:.2f}", ha="right",
            va="center", color="#a83737", size=13, backgroundcolor="white")
    ax.yaxis.set_major_formatter("${x:,.0f}")
    save(ax, "scenario-values", "scenarios", "scenario_valuation")

    ax = plate("How sensitive is the estimate?",
               "Value per share at different discount rates and long-term growth rates. The circle marks my base case.",
               5, "Source: Model estimates. Each growth rate includes the reinvestment needed to support it.")
    ax.set_position([.05, .159, .9, .59])
    ax.set_axis_off()
    ax.set_xlim(-1.25, 5)
    ax.set_ylim(5, -2)
    ax.axhspan(-2, -1, xmin=.2, color="#f2efdf", lw=0)
    ax.axhspan(2, 3, color="#d7ecf3", lw=0)
    ax.hlines([-2, -1], 0, 5, color=pale, lw=.8)
    ax.hlines(range(6), -1.25, 5, color=pale, lw=.7)
    ax.text(2.5, -1.5, "Long-term growth rate", ha="center", va="center", family=bold)
    ax.text(-.62, -.5, "Discount rate", ha="center", va="center", family=bold)
    for j, g in enumerate(grid):
        ax.text(j+.5, -.5, f"{g:.1%}", ha="center", va="center", family=bold)
    for i, (w, row) in enumerate(grid.iterrows()):
        ax.text(-.62, i+.5, f"{w:.2%}", ha="center", va="center", family=bold)
        for j, price in enumerate(row):
            ax.text(j+.5, i+.5, f"${price:.2f}", ha="center", va="center",
                    family=bold if i == 2 else regular)
    ax.add_patch(Ellipse((2.5, 2.5), .88, .83, ec="#a83737", lw=1.25, fill=False))
    save(ax, "growth-sensitivity", "wacc-growth", "sensitivity_wacc_terminal_growth")


def main(root=ROOT):
    """Run the offline valuation and write tables and figures under the supplied project root."""
    h = history(root / "data/msft_historical_financials.csv")
    f, v, cases, grid = analyze(h, Inputs())
    out = root / "outputs"
    out.mkdir(exist_ok=True)
    f.to_csv(out / "forecast_model.csv", float_format="%.9f")
    pd.DataFrame([v]).to_csv(out / "valuation_summary.csv", index=False, float_format="%.9f")
    cases.to_csv(out / "scenario_analysis.csv", float_format="%.9f")
    grid.rename(columns=lambda x: f"{x:.2%}").to_csv(
        out / "sensitivity_wacc_terminal_growth.csv", float_format="%.9f")
    charts(root, h, f, v, cases, grid)
    print("Microsoft | June 30, 2026 | USD per diluted share")
    print(cases.per_share.round(2).to_string())
    print(f"Close: ${v['reference_close']:.2f} | Difference: {v['difference_vs_close']:+.1%}")
    print(f"Discount rate: {v['wacc']:.2%} | Long-run growth: {v['terminal_growth']:.1%}")
    print(f"Cash flows after FY2036 account for {v['terminal_share']:.1%} of operating value.")
    shift = v["implied_cloud_growth_shift"]
    if shift is not None:
        print(f"Cloud growth change to match close: {100*shift:+.2f} points, fading after FY2031.")
    print(f"Tables: {out}\nFigures: {root / 'charts'}")


if __name__ == "__main__":
    main()
