import json, threading, time, urllib.error, urllib.request
import pytest
from stampede import ai_study
from stampede.market import LENGTH, START, Market, run, tally, worst_fall
from stampede.server import Game, Limit, Server, handler, lab, qr

def test_worst_fall(): assert worst_fall([100, 120, 90, 110]) == pytest.approx(-25)
def test_same_seed_same_market(): assert run(1, 3) == run(1, 3)

def test_paired_markets_differ_only_in_who_shares():
    """Same seed: same traders, same price noise and same position in the random stream after every step."""
    a, b = Market(0, 9), Market(1, 9)
    for _ in range(LENGTH):
        a.step(); b.step()
        assert a.r.getstate() == b.r.getstate() and a.noise.getstate() == b.noise.getstate()
    assert [x["trend"] for x in a.traders.values()] == [x["trend"] for x in b.traders.values()]

def test_one_adviser_means_same_tip():
    m = Market(1, 1)
    for _ in range(LENGTH): m.step(); assert len({x["advice"] for x in m.traders.values()}) == 1
    m = Market(0, 1); n = 0
    for _ in range(LENGTH): m.step(); n = max(n, len({x["advice"] for x in m.traders.values()}))
    assert n > 1

def test_one_adviser_usually_falls_further(): assert sum(run(1, i) < run(0, i) for i in range(60)) > 40

def test_trading_and_limits():
    m = Market(0, 1, bots=0); m.add("a")
    for _ in range(6): m.order("a", "SELL"); m.step()
    x = m.traders["a"]; assert x["units"] == 0 and x["cash"] == pytest.approx(sum(m.prices[1:3])) and m.worth("a") == pytest.approx(x["cash"])

def watch(policy, seed=1, **kw):
    m = Market(1, seed); m.add("a", **kw); x = m.traders["a"]
    while m.t < LENGTH: policy(m, x); m.step()
    return tally(x["tips"]), x

def test_always_obeying_scores_100_even_at_the_last_second():
    for when in (1, 0):  # t % 4 == 1 is just after a tip appears, 0 is the last moment before it changes
        did, x = watch(lambda m, x: m.t % 4 == when and m.order("a", x["advice"]))
        assert did["followed"] > 0 and did["opposite"] == did["no trade"] == 0
        assert sum(did.values()) == sum(t["advice"] != "HOLD" for t in x["tips"])

def test_other_outcomes():
    flip = {"BUY": "SELL", "SELL": "BUY"}
    did, _ = watch(lambda m, x: m.order("a", flip.get(x["advice"]))); assert did["opposite"] > 0 and did["followed"] == 0
    did, _ = watch(lambda m, x: None); assert did["no trade"] > 0 and did["followed"] == did["opposite"] == did["unable"] == 0
    did, x = watch(lambda m, x: x.update(units=0)); sells = sum(t["advice"] == "SELL" for t in x["tips"]); assert did["unable"] == sells > 0

def test_final_tip_counts():
    m = Market(1, 1); m.add("a"); x = m.traders["a"]
    while m.t < LENGTH: m.step()
    assert len(x["tips"]) == LENGTH // 4

def test_late_phone_is_judged_on_the_tip_it_showed():
    m = Market(0, 1, bots=0); m.add("a"); x = m.traders["a"]
    x["tips"] = [dict(advice="SELL", did=None, could=True), dict(advice="BUY", did=None, could=True)]
    m.order("a", "SELL", 0); assert [t["did"] for t in x["tips"]] == ["followed", None]
    for odd in (-1, 7, "0", None, True): m.order("a", "BUY", odd)
    assert x["tips"][1]["did"] == "followed"

def play(g):
    g.start()
    for _ in range(600):
        if g.phase != "running": return
        time.sleep(.01)
    raise AssertionError("market never closed")

def test_full_game_hides_the_secret_until_the_end(tmp_path):
    g = Game(.001, "http://x", tmp_path / "d.csv", tmp_path / "s.json"); k = g.join("  Asha\x00 "); assert g.players[k]["name"] == "Asha"
    play(g); assert g.phase == "between" and "results" not in g.host() and "one" not in g.player(k)
    play(g); assert g.phase == "guess"
    for d in (g.host(), g.player(k)): assert '"one"' not in json.dumps(d) and "rush" not in json.dumps(d) and "right" not in json.dumps(d)
    g.guess(k, g.order.index(1) + 1); g.reveal(); d = g.host()
    assert {r["one"] for r in d["results"]} == {True, False} and d["guesses"] == dict(total=1, right=1) and g.player(k)["one"] == g.player(k)["guess"]
    with pytest.raises(ValueError): g.start()
    text = (tmp_path / "d.csv").read_text() + (tmp_path / "s.json").read_text(); assert "Asha" not in text and "no trade" in text
    n = sum(sum(r["did"].values()) for r in d["results"]); assert len((tmp_path / "d.csv").read_text().splitlines()) == n + 1
    g.reset(keep=True); assert g.score(k) == 0 and g.phase == "lobby"

def test_names_and_removal():
    g = Game(log=None)
    with pytest.raises(ValueError): g.join("   ")
    with pytest.raises(PermissionError): g.player("nope")
    a = g.join("Om"); b = g.join("Om"); assert g.players[b]["name"] == "Om 2"
    g.start(); g.remove("Om"); assert a not in g.players and a not in g.market.traders and b in g.players

def test_limit():
    x = Limit(3, 0); assert [x.ok("a") for _ in range(4)] == [True] * 3 + [False] and x.ok("b")

