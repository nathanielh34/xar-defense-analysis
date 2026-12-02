# XAR projection round, 2026-12-02

XAR price when made: $229.64 (quote as of 2026-12-02 12:00). Target: 2027-01-04 (21 trading days). Strength index: 188.19.

## Projections

| Method | Projected | Low (5%) | High (95%) | Change | P(up) |
|---|---|---|---|---|---|
| Monte Carlo (baseline) | $232.09 | $206.81 | $261.02 | +1.1% | 56% |
| Monte Carlo (index-adjusted) | $232.27 | $206.61 | $261.16 | +1.1% | 57% |
| Factor regression | $232.30 | $207.74 | $259.27 | +1.2% | 57% |

## Walk-forward backtest (21-trading-day windows, non-overlapping, since 2016; 130 windows)

XAR finished higher in 63% of windows.

| Method | Windows | From | Avg abs. error | Random walk error, same windows | Direction hit-rate | 5-95% range hit-rate |
|---|---|---|---|---|---|---|
| Monte Carlo (baseline) | 130 | 2016-01-04 | 4.77% | 4.92% | 63% | 91% |
| Monte Carlo (index-adjusted) | 40 | 2023-07-10 | 4.98% | 5.15% | 68% | 95% |
| Factor regression | 130 | 2016-01-04 | 4.76% | 4.92% | 63% | 89% |

## Notes

- **Monte Carlo (baseline)**: 20,000 paths bootstrapped from the last 5 years of daily returns, 21 trading days. Range = 5th to 95th percentile. Chance of finishing higher: 56%.
- **Monte Carlo (index-adjusted)**: Baseline paths with drift shifted by news tone (0.356 vs average 0.349). Tone-to-next-month slope t = 0.27, so the shift is weighted 0%: +0.00 pts. Index level not used: it has grown with headline volume.
- **Factor regression**: XAR = 0.36% + 1.05 x S&P 500 (monthly log returns, last 60 months, R² 0.50). Assumes the S&P 500 earns its 5-year average month.
- **Event study** and **analyst consensus**: skipped; the repo has no event dates or analyst targets yet.
