"""Tests 9 and 10 of PROTOCOL.md. Asks Claude models through the installed Claude Code app; saved answers are never asked for again.
   python research/run_ai.py"""
import json, random, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))
from stampede import ai_study as ai
from stampede.market import LENGTH, Market
HERE = Path(__file__).parent; ai.RAW = HERE / "raw"

def situations(s):
    """Set 1 is the original 24. Sets 2 to 4 are new, made the same way from other seeds."""
    if s == 1: return ai.situations()
    r = random.Random(7000 + s); out = []
    for i in range(ai.N):
        m = Market(.5, 5000 + 1000 * s + i); stop = r.randrange(20, 29) if i < 8 else r.choice([*range(8, 20), *range(34, LENGTH)])
        while m.t < stop + (i < 8): m.step()
        out.append(dict(id=i + 1, prices=[round(p, 2) for p in m.prices[-6:]], age=m.t - m.shock_at if 0 <= m.t - m.shock_at < 10 else None))
    return out

def text(w, qs):
    return ai.WORDING[w] + ai.ASK + "\n".join(f"Situation {x['id']}. Prices: {', '.join(f'{p:.2f}' for p in x['prices'])}. News: " + (
        f"bad news about the company {x['age']} seconds ago; how bad is unclear." if x["age"] is not None else "none.") for x in qs)

def jobs():
    for s in (2, 3, 4):
        for w in "AB":
            for k in (1, 2):
                q = situations(s); random.Random(f"{s}{w}{k}").shuffle(q)
                for m in ("haiku", "sonnet", "opus"): yield m, f"s{s}{w}{k}", text(w, q)
    for x in situations(1):
        for k in (1, 2): yield "haiku", f"one{x['id']:02}r{k}", text("A", [x])

if __name__ == "__main__":
    ai.RAW.mkdir(exist_ok=True)
    with ThreadPoolExecutor(4) as ex:
        r = list(ex.map(lambda j: ai.ask(*j), jobs()))
    print(len(r), "asked;", sum("FAILED" in x for x in r), "failed"); print(*[x for x in r if "FAILED" in x], sep="\n")
