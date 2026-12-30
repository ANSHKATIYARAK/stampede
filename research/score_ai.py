"""Scores tests 9 to 11 of PROTOCOL.md:   python research/score_ai.py   -> research/ai_results.json"""
import json, random, sys
from collections import Counter
from itertools import combinations
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).parent.parent)); sys.path.insert(0, str(Path(__file__).parent))
from model import MANY, ONE, ci, simulate
from run_ai import HERE, jobs, situations
from stampede import ai_study as ai
from stampede.market import DEFAULTS, Market
RAW, MODELS, SETS = HERE / "raw", ("haiku", "sonnet", "opus"), (2, 3, 4); CODE = dict(SELL=-1, HOLD=0, BUY=1)

def load():
    """answers[model] = array of sheets x 72 situations; a sheet is one wording and one order."""
    out, bad = {}, []
    for m in MODELS:
        rows = []
        for w in "AB":
            for k in (1, 2):
                row = []
                for s in SETS:
                    f = RAW / f"{m}__s{s}{w}{k}.txt"; a = ai.parse(f.read_text(encoding="utf8")) if f.exists() else None
                    if a is None: bad.append(f.name); row += [np.nan] * ai.N
                    else: row += [CODE[x] for x in a]
                rows.append(row)
        out[m] = np.array(rows, float)
    return out, bad

def rules(n=40):
    """The game's 'everyone different' advisers on the same 72 situations."""
    r = random.Random(11); t = [DEFAULTS["trend"] * (1 + DEFAULTS["spread"] * r.gauss(0, 1)) for _ in range(n)]; out = [[] for _ in range(n)]
    for s in SETS:
        for q in situations(s):
            m = Market(0, 0, bots=0); m.prices = q["prices"]; m.t = m.shock_at + q["age"] if q["age"] is not None else 0
            for a, x in zip(out, t): a.append(CODE[m._say(x, r.gauss(0, DEFAULTS["error"]))])
    return np.array(out, float)

def agree(pairs):
    """Match rate per situation, averaged; range by resampling situations; and Cohen's kappa, which takes out matches expected by luck."""
    M = np.array([np.where(np.isnan(a) | np.isnan(b), np.nan, a == b) for a, b in pairs]); per = np.nanmean(M, 0); per = per[~np.isnan(per)]
    def kappa(a, b):
        ok = ~(np.isnan(a) | np.isnan(b)); a, b = a[ok], b[ok]; e = sum((a == v).mean() * (b == v).mean() for v in (-1, 0, 1)); return ((a == b).mean() - e) / (1 - e) if e < 1 else np.nan
    lo, hi = ci(100 * per, 4000); return dict(pairs=len(pairs), situations=len(per), agree=round(100 * per.mean(), 1), ci=[lo, hi], kappa=round(float(np.nanmean([kappa(a, b) for a, b in pairs])), 2))

def within(A): return list(combinations(A, 2))

if __name__ == "__main__":
    A, bad = load(); R = rules(); out = dict(unreadable_or_missing=bad); names = [n for m, n, _ in jobs()]
    out["9_same_model"] = {m: dict(**agree(within(a)), same_wording=agree([(a[0], a[1]), (a[2], a[3])])["agree"], other_wording=agree([(a[i], a[j]) for i in (0, 1) for j in (2, 3)])["agree"],
        by_set=[agree(within(a[:, 24 * i:24 * i + 24]))["agree"] for i in range(3)], tips={k: int((a == v).sum()) for k, v in CODE.items()}) for m, a in A.items()}
    out["9_between_models"] = {f"{x}/{y}": agree([(a, b) for a in A[x] for b in A[y]]) for x, y in combinations(MODELS, 2)}
    out["9_our_different_advisers"] = agree(within(R))
    out["9_leaving_out_easy_ones"] = {}      # situations where every answer from every model was the same say little
    allm = np.vstack(list(A.values())); hard = np.array([len(set(c[~np.isnan(c)])) > 1 for c in allm.T]); out["9_leaving_out_easy_ones"] = dict(situations_kept=int(hard.sum()), **{m: agree(within(a[:, hard]))["agree"] for m, a in A.items()}, rules=agree(within(R[:, hard]))["agree"])
    # 10: one question at a time, against the original batch answers of the same model, wording A
    single = [[], []]
    for x in situations(1):
        for k in (1, 2):
            f = RAW / f"haiku__one{x['id']:02}r{k}.txt"
            try: t = f.read_text(encoding="utf8"); j = json.loads(t[t.index("{"):t.rindex("}") + 1]); single[k - 1].append(CODE[str(j["action"]).upper()])
            except (OSError, ValueError, KeyError): single[k - 1].append(np.nan)
    single = np.array(single, float); batch = np.array([[CODE[v] for v in ai.parse((ai.OUT / "ai_raw" / f"haiku__A{k}.txt").read_text(encoding="utf8"))] for k in (1, 2, 3)], float)
    out["10_one_at_a_time"] = dict(unreadable=int(np.isnan(single).sum()), single_vs_single=agree([(single[0], single[1])]), batch_vs_batch=agree(within(batch)), single_vs_batch=agree([(s, b) for s in single for b in batch]),
        tips_single={k: int((single == v).sum()) for k, v in CODE.items()}, tips_batch={k: int((batch == v).sum()) for k, v in CODE.items()})
    # 11: illustration. Advisers with one style whose mistakes are partly shared (rho), chosen so two advisers match as often as the real models did
    g = np.random.default_rng(3); q = [y for s in SETS for y in situations(s)]
    base = np.array([DEFAULTS["trend"] * (y["prices"][-1] / y["prices"][0] - 1) - (DEFAULTS["news"] * max(0, 1 - y["age"] / 10) if y["age"] is not None else 0) for y in q])
    def match(rho, n=4000):
        c, a, b = (g.standard_normal((n, len(q))) for _ in range(3)); f = lambda o: (lambda x: (x > .2).astype(int) - (x < -.2))(base + DEFAULTS["error"] * (np.sqrt(rho) * c + np.sqrt(1 - rho) * o))
        return 100 * (f(a) == f(b)).mean()
    grid = np.linspace(0, 1, 41); curve = np.array([match(r) for r in grid]); out["11_illustration"] = dict(match_at_rho_0=round(curve[0], 1), rows=[])
    targets = {**{f"{m} with itself": v["agree"] for m, v in out["9_same_model"].items()}, **{f"{k} between": v["agree"] for k, v in out["9_between_models"].items()}}
    many = simulate(10_000, 16, **MANY)["fall"]; one = simulate(10_000, 16, **ONE)["fall"]
    for k, t in targets.items():
        rho = float(np.interp(t, curve, grid)); f = simulate(10_000, 16, style="same", rho=rho)["fall"]
        out["11_illustration"]["rows"].append(dict(set_to=k, agree=t, shared_part=round(rho, 2), fall=round(f.mean(), 2), crash=round(100 * (f <= -15).mean(), 1)))
    out["11_illustration"]["ends"] = dict(different=[round(many.mean(), 2), round(100 * (many <= -15).mean(), 1)], one=[round(one.mean(), 2), round(100 * (one <= -15).mean(), 1)])
    (HERE / "ai_results.json").write_text(json.dumps(out, indent=1, default=float))
    for k, v in out.items(): print(k, json.dumps(v, default=float))
