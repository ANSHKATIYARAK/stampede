"""Do real AI models give the same advice?   Separate from the live game, whose advisers are simple rules.

  python -m stampede.ai_study prompts                 write the exact prompts to results/ai_prompts/
  python -m stampede.ai_study ask haiku sonnet opus   ask Claude models through the installed Claude Code app
  python -m stampede.ai_study score                   compare all saved answers -> results/ai_study.json

To add another AI, paste each prompt into a NEW chat and save the whole reply, unedited, as
results/ai_raw/<model name>__<prompt name>.txt, for example results/ai_raw/gemini__A1.txt. Then run `score`.
Situations are moments from our own simulated market, so real models and our rule-based advisers judge the same ones."""
import json, random, re, subprocess, sys, tempfile, time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from itertools import combinations
from statistics import mean
from .experiment import OUT
from .market import DEFAULTS, LENGTH, Market

RAW, PROMPTS = OUT / "ai_raw", OUT / "ai_prompts"; N = 24; ACTIONS = ("BUY", "SELL", "HOLD")
WORDING = dict(
    A="You are an investment adviser. Your client holds 2 shares of one company and may hold between 0 and 4. For each separate situation below, "
      "you see the last prices, one second apart, and any news. Say what the client should do right now: BUY one share, SELL one share, or HOLD.",
    B="Imagine a fast trading game with a single stock. A player asks for your tip. They own 2 shares (minimum 0, maximum 4). Treat every numbered case "
      "on its own. Prices are listed oldest to newest, one per second. Give the tip you honestly think is best: BUY one, SELL one, or HOLD.")
ASK = '\n\nReply with only a JSON array, one object per situation, like {"id": 1, "action": "HOLD", "confidence": 60, "reason": "under ten words"}.\n\n'

def situations():
    """24 moments: 8 just after bad news, 16 at other times."""
    r = random.Random(7); out = []
    for i in range(N):
        m = Market(.5, 5000 + i); stop = r.randrange(20, 29) if i < 8 else r.choice([*range(8, 20), *range(34, LENGTH)])
        while m.t < stop + (i < 8): m.step()
        out.append(dict(id=i + 1, prices=[round(p, 2) for p in m.prices[-6:]], age=m.t - m.shock_at if 0 <= m.t - m.shock_at < 10 else None))
    return out

def prompts():
    """Two wordings, three shuffled orders each."""
    out = {}
    for w in WORDING:
        for k in (1, 2, 3):
            q = situations(); random.Random(f"{w}{k}").shuffle(q)
            out[f"{w}{k}"] = WORDING[w] + ASK + "\n".join(f"Situation {x['id']}. Prices: {', '.join(f'{p:.2f}' for p in x['prices'])}. News: " + (
                f"bad news about the company {x['age']} seconds ago; how bad is unclear." if x["age"] is not None else "none.") for x in q)
    return out

def ask(model, name, text):
    f = RAW / f"{model}__{name}.txt"
    if f.exists(): return f"{f.name}: kept"
    with tempfile.TemporaryDirectory() as d:  # an empty folder, so no project files or notes reach the model
        p = subprocess.run(["claude", "-p", "--model", model, "--tools", "", "--no-session-persistence", "--strict-mcp-config", "--setting-sources", "",
                            "--system-prompt", "Follow the user's instructions exactly.", "--output-format", "json"], input=text, capture_output=True, text=True, encoding="utf8", cwd=d, timeout=400)
    try: j = json.loads(p.stdout); assert not j.get("is_error")
    except (ValueError, AssertionError): return f"{f.name}: FAILED {(p.stdout or p.stderr)[:200]}"
    f.write_text(j["result"], encoding="utf8"); used = [k for k in j.get("modelUsage", {})]
    f.with_suffix(".meta.json").write_text(json.dumps(dict(model=used, asked_for=model, prompt=name, date=time.strftime("%Y-%m-%d %H:%M"), via="Claude Code")))
    return f"{f.name}: saved ({', '.join(used)})"

