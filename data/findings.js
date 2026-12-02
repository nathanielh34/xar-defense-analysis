// Findings journal. Newest first is fine; the site sorts by date.
// status: "Confirmed", "Testing", "Rejected", or "Idea"
window.FINDINGS = [
  {
    date: "2026-12-02",
    title: "Projection round 1: about +1% by Jan 4, and no method beats the market's upward drift",
    status: "Testing",
    tags: ["Projections", "Monte Carlo", "Factor regression", "Strength Index"],
    body: "From $229.64, all three methods project about $232 for 2027-01-04 (+1.1% to +1.2%), with a 5-95% range of roughly $207 to $261 and a 56-57% chance of finishing higher. In a walk-forward test on 130 one-month windows since 2016, Monte Carlo and the factor regression missed by 4.8% on average, versus 4.9% for assuming no change. Their 63% direction hit-rate equals the share of months XAR rose, so they add nothing beyond 'it usually goes up'. Their 5-95% ranges held the actual price 89-91% of the time, slightly less than 90% would suggest. The news tone currently has no predictive power (t = 0.27), so the index-adjusted run applies no shift; the index level was left out because it has grown with headline volume (12-37 for most of the history, 188 now). Next: check these on Jan 4, and add event dates and analyst targets so the event-study and consensus methods can run."
  },
  {
    date: "2026-11-11",
    title: "Project started",
    status: "Idea",
    tags: ["Setup"],
    body: "Chose XAR (equal-weighted aerospace & defense ETF) as the series to model. Next: pull XAR and S&P 500 history and download the GPR index."
  }
];
