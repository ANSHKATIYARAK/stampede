"""A second, separate implementation of the Stampede market, vectorised over many markets at once.
It shares no code with stampede/market.py, so agreement between the two checks both. It also allows variants the game doesn't have."""
import numpy as np
BASE = dict(impact=.06, pull=.06, noise=.004, trend=7.0, spread=1.0, error=.25, news=.45, follow=.35, shock=-.03)

def simulate(n, seed, traders=40, advisers=None, style="own", mistakes="own", rho=None, stagger=False, root=False, cap=4, T=60, shock_at=20, **kw):
    """n markets. style: 'own' (each adviser reacts differently to trends) or 'same'. mistakes: 'own' or 'shared'; rho mixes the two.
    advisers=k gives k separate advisers, each with its own style and mistakes, split evenly over the traders.
    The same seed gives the same traders, mistakes and luck in every variant."""
    p = {**BASE, **kw}; ss = np.random.SeedSequence(seed).spawn(5); g = [np.random.default_rng(s) for s in ss]
    z_style = g[0].standard_normal((n, traders)); who = np.arange(traders) % (advisers or traders)
    slope = p["trend"] * (1 + p["spread"] * z_style[:, who]) if style == "own" else np.full((n, traders), p["trend"])
    off = np.arange(traders) % 4 if stagger else np.zeros(traders, int)
    if mistakes == "shared": rho = 1.0
    log = np.zeros((n, T + 1)); fair = np.zeros(n); units = np.full((n, traders), 2); tip = np.zeros((n, traders), int); rush = np.zeros(n)
    for t in range(T):
        due = (t - off) % 4 == 0
        if t == 0: due[:] = off == 0
        if due.any():
            own, common = g[1].standard_normal((n, traders))[:, who], g[2].standard_normal((n, 1))
            err = p["error"] * (own if rho is None else np.sqrt(rho) * common + np.sqrt(1 - rho) * own)
            age = t - shock_at; news = -p["news"] * max(0, 1 - age / 10) if age >= 0 else 0
            x = slope * (np.exp(log[:, t] - log[:, max(0, t - 5)]) - 1)[:, None] + news + err
            tip = np.where(due, (x > .2).astype(int) - (x < -.2), tip)
        q = np.where(g[3].random((n, traders)) < p["follow"], tip, 0); q = np.where((units + q > cap) | (units + q < 0), 0, q)
        net = q.sum(1) / traders; units = units + q; rush = np.maximum(rush, (q < 0).mean(1))
        if t == shock_at: fair += p["shock"]
        push = np.sign(net) * np.sqrt(np.abs(net)) * .35 if root else net      # .35 keeps typical moves about the same size
        log[:, t + 1] = log[:, t] + p["impact"] * push + p["pull"] * (fair - log[:, t]) + g[4].normal(0, p["noise"], n)
    price = np.exp(log); fall = 100 * (price / np.maximum.accumulate(price, 1) - 1).min(1); rise = 100 * (price / np.minimum.accumulate(price, 1) - 1).max(1)
    return dict(fall=fall, rise=rise, vol=100 * np.diff(log, axis=1).std(1), rush=100 * rush)

MANY, ONE = dict(style="own", mistakes="own"), dict(style="same", mistakes="shared")

def ci(x, reps=1000, seed=1):
    r = np.random.default_rng(seed); x = np.asarray(x, float); m = np.array([x[r.integers(0, len(x), len(x))].mean() for _ in range(reps)])
    return [round(float(v), 2) for v in np.percentile(m, [2.5, 97.5])]

def gap(n, seed, many=None, one=None, **kw):
    a, b = simulate(n, seed, **{**MANY, **(many or {}), **kw}), simulate(n, seed, **{**ONE, **(one or {}), **kw}); d = b["fall"] - a["fall"]
    return dict(n=n, many=round(a["fall"].mean(), 2), one=round(b["fall"].mean(), 2), gap=round(d.mean(), 2), ci=ci(d), worse=round(100 * (d < 0).mean(), 1),
                crash_many=round(100 * (a["fall"] <= -15).mean(), 1), crash_one=round(100 * (b["fall"] <= -15).mean(), 1))
