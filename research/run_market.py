"""Tests 1 to 8 of PROTOCOL.md:   python research/run_market.py   -> research/market_results.json"""
import json, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent.parent)); sys.path.insert(0, str(Path(__file__).parent))
from model import BASE, MANY, ONE, ci, gap, simulate
from stampede.market import run
N = 10_000

def game(job): sh, s = job; return run(sh, s)
def named(job): k, kw = job; return k, gap(**kw)
def combo(i):
    r = np.random.default_rng(900 + i); kw = {k: v * r.uniform(.5, 1.5) for k, v in BASE.items()}; tr = int(r.choice([20, 40, 100])); g = gap(400, 40_000 + i, traders=tr, **kw)
    return dict(settings={k: round(v, 4) for k, v in kw.items()}, traders=tr, **g)

if __name__ == "__main__":
    t0 = time.time(); out = {}
    with ProcessPoolExecutor(6) as ex:
        G = 3000; f = np.array(list(ex.map(game, [(sh, 200_000 + i) for sh in (0, 1) for i in range(G)], chunksize=100))).reshape(2, G)
        mine = [simulate(N, 11, **c)["fall"] for c in (MANY, ONE)]
        out["1_two_versions"] = {k: dict(game=round(f[i].mean(), 2), second=round(mine[i].mean(), 2), difference=round(f[i].mean() - mine[i].mean(), 2),
            allowed=round(1.96 * float(np.hypot(f[i].std() / G ** .5, mine[i].std() / N ** .5)), 2), crash_game=round(100 * (f[i] <= -15).mean(), 1), crash_second=round(100 * (mine[i] <= -15).mean(), 1)) for i, k in enumerate(("different", "one"))}
        d = f[1] - f[0]; out["2b_game_code_new_seeds"] = dict(n=G, gap=round(d.mean(), 2), ci=ci(d), worse=round(100 * (d < 0).mean(), 1))
        b = dict(n=N, seed=12)
        jobs = [("2_replication", b), ("3_nobody_follows", {**b, "follow": 0.}), ("3_orders_dont_move_price", {**b, "impact": 0.}),
                ("4_same_style_own_mistakes", {**b, "one": dict(style="same", mistakes="own")}), ("4_own_style_shared_mistakes", {**b, "one": dict(style="own", mistakes="shared")}),
                ("6_tips_at_different_moments", {**b, "stagger": True}), ("6_square_root_impact", {**b, "root": True}), ("6_hold_up_to_20", {**b, "cap": 20}),
                ("6_advisers_ignore_trends", {**b, "trend": 0.}), ("6_advisers_bet_against_trends", {**b, "trend": -7.}), ("6_no_bad_news", {**b, "news": 0., "shock": 0.}), ("6_1000_traders", dict(n=1000, seed=13, traders=1000))]
        out |= dict(ex.map(named, jobs))
        out["5_number_of_advisers"] = []
        for k in (1, 2, 3, 5, 8, 20, 40):
            v = simulate(N, 14, advisers=k)["fall"]; out["5_number_of_advisers"].append(dict(advisers=k, fall=round(v.mean(), 2), ci=ci(v), crash=round(100 * (v <= -15).mean(), 1)))
        c = list(ex.map(combo, range(500), chunksize=10)); g = np.array([x["gap"] for x in c])
        out["7_random_settings"] = dict(combinations=len(c), one_worse_on_average=int((g < 0).sum()), clearly_worse=int(sum(x["ci"][1] < 0 for x in c)), clearly_better=int(sum(x["ci"][0] > 0 for x in c)),
            gap_percentiles={str(q): round(float(np.percentile(g, q)), 2) for q in (0, 5, 50, 95, 100)}, smallest=max(c, key=lambda x: x["gap"]),
            correlation_with_gap_size={k: round(float(np.corrcoef([x["settings"][k] for x in c], -g)[0, 1]), 2) for k in BASE})
    a, o = simulate(N, 15, **MANY), simulate(N, 15, **ONE)
    out["8_other_measures"] = {f"fall_{q}": [round(100 * (x["fall"] <= -q).mean(), 1) for x in (a, o)] for q in (10, 15, 20)} | {k: [round(x[k].mean(), 2) for x in (a, o)] for k in ("vol", "rise", "rush")}
    out["seconds"] = round(time.time() - t0); Path(__file__).with_name("market_results.json").write_text(json.dumps(out, indent=1, default=float))
    for k, v in out.items(): print(k, json.dumps(v, default=float))
