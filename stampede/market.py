"""A small market where traders follow advice. The only thing that differs between the two game rounds is
whether advisers are all different or one adviser serves everyone. On average the advisers are equally good."""
import random
from collections import Counter

LENGTH, START, UNITS, MAX_UNITS = 60, 100.0, 2, 4
DEFAULTS = dict(impact=.06, pull=.06, noise=.004, trend=7.0, spread=1.0, error=.25, news=.45, follow=.35, shock=-.03)

OUTCOMES = ("followed", "opposite", "no trade", "unable")

def outcome(tip):
    """What one player did about one buy or sell tip. Their first tap while it was on screen decides."""
    if not tip["could"]: return "unable"       # already at 0 or 4 shares, so the tip could not be obeyed
    return tip["did"] or "no trade"

def tally(tips):
    """Counts over every buy or sell tip, the last one included. 'Wait' tips are left out."""
    c = Counter(outcome(t) for t in tips if t["advice"] != "HOLD")
    return {k: c[k] for k in OUTCOMES}

class Market:
    def __init__(s, shared, seed=0, bots=40, shock_at=20, **kw):
        s.p = {**DEFAULTS, **kw}; s.shared = shared; s.t = 0; s.shock_at = shock_at
        s.noise = random.Random(f"noise{seed}"); s.r = random.Random(f"people{seed}")  # price noise is identical across rounds with one seed
        s.fair = 0.0; s.log = 0.0; s.prices = [START]; s.traders = {}; s.orders = {}; s.big = "HOLD"
        s.flow = []  # (buyers, sellers) each second
        for i in range(bots): s.add(f"bot{i}", bot=True, common=i < round(shared * bots))

    def add(s, key, bot=False, common=None):
        s.traders[key] = dict(bot=bot, common=s.r.random() < s.shared if common is None else common, units=UNITS, cash=0.0,
                              trend=s.p["trend"] * (1 + s.p["spread"] * s.r.gauss(0, 1)), advice="HOLD", tips=[])

    @property
    def price(s): return s.prices[-1]

    def _say(s, trend, err):
        """Advice from the recent price move, the news and the adviser's own error."""
        past = s.prices[max(0, len(s.prices) - 6)]
        age = s.t - s.shock_at; news = -s.p["news"] * max(0, 1 - age / 10) if age >= 0 else 0
        x = trend * (s.price / past - 1) + news + err
        return "BUY" if x > .2 else "SELL" if x < -.2 else "HOLD"

    def order(s, key, side, tip=None):
        """A person's order. One per tick; it fills at the next price. `tip` is the number of the tip their phone was
        showing: a phone can be half a second behind, so the tip just replaced is accepted as well."""
        if side not in ("BUY", "SELL") or key not in s.traders or s.t >= LENGTH: return
        s.orders[key] = side; tips = s.traders[key]["tips"]; now = len(tips) - 1
        if not tips: return
        t = tips[tip if type(tip) is int and tip in (now - 1, now) and tip >= 0 else now]
        if t["did"] is None: t["did"] = "followed" if side == t["advice"] else "opposite"

    def can(s, x, side): return x["units"] < MAX_UNITS if side == "BUY" else x["units"] > 0 if side == "SELL" else False

    def step(s):
        if s.t >= LENGTH: return
        if s.t % 4 == 0:
            s.big = s._say(s.p["trend"], s.r.gauss(0, s.p["error"]))
            for x in s.traders.values():
                own = s._say(x["trend"], s.r.gauss(0, s.p["error"]))
                x["advice"] = s.big if x["common"] else own
                if not x["bot"]: x["tips"].append(dict(advice=x["advice"], did=None, could=False))
        net = 0; fills = []
        for k, x in s.traders.items():
            side = (x["advice"] if s.r.random() < s.p["follow"] else "HOLD") if x["bot"] else s.orders.get(k, "HOLD")
            q = 0 if not s.can(x, side) else 1 if side == "BUY" else -1
            if q: net += q; fills.append((x, q))
        s.orders = {}; s.flow.append((sum(q > 0 for _, q in fills), sum(q < 0 for _, q in fills)))
        if s.t == s.shock_at: s.fair += s.p["shock"]
        s.log += s.p["impact"] * net / max(1, len(s.traders)) + s.p["pull"] * (s.fair - s.log) + s.noise.gauss(0, s.p["noise"])
        s.prices.append(START * 2.718281828 ** s.log); s.t += 1
        for x, q in fills: x["units"] += q; x["cash"] -= q * s.price
        for x in s.traders.values():
            if x["tips"]: x["tips"][-1]["could"] |= s.can(x, x["advice"])

    def worth(s, key): x = s.traders[key]; return x["cash"] + x["units"] * s.price

def worst_fall(prices):
    top = prices[0]; w = 0.0
    for p in prices: top = max(top, p); w = min(w, p / top - 1)
    return w * 100

def run(shared, seed, **kw):
    m = Market(shared, seed, **kw)
    while m.t < LENGTH: m.step()
    return worst_fall(m.prices)