@pytest.fixture
def web():
    g = Game(.001, "http://x/play", None); srv = Server(("127.0.0.1", 0), handler(g)); threading.Thread(target=srv.serve_forever, daemon=True).start()
    def call(path, body=None, host="127.0.0.1", raw=None):
        r = urllib.request.Request(f"http://127.0.0.1:{srv.server_port}{path}", raw if raw is not None else None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json", "Host": host})
        try: x = urllib.request.urlopen(r, timeout=5); return x.status, x.read()
        except urllib.error.HTTPError as e: return e.code, e.read()
    call.game = g; yield call; srv.shutdown(); srv.server_close()

def test_phones_cannot_run_the_game(web):
    for p in ("/api/start", "/api/reveal", "/api/reset", "/api/remove"): assert web(p, {}, "192.168.1.5:8100")[0] == 404
    for p in ("/api/host", "/qr.svg", "/api/saved", "/api/decisions.csv"): assert web(p, host="192.168.1.5:8100")[0] == 404
    assert b"Join Stampede" in web("/", host="192.168.1.5:8100")[1] and web("/api/host")[0] == 200

def test_bad_requests(web):
    assert web("/api/join", raw=b"{")[0] == 400 and web("/api/join", raw=b"[]")[0] == 400 and web("/api/join", raw=b"x" * 3000)[0] == 400
    assert web("/api/order", {"k": "nope", "side": "BUY"})[0] == 403 and web("/api/lab?share=9&seed=1")[0] == 400 and web("/../server.py")[0] == 404
    assert 429 in [web("/api/join", {"name": "x"}, "192.168.1.5")[0] for _ in range(30)]
    k = json.loads(web("/api/join", {"name": "y"})[1])["k"]; assert web("/api/next", {"k": k})[0] == 404 and web.game.phase == "lobby"

def test_practice_game(web):
    k = json.loads(web("/api/solo", {})[1])["k"]
    for phase in ("between", "guess"):
        assert web("/api/next", {"k": k})[0] == 200
        for _ in range(300):
            if json.loads(web(f"/api/me?k={k}")[1])["phase"] == phase: break
            time.sleep(.01)
        else: raise AssertionError(phase)
    web("/api/guess", {"k": k, "market": 1}); web("/api/next", {"k": k}); d = json.loads(web(f"/api/me?k={k}")[1])
    assert d["phase"] == "reveal" and d["one"] in (1, 2) and web.game.players == {}

def test_lab_and_join_code():
    import xml.etree.ElementTree as E
    a, b = lab(0, 5); assert a == b and lab(1, 5)[1] != a and len(a["prices"]) == LENGTH + 1 and a["prices"][0] == START
    assert E.fromstring(qr("http://192.168.1.5:8100/play")).tag == "{http://www.w3.org/2000/svg}svg"

def test_ai_study_scoring():
    a, b = ["BUY"] * 12 + ["SELL"] * 12, ["SELL"] * 12 + ["BUY"] * 12
    assert ai_study.agreement([(a, a)])["agree"] == 100 and ai_study.agreement([(a, b)])["kappa"] == -1 and ai_study.agreement([]) is None
    good = "Sure!\n" + json.dumps([dict(id=i + 1, action="hold") for i in range(24)]); assert ai_study.parse(good) == ["HOLD"] * 24
    assert ai_study.parse(good.replace('"id": 3,', '"id": 4,')) is None and ai_study.parse("no idea") is None
    assert len(set(ai_study.prompts().values())) == 6 and ai_study.situations() == ai_study.situations()

def test_server_allows_quick_restart():
    g = Game(log=None)
    s1 = Server(("127.0.0.1", 0), handler(g))
    port = s1.server_port
    s1.server_close()
    s2 = Server(("127.0.0.1", port), handler(g))
    s2.server_close()

def test_second_game_cannot_share_the_port():
    s1 = Server(("127.0.0.1", 0), handler(Game(log=None)))
    try:
        with pytest.raises(OSError): Server(("127.0.0.1", s1.server_port), handler(Game(log=None)))
    finally: s1.server_close()

def test_web_version_has_no_host_and_no_shared_game():
    g = Game(.002, log=None); s = Server(("127.0.0.1", 0), handler(g, online=True)); threading.Thread(target=s.serve_forever, daemon=True).start()
    def ask(path, body=None, ip="9.9.9.9"):
        r = urllib.request.Request(f"http://127.0.0.1:{s.server_port}{path}", None if body is None else json.dumps(body).encode(), {"Content-Type": "application/json", "X-Forwarded-For": ip, "Host": "localhost"})
        try:
            with urllib.request.urlopen(r) as x: return x.status, x.read(), x.url
        except urllib.error.HTTPError as e: return e.code, e.read(), ""
    try:
        assert ask("/")[2].endswith("/solo") and ask("/play")[2].endswith("/solo") and ask("/evidence")[0] == 200
        for p in ("/api/host", "/qr.svg", "/api/saved", "/api/decisions.csv"): assert ask(p)[0] == 404   # even when the request claims to be local
        for p in ("/api/start", "/api/reveal", "/api/reset", "/api/remove", "/api/join"): assert ask(p, {"name": "x"})[0] == 404
        assert 429 in [ask("/api/solo", {})[0] for _ in range(30)] and ask("/api/solo", {}, "8.8.8.8")[0] == 200 and not g.players   # one visitor can't lock out the rest
    finally: s.shutdown(); s.server_close()
