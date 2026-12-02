// Projection log. Add one entry each time you make a projection.
// Leave actual as null until the target date passes, then fill it in.
// The site computes the error and the hit rate automatically.
// Round 1 (2026-12-02) made with: python scripts/projections.py --made 2026-12-02 --target 2027-01-04
window.PROJECTIONS = [
  {
    made: "2026-12-02",
    target: "2027-01-04",
    method: "Monte Carlo (baseline)",
    priceAtMade: 229.64,
    projected: 232.09,
    low: 206.81,
    high: 261.02,
    indexValue: 188.19,
    actual: null,
    note: "20,000 paths bootstrapped from the last 5 years of daily returns, 21 trading days. Range = 5th to 95th percentile. Chance of finishing higher: 56%."
  },
  {
    made: "2026-12-02",
    target: "2027-01-04",
    method: "Monte Carlo (index-adjusted)",
    priceAtMade: 229.64,
    projected: 232.27,
    low: 206.61,
    high: 261.16,
    indexValue: 188.19,
    actual: null,
    note: "Baseline paths with drift shifted by news tone (0.356 vs average 0.349). Tone-to-next-month slope t = 0.27, so the shift is weighted 0%: +0.00 pts. Index level not used: it has grown with headline volume."
  },
  {
    made: "2026-12-02",
    target: "2027-01-04",
    method: "Factor regression",
    priceAtMade: 229.64,
    projected: 232.3,
    low: 207.74,
    high: 259.27,
    indexValue: 188.19,
    actual: null,
    note: "XAR = 0.36% + 1.05 x S&P 500 (monthly log returns, last 60 months, R² 0.50). Assumes the S&P 500 earns its 5-year average month."
  }
];
