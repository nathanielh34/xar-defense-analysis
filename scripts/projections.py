"""
XAR projection round: one-month projections with each method in the plan, plus a
walk-forward backtest of each method on past months.

Uses only data already in the repo:
  data/market.js           XAR daily OHLC + SPY daily close
  data/strength_daily.csv  news strength index (level, tone, article count)

Methods
  1. Monte Carlo (baseline)        bootstrap of the last 5 years of daily log returns
  2. Monte Carlo (index-adjusted)  same paths, drift shifted by the news tone signal
                                   (tone, not the index level: the level depends on how
                                   many headlines were found, which has grown a lot)
  3. Factor regression             XAR monthly return = alpha + beta * S&P 500 return,
                                   last 60 months; S&P 500 assumed to earn its own 5-year average
  Event study and analyst-consensus methods need data the repo does not have yet
  (event dates, analyst targets), so they are skipped.

Usage:  python scripts/projections.py [--made YYYY-MM-DD] [--target YYYY-MM-DD]
Writes analysis/output/projections_<made>.md and prints entries for data/projections.js.
"""
import argparse
import json
import re
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "analysis" / "output"
RNG = np.random.default_rng(20261202)
N_PATHS = 20000
LOOKBACK_DAYS = 1260   # ~5 years of trading days
LOOKBACK_MONTHS = 60
PCT_LO, PCT_HI = 5, 95


# ----------------------------------------------------------------- data
def load_market():
    s = (ROOT / "data" / "market.js").read_text(encoding="utf-8")
    m = json.loads(re.search(r"window\.MARKET\s*=\s*(\{.*\})\s*;", s, re.S).group(1))
    xar = pd.Series({pd.Timestamp(r[0]): r[4] for r in m["daily"]}).sort_index()
    spy = pd.Series({pd.Timestamp(r[0]): r[1] for r in m["spyDaily"]}).sort_index()
    return m, xar, spy


def load_strength():
    s = pd.read_csv(ROOT / "data" / "strength_daily.csv", parse_dates=["date"]).set_index("date")
    return s


def ols(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    X = np.column_stack([np.ones_like(x), x])
    b, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ b
    n = len(y)
    s2 = resid @ resid / (n - 2)
    cov = s2 * np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(cov))
    r2 = 1 - (resid @ resid) / ((y - y.mean()) @ (y - y.mean()))
    return {"alpha": b[0], "beta": b[1], "seBeta": se[1], "t": b[1] / se[1], "r2": r2, "residStd": np.sqrt(s2), "n": n}


# ----------------------------------------------------------------- methods
# Each method takes history up to (and including) the day the projection is made,
# and returns the simulated/assumed distribution of the log return over `h` trading days.
def mc_baseline(xar_hist, h, drift_shift=0.0):
    r = np.log(xar_hist).diff().dropna().tail(LOOKBACK_DAYS).to_numpy()
    r = r[r != 0] if (r == 0).mean() > 0.2 else r  # ignore stale no-trade days in thin early history
    draws = RNG.choice(r, size=(N_PATHS, h), replace=True)
    return draws.sum(axis=1) + drift_shift


def tone_signal(xar_hist, strength, made):
    """Regression of next-month XAR log return on month-end average tone (minus its mean),
    using only months completed before `made`. Returns (shift for horizon, fit) or (0, None)."""
    tone = strength["tone"].resample("ME").mean()
    px = xar_hist.resample("ME").last()
    df = pd.DataFrame({"tone": tone, "next": np.log(px).diff().shift(-1)}).dropna()
    df = df[df.index < pd.Timestamp(made.year, made.month, 1) - pd.offsets.MonthEnd(1)]
    if len(df) < 24:
        return 0.0, None
    fit = ols(df["tone"] - df["tone"].mean(), df["next"])
    now_tone = strength.loc[:pd.Timestamp(made), "tone"].tail(30).mean()
    dev = now_tone - df["tone"].mean()
    # shrink by significance: full effect only if |t| >= 2, none if |t| <= 1
    weight = float(np.clip(abs(fit["t"]) - 1, 0, 1))
    return fit["beta"] * dev * weight, {**fit, "toneNow": now_tone, "toneMean": df["tone"].mean(), "weight": weight}