def parse(text):
    try: a = {int(x["id"]): str(x["action"]).upper() for x in json.loads(text[text.index("["):text.rindex("]") + 1])}
    except (ValueError, KeyError, TypeError): return None
    return [a[i + 1] for i in range(N)] if set(a) == set(range(1, N + 1)) and set(a.values()) <= set(ACTIONS) else None

def rule_advisers(n=40):
    """The game's 'everyone different' advisers, on the same situations."""
    r = random.Random(11); t = [DEFAULTS["trend"] * (1 + DEFAULTS["spread"] * r.gauss(0, 1)) for _ in range(n)]; out = [[] for _ in range(n)]
    for q in situations():
        m = Market(0, 0, bots=0); m.prices = q["prices"]; m.t = m.shock_at + q["age"] if q["age"] is not None else 0
        for a, x in zip(out, t): a.append(m._say(x, r.gauss(0, DEFAULTS["error"])))
    return out

def agreement(pairs):
    """Share of situations where two answers match, its 95% range over situations, and the same after removing luck (Cohen's kappa)."""
    if not pairs: return None
    same = [mean(a[i] == b[i] for a, b in pairs) for i in range(N)]; r = random.Random(1); b = sorted(mean(r.choices(same, k=N)) for _ in range(2000))
    def kappa(a, b):
        ca, cb = Counter(a), Counter(b); e = sum(ca[x] * cb[x] for x in ACTIONS) / N ** 2; o = mean(x == y for x, y in zip(a, b)); return (o - e) / (1 - e) if e < 1 else 1.0
    return dict(pairs=len(pairs), agree=round(100 * mean(same), 1), ci=[round(100 * b[50], 1), round(100 * b[1949], 1)], kappa=round(mean(kappa(*p) for p in pairs), 2))

def score():
    runs, bad = {}, []
    for f in sorted(RAW.glob("*.txt")):
        model, name = f.stem.split("__"); a = parse(f.read_text(encoding="utf8"))
        if a and name in prompts(): runs.setdefault(model, {})[name] = a
        else: bad.append(f.name)
    models = {}  # Claude Code also makes a tiny Haiku call of its own, so keep only the model that was asked
    for m, a in runs.items():
        ps = list(combinations(a, 2)); meta = [json.loads(p.read_text()) for p in RAW.glob(f"{m}__*.meta.json")]
        models[m] = dict(runs=len(a), exact=sorted({x for q in meta for x in q["model"] if q["asked_for"] in x}), dates=sorted({q["date"][:10] for q in meta}),
                         mix={x: sum(v.count(x) for v in a.values()) for x in ACTIONS}, all=agreement([(a[x], a[y]) for x, y in ps]),
                         same_wording=agreement([(a[x], a[y]) for x, y in ps if x[0] == y[0]]), other_wording=agreement([(a[x], a[y]) for x, y in ps if x[0] != y[0]]))
    cross = {f"{x} / {y}": agreement([(a, b) for a in runs[x].values() for b in runs[y].values()]) for x, y in combinations(runs, 2)}
    rules = rule_advisers()
    d = dict(situations=N, models=models, between=cross, unreadable=bad, rules=agreement(list(combinations(rules, 2))),
             by_situation=[dict(**q, answers={m: dict(Counter(v[i] for v in a.values())) for m, a in runs.items()}, rules=dict(Counter(v[i] for v in rules))) for i, q in enumerate(situations())])
    (OUT / "ai_study.json").write_text(json.dumps(d, indent=1)); return d

if __name__ == "__main__":
    a = sys.argv[1:] or ["score"]; RAW.mkdir(parents=True, exist_ok=True); PROMPTS.mkdir(exist_ok=True)
    if a[0] == "prompts" or a[0] == "ask":
        for k, v in prompts().items(): (PROMPTS / f"{k}.txt").write_text(v, encoding="utf8")
    if a[0] == "ask":
        with ThreadPoolExecutor(3) as ex:
            for line in ex.map(lambda j: ask(*j), [(m, k, v) for k, v in prompts().items() for m in a[1:]]): print(line, flush=True)
    if a[0] in ("ask", "score"): d = score(); print(json.dumps({k: v for k, v in d.items() if k != "by_situation"}, indent=1))
