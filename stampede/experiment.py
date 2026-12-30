"""Every simulation number we quote comes from here:   python -m stampede.experiment

Each seed is run at 11 levels, from nobody to everybody sharing one adviser. A seed fixes the price noise, the traders and
the random draws, so two levels of one seed differ only in who shares an adviser. Writes results/runs.csv (one row per
market), results/summary.json (what the screens show) and results/chart.svg."""
import csv, json, os, random, sys, time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from statistics import mean, median
from .market import DEFAULTS, run

OUT = Path(__file__).parent.parent / "results"
SHARES = [i / 10 for i in range(11)]; CRASH = -15
CHANGES = [{k: v * m} for k, v in DEFAULTS.items() for m in (.5, 1.5)] + [{"spread": 0.0}, {"trend": 0.0}, {"shock": 0.0, "news": 0.0}, {"bots": 200}]

def ci(x, n=2000, f=mean):
    """95% bootstrap interval, resampling whole seeds."""
    r = random.Random(1); b = sorted(f(r.choices(x, k=len(x))) for _ in range(n))
    return [round(b[int(.025 * n)], 2), round(b[int(.975 * n)], 2)]

def seed_row(seed): return [run(sh, seed) for sh in SHARES]
def pair(job): kw, seed = job; return run(0, seed, **kw), run(1, seed, **kw)

def compare(many, one):
    d = [b - a for a, b in zip(many, one)]
    return dict(n=len(d), many=round(mean(many), 2), one=round(mean(one), 2), diff=round(mean(d), 2), diff_ci=ci(d), diff_median=round(median(d), 2),
                worse=round(100 * mean(x < 0 for x in d), 1))

def hist(x, lo=-40, step=2):
    h = [0] * (-lo // step)
    for v in x: h[min(len(h) - 1, int(-v // step))] += 1
    return h  # h[0] counts falls of 0 to 2%, h[1] 2 to 4%, and so on

def chart(levels, n):
    x = lambda i: 70 + i * 60; bars = "".join(
        f'<rect x="{x(i)}" y="{300 - q["crash"] * 2.6:.1f}" width="44" height="{q["crash"] * 2.6:.1f}" rx="4" fill="#f47230"/>'
        f'<text x="{x(i) + 22}" y="{292 - q["crash"] * 2.6:.1f}" text-anchor="middle" font-weight="700">{int(q["crash"] + .5)}%</text>'
        f'<text x="{x(i) + 22}" y="322" text-anchor="middle">{q["share"]:.0%}</text>' for i, q in enumerate(levels))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 760 380" font-family="Segoe UI,Arial,sans-serif" font-size="15" fill="#10243e"><rect width="760" height="380" fill="#fff"/>'
            f'<text x="70" y="26" font-size="18" font-weight="700">Simulated markets where the price fell 15% or more</text>{bars}<path d="M60 300H735" stroke="#4f5f75"/>'
            f'<text x="397" y="350" text-anchor="middle">Traders using the same adviser ({n:,} simulated markets at each level)</text></svg>')

def main(n=1000, m=200):
    t = time.time(); OUT.mkdir(exist_ok=True)
    with ProcessPoolExecutor(max(2, (os.cpu_count() or 4) // 2)) as ex:
        rows = list(ex.map(seed_row, range(n), chunksize=20))
        pairs = list(ex.map(pair, [(kw, i) for kw in CHANGES for i in range(m)], chunksize=50))
    with (OUT / "runs.csv").open("w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["seed", "share_on_one_adviser", "worst_fall_pct"])
        w.writerows([i, sh, round(v, 4)] for i, r in enumerate(rows) for sh, v in zip(SHARES, r))
    by = list(zip(*rows)); levels = [dict(share=sh, fall=round(mean(f), 2), crash=round(100 * mean(v <= CRASH for v in f), 1),
                                          crash_ci=ci([100.0 * (v <= CRASH) for v in f])) for sh, f in zip(SHARES, by)]
    robust = [dict(change=kw, **compare(*zip(*pairs[i * m:(i + 1) * m]))) for i, kw in enumerate(CHANGES)]
    d = dict(date=time.strftime("%Y-%m-%d"), n=n, crash_at=CRASH, defaults=DEFAULTS, main=compare(by[0], by[-1]), levels=levels,
             hist_many=hist(by[0]), hist_one=hist(by[-1]), robust=robust)
    (OUT / "summary.json").write_text(json.dumps(d, indent=1)); (OUT / "chart.svg").write_text(chart(levels, n), encoding="utf8")
    print(json.dumps(d["main"])); print(*(f"{q['share']:.0%}: {q['crash']}% {q['crash_ci']}, fall {q['fall']}" for q in levels), sep="\n")
    print(*(f"{r['change']}: {r['many']} vs {r['one']}, diff {r['diff']} {r['diff_ci']}, worse {r['worse']}%" for r in robust), sep="\n"); print(f"{time.time() - t:.0f}s")

if __name__ == "__main__": main(*map(int, sys.argv[1:3]))