def factor_regression(xar_hist, spy_hist, h):
    px = pd.DataFrame({"x": xar_hist, "s": spy_hist}).dropna().resample("ME").last()
    lr = np.log(px).diff().dropna().tail(LOOKBACK_MONTHS)
    fit = ols(lr["s"], lr["x"])
    scale = h / 21.0
    mu_s = lr["s"].mean() * scale
    var_s = lr["s"].var() * scale
    mean = fit["alpha"] * scale + fit["beta"] * mu_s
    sd = np.sqrt(fit["beta"] ** 2 * var_s + fit["residStd"] ** 2 * scale)
    return RNG.normal(mean, sd, N_PATHS), fit


def summarize(price, logret):
    q = np.percentile(logret, [PCT_LO, 50, PCT_HI])
    return {"projected": price * np.exp(q[1]), "low": price * np.exp(q[0]), "high": price * np.exp(q[2]),
            "pUp": float((logret > 0).mean())}


# ----------------------------------------------------------------- backtest
def backtest(xar, spy, strength, h, start="2016-01-01"):
    """Non-overlapping h-day windows. For each, project from data up to the start day and
    compare with the price h trading days later. Random walk (no change) is the benchmark."""
    days = xar.index[(xar.index >= start)]
    rows = []
    for i in range(0, len(days) - h, h):
        d0, d1 = days[i], days[i + h]
        hist_x, hist_s = xar.loc[:d0], spy.loc[:d0]
        p0, p1 = hist_x.iloc[-1], xar.loc[d1]
        out = {"made": d0, "price": p0, "actual": p1}
        out["Monte Carlo (baseline)"] = summarize(p0, mc_baseline(hist_x, h))
        fr, _ = factor_regression(hist_x, hist_s, h)
        out["Factor regression"] = summarize(p0, fr)
        if d0 >= strength.index[0] + pd.DateOffset(months=25):
            shift, _ = tone_signal(hist_x, strength, d0.date())
            out["Monte Carlo (index-adjusted)"] = summarize(p0, mc_baseline(hist_x, h, shift))
        rows.append(out)
    methods = ["Monte Carlo (baseline)", "Monte Carlo (index-adjusted)", "Factor regression"]
    res = {}
    for meth in methods + ["Random walk (no change)"]:
        e, dirs, cover, rw_e = [], [], [], []
        for r in rows:
            if meth == "Random walk (no change)":
                e.append(abs(r["actual"] / r["price"] - 1) * 100)
                continue
            if meth not in r:
                continue
            s = r[meth]
            e.append(abs(r["actual"] / s["projected"] - 1) * 100)
            rw_e.append(abs(r["actual"] / r["price"] - 1) * 100)
            if s["projected"] != r["price"] and r["actual"] != r["price"]:
                dirs.append(np.sign(s["projected"] - r["price"]) == np.sign(r["actual"] - r["price"]))
            cover.append(s["low"] <= r["actual"] <= s["high"])
        res[meth] = {"n": len(e), "mae": float(np.mean(e)) if e else None,
                     "rwMae": float(np.mean(rw_e)) if rw_e else None,
                     "dirHit": float(np.mean(dirs)) if dirs else None,
                     "cover": float(np.mean(cover)) if cover else None,
                     "from": next((r["made"].date() for r in rows if meth in r), rows[0]["made"].date())}
    up_share = float(np.mean([r["actual"] > r["price"] for r in rows]))
    return res, up_share, len(rows)


# ----------------------------------------------------------------- main
def trading_days_between(d0, d1):
    hol = pd.to_datetime(["2026-12-25", "2027-01-01"])
    bd = pd.bdate_range(pd.Timestamp(d0) + pd.Timedelta(days=1), d1)
    return int(len(bd.difference(hol)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--made", default=date.today().isoformat())
    ap.add_argument("--target", default=None)
    args = ap.parse_args()
    made = date.fromisoformat(args.made)
    target = date.fromisoformat(args.target) if args.target else (pd.Timestamp(made) + pd.DateOffset(months=1)).date()
    h = trading_days_between(made, target)

    m, xar, spy = load_market()
    strength = load_strength()
    xar_hist, spy_hist = xar.loc[:pd.Timestamp(made)], spy.loc[:pd.Timestamp(made)]
    price = float(m["quote"]["price"])
    idx_now = float(strength.loc[:pd.Timestamp(made), "index"].iloc[-1])

    base = mc_baseline(xar_hist, h)
    shift, tfit = tone_signal(xar_hist, strength, made)
    adj = mc_baseline(xar_hist, h, shift)
    fr, ffit = factor_regression(xar_hist, spy_hist, h)
    proj = {"Monte Carlo (baseline)": summarize(price, base),
            "Monte Carlo (index-adjusted)": summarize(price, adj),
            "Factor regression": summarize(price, fr)}

    bt, up_share, nwin = backtest(xar, spy, strength, h)

    notes = {
        "Monte Carlo (baseline)": f"{N_PATHS:,} paths bootstrapped from the last 5 years of daily returns, {h} trading days. "
                                  f"Range = 5th to 95th percentile. Chance of finishing higher: {proj['Monte Carlo (baseline)']['pUp']:.0%}.",
        "Monte Carlo (index-adjusted)": (
            f"Baseline paths with drift shifted by news tone ({tfit['toneNow']:.3f} vs average {tfit['toneMean']:.3f}). "
            f"Tone-to-next-month slope t = {tfit['t']:.2f}, so the shift is weighted {tfit['weight']:.0%}: "
            f"{shift * 100:+.2f} pts. Index level not used: it has grown with headline volume." if tfit else "Not enough index history."),
        "Factor regression": (f"XAR = {ffit['alpha'] * 100:.2f}% + {ffit['beta']:.2f} x S&P 500 (monthly log returns, last {ffit['n']} months, "
                              f"R² {ffit['r2']:.2f}). Assumes the S&P 500 earns its 5-year average month."),
    }

    entries = [{"made": made.isoformat(), "target": target.isoformat(), "method": k, "priceAtMade": round(price, 2),
                "projected": round(v["projected"], 2), "low": round(v["low"], 2), "high": round(v["high"], 2),
                "indexValue": round(idx_now, 2), "actual": None, "note": notes[k]} for k, v in proj.items()]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    lines = [f"# XAR projection round, {made}", "",
             f"XAR price when made: ${price:.2f} (quote as of {m['quote']['asOf']}). Target: {target} ({h} trading days). "
             f"Strength index: {idx_now:.2f}.", "",
             "## Projections", "", "| Method | Projected | Low (5%) | High (95%) | Change | P(up) |", "|---|---|---|---|---|---|"]
    for k, v in proj.items():
        lines.append(f"| {k} | ${v['projected']:.2f} | ${v['low']:.2f} | ${v['high']:.2f} | {(v['projected'] / price - 1) * 100:+.1f}% | {v['pUp']:.0%} |")
    lines += ["", f"## Walk-forward backtest ({h}-trading-day windows, non-overlapping, since 2016; {nwin} windows)", "",
              f"XAR finished higher in {up_share:.0%} of windows.", "",
              "| Method | Windows | From | Avg abs. error | Random walk error, same windows | Direction hit-rate | 5-95% range hit-rate |",
              "|---|---|---|---|---|---|---|"]
    for k, v in bt.items():
        if k == "Random walk (no change)":
            continue
        lines.append(f"| {k} | {v['n']} | {v['from']} | {v['mae']:.2f}% | {v['rwMae']:.2f}% | {v['dirHit']:.0%} | {v['cover']:.0%} |")
    lines += ["", "## Notes", ""] + [f"- **{k}**: {v}" for k, v in notes.items()]
    lines += ["- **Event study** and **analyst consensus**: skipped; the repo has no event dates or analyst targets yet."]
    (OUT_DIR / f"projections_{made}.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    print("\nENTRIES_JSON=" + json.dumps(entries))


if __name__ == "__main__":
    main()
