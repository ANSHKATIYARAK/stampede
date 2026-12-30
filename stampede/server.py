"""Stampede: python -m stampede.server --lan     (without --lan, only this computer can join)"""
import argparse, csv, io, ipaddress, json, random, secrets, socket, sys, threading, time, webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import segno
from .market import LENGTH, OUTCOMES, START, UNITS, Market, outcome, tally, worst_fall

ROOT = Path(__file__).parent.parent; WEB = Path(__file__).parent / "web"
LOG, SAVED, RESULTS = ROOT / "decisions.csv", ROOT / "saved_game.json", ROOT / "results"
MAX_PLAYERS, MAX_SOLO, SOLO_AGE = 150, 200, 900
PAGES = {"/play": "play.html", "/solo": "play.html", "/evidence": "evidence.html", "/common.js": "common.js", "/style.css": "style.css"}
KINDS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8"}

class Game:
    """lobby -> running -> between -> running -> guess -> reveal"""
    def __init__(s, tick=1.0, url="", log=LOG, saved=None):
        s.lock = threading.RLock(); s.tick = tick; s.url = url; s.log = log; s.saved = saved; s.players = {}; s.reset()

    def reset(s, keep=False):
        with s.lock:
            s.phase = "lobby"; s.round = 0; s.results = []; s.market = None; s.seed = secrets.randbelow(10**6); s.game = secrets.token_hex(4)
            s.order = random.sample([0, 1], 2)  # which market comes first is random, so practice doesn't favour one
            s.shocks = random.sample([18, 26], 2); s.rows = []
            s.players = {k: s.new_player(p["name"]) for k, p in s.players.items()} if keep else {}

    @staticmethod
    def new_player(name): return dict(name=name, past=0.0, guess=None, tips=[])

    def join(s, name):
        name = " ".join("".join(c for c in str(name) if c.isprintable()).split())[:16]
        with s.lock:
            if not name: raise ValueError("Type a name first.")
            if len(s.players) >= MAX_PLAYERS: raise ValueError("This game is full.")
            taken = {p["name"] for p in s.players.values()}; base, i = name, 2
            while name in taken: name = f"{base[:13]} {i}"; i += 1
            k = secrets.token_urlsafe(9); s.players[k] = s.new_player(name)
            if s.phase == "running": s.market.add(k)
            return k

    def remove(s, name):
        """The host can take a name off the big screen."""
        with s.lock:
            for k in [k for k, p in s.players.items() if p["name"] == name]:
                del s.players[k]
                if s.market: s.market.traders.pop(k, None); s.market.orders.pop(k, None)

    def start(s):
        with s.lock:
            if s.phase not in ("lobby", "between"): raise ValueError("A market is already open, or the game has finished.")
            s.market = Market(s.order[s.round], s.seed, shock_at=s.shocks[s.round])
            for k in s.players: s.market.add(k)
            s.round += 1; s.phase = "running"; g = s.game
        threading.Thread(target=s._loop, args=(g, s.round), daemon=True).start()

    def _loop(s, g, n):
        while True:
            time.sleep(s.tick)
            with s.lock:
                if s.game != g or s.round != n or s.phase != "running": return
                s.market.step()
                if s.market.t >= LENGTH: s._close(); return

    def _close(s):
        m = s.market; people = [(k, x) for k, x in m.traders.items() if k in s.players]; one = s.order[s.round - 1]
        for k, x in people: s.players[k]["past"] += m.worth(k) - UNITS * START; s.players[k]["tips"] += x["tips"]
        did = tally([t for _, x in people for t in x["tips"]]); could = sum(did.values()) - did["unable"]
        s.results.append(dict(one=bool(one), prices=[round(p, 2) for p in m.prices], fall=round(worst_fall(m.prices), 1), shock=m.shock_at, people=len(people),
                              traders=len(m.traders), rush=max(b for _, b in m.flow), did=did, could=could, followed=round(100 * did["followed"] / could) if could else None))
        s.rows += [[s.game, s.round, one, i, j, t["advice"], outcome(t)] for i, (_, x) in enumerate(people) for j, t in enumerate(x["tips"]) if t["advice"] != "HOLD"]
        s.phase = "between" if s.round == 1 else "guess"
        if s.round == 2: s._save()

    def _save(s):
        """Every tip and what was done about it. Players are numbers, never names."""
        if s.log and s.rows:
            new = not s.log.exists()
            with s.log.open("a", newline="") as fh: fh.write(s.table(header=new))
        if s.saved and any(r["people"] for r in s.results):
            s.saved.write_text(json.dumps(dict(when=time.strftime("%d %b %Y, %H:%M"), tick=s.tick, length=LENGTH, results=s.results)))

    def table(s, header=True):
        f = io.StringIO(); w = csv.writer(f, lineterminator="\n")
        if header: w.writerow(["game", "round", "one_adviser", "player", "tip", "advice", "outcome"])
        w.writerows(s.rows); return f.getvalue()

    def guess(s, k, n):
        with s.lock:
            s.known(k)
            if n not in (1, 2): raise ValueError("Pick market 1 or 2.")
            if s.phase == "guess": s.players[k]["guess"] = n

    def reveal(s):
        with s.lock:
            if s.phase != "guess": raise ValueError("Play both markets first.")
            s.phase = "reveal"

    def known(s, k):
        if k not in s.players: raise PermissionError("Join again to keep playing.")
        return s.players[k]

    def score(s, k):
        live = s.market.worth(k) - UNITS * START if s.phase == "running" and k in s.market.traders else 0
        return (s.players[k]["past"] + live) / (UNITS * START) * 100

    def board(s): return sorted(((round(s.score(k), 1), k) for k in s.players), reverse=True)

    def secret(s):
        """Both markets with nothing that gives the answer away."""
        return [dict(prices=r["prices"], fall=r["fall"], shock=r["shock"]) for r in s.results]

    def guesses(s):
        g = [p["guess"] for p in s.players.values() if p["guess"]]
        return dict(total=len(g), right=sum(s.order[n - 1] for n in g)) if s.phase == "reveal" else dict(total=len(g))

    def host(s):
        with s.lock:
            m = s.market
            d = dict(phase=s.phase, round=s.round, count=len(s.players), length=LENGTH, tick=s.tick, names=[p["name"] for p in s.players.values()][-40:],
                     board=[[s.players[k]["name"], v] for v, k in s.board()[:6]], url=s.url, first=s.results[0]["fall"] if s.results else None)
            if m: d |= dict(t=m.t, prices=[round(p, 2) for p in m.prices], shock=m.shock_at if m.t > m.shock_at else None)
            if s.phase == "lobby": d["saved"] = bool(s.saved and s.saved.exists())
            if s.phase in ("guess", "reveal"): d |= dict(results=s.results if s.phase == "reveal" else s.secret(), guesses=s.guesses())
            return d

    def player(s, k):
        with s.lock:
            p = s.known(k); b = [x[1] for x in s.board()]; m = s.market
            d = dict(phase=s.phase, round=s.round, name=p["name"], score=round(s.score(k), 1), rank=b.index(k) + 1, count=len(b), length=LENGTH, tick=s.tick)
            if s.phase == "running":
                x = m.traders[k]; d |= dict(advice=x["advice"], tip=len(x["tips"]) - 1, units=x["units"], price=round(m.price, 2), prices=[round(p, 2) for p in m.prices],
                                            left=round((LENGTH - m.t) * s.tick), pending=m.orders.get(k), news=m.shock_at < m.t <= m.shock_at + 10)
            if s.phase == "guess": d |= dict(guess=p["guess"], results=s.secret())
            if s.phase == "reveal": d |= dict(guess=p["guess"], one=s.order.index(1) + 1, did=tally(p["tips"]), results=[dict(**q, one=r["one"]) for q, r in zip(s.secret(), s.results)])
            return d

    def order_from(s, k, side, tip=None):
        with s.lock:
            s.known(k)
            if s.phase == "running": s.market.order(k, side, tip)

class Solo:
    """Practice games on one phone. Each has its own market and is forgotten after 15 minutes; nothing is saved."""
    def __init__(s, tick): s.tick = tick; s.games = {}; s.lock = threading.Lock()
    def new(s, name):
        with s.lock:
            now = time.time(); s.games = {k: v for k, v in s.games.items() if now - v[1] < SOLO_AGE}
            if len(s.games) >= MAX_SOLO: raise ValueError("Too many practice games are running. Try again in a few minutes.")
            g = Game(s.tick, log=None); k = g.join(name); s.games[k] = (g, now); return k
    def get(s, k): return s.games[k][0] if k in s.games else None

class Limit:
    """Each device may do `burst` things at once and `rate` a second after that."""
    def __init__(s, burst, rate): s.burst, s.rate, s.seen, s.lock = burst, rate, {}, threading.Lock()
    def ok(s, who):
        with s.lock:
            now = time.monotonic(); left, last = s.seen.get(who, (s.burst, now)); left = min(s.burst, left + (now - last) * s.rate)
            if len(s.seen) > 5000: s.seen.clear()
            s.seen[who] = (left - 1 if left >= 1 else left, now); return left >= 1

def qr(url):
    b = io.BytesIO(); segno.make(url).save(b, kind="svg", border=2, dark="#10243e", light="#ffffff", omitsize=True); return b.getvalue()

def lab(share, seed):
    """One market with no people in it, next to the same market where every adviser is different."""
    out = []
    for sh in (0, share):
        m = Market(sh, f"lab{seed}")
        while m.t < LENGTH: m.step()
        out.append(dict(prices=[round(p, 2) for p in m.prices], fall=round(worst_fall(m.prices), 1), rush=max(b for _, b in m.flow), shock=m.shock_at))
    return out

def evidence():
    d = {}
    for k in ("summary", "ai_study"):
        try: d[k] = json.loads((RESULTS / f"{k}.json").read_text())
        except (OSError, ValueError): d[k] = None
    return d

def handler(game, solo=None, online=False):
    """online: for a public web link. Only practice games and the evidence page work; there is no big screen and nobody can host."""
    solo = solo or Solo(game.tick); joins, taps = Limit(20, .5), Limit(40, 15)
    def owner(k): return solo.get(k) or game
    class H(BaseHTTPRequestHandler):
        timeout = 15
        def send(s, code, body, kind="application/json", extra=()):
            if not isinstance(body, bytes): body = json.dumps(body).encode()
            s.send_response(code); s.send_header("Content-Type", kind); s.send_header("Content-Length", str(len(body)))
            for a, b in (("Cache-Control", "no-store"), ("X-Content-Type-Options", "nosniff"), ("X-Frame-Options", "DENY"), ("Referrer-Policy", "no-referrer"), *extra): s.send_header(a, b)
            s.end_headers(); s.wfile.write(body)
        def who(s):  # behind a web host every visitor arrives from the same address, so use the one it passes on (only for limits)
            return (online and s.headers.get("X-Forwarded-For", "").split(",")[0].strip()) or s.client_address[0]
        def is_host(s):  # the big screen only works on the computer running the game
            return not online and ipaddress.ip_address(s.client_address[0]).is_loopback and s.headers.get("Host", "").split(":")[0] in ("127.0.0.1", "localhost")
        def guard(s, f):
            try: s.send(200, f())
            except ValueError as e: s.send(400, {"error": str(e)})
            except PermissionError as e: s.send(403, {"error": str(e)})
        def page(s, name): s.send(200, (WEB / name).read_bytes(), KINDS[Path(name).suffix])
        def do_GET(s):
            u = urlparse(s.path); q = {k: v[0] for k, v in parse_qs(u.query).items()}
            if online and u.path in ("/", "/play"):
                s.send_response(302); s.send_header("Location", "/solo"); s.send_header("Content-Length", "0"); return s.end_headers()
            if u.path == "/": return s.page("host.html" if s.is_host() else "play.html")
            if u.path in PAGES: return s.page(PAGES[u.path])
            if u.path == "/api/me": return s.guard(lambda: owner(q.get("k", "")).player(q.get("k", "")))
            if u.path == "/api/evidence": return s.guard(evidence)
            if u.path == "/api/lab":
                if not taps.ok(s.who()): return s.send(429, {"error": "Slow down a little."})
                try: share, seed = float(q["share"]), int(q["seed"]); assert 0 <= share <= 1 and 0 <= seed < 10**6
                except (KeyError, ValueError, AssertionError): return s.send(400, {"error": "Bad request"})
                return s.guard(lambda: lab(share, seed))
            if s.is_host():
                if u.path == "/api/host": return s.guard(game.host)
                if u.path == "/qr.svg": return s.send(200, qr(game.url), "image/svg+xml")
                if u.path == "/api/saved" and game.saved and game.saved.exists(): return s.send(200, game.saved.read_bytes())
                if u.path == "/api/decisions.csv": return s.send(200, game.table().encode(), "text/csv; charset=utf-8", [("Content-Disposition", f'attachment; filename="stampede-{game.game}.csv"')])
            s.send(404, {"error": "Not found"})
        def do_POST(s):
            try:
                n = int(s.headers.get("Content-Length", 0))
                if not 0 <= n <= 2000 or s.headers.get("Content-Type") != "application/json": return s.send(400, {"error": "Bad request"})
                d = json.loads(s.rfile.read(n) or b"{}"); assert isinstance(d, dict)
            except (ValueError, AssertionError): return s.send(400, {"error": "Bad request"})
            who = s.who(); k = str(d.get("k")); host = s.is_host()
            if s.path in ("/api/join", "/api/solo") and not host and not joins.ok(who): return s.send(429, {"error": "Too many tries. Wait a few seconds."})
            if s.path == "/api/join" and not online: return s.guard(lambda: {"k": game.join(d.get("name", ""))})
            if s.path == "/api/solo": return s.guard(lambda: {"k": solo.new(d.get("name") or "You")})
            if s.path in ("/api/order", "/api/guess", "/api/next"):
                if not taps.ok(k if k in game.players or solo.get(k) else who): return s.send(429, {"error": "Slow down a little."})
                g = owner(k)
                if s.path == "/api/order": return s.guard(lambda: {"ok": g.order_from(k, d.get("side"), d.get("tip"))})
                if s.path == "/api/guess": return s.guard(lambda: {"ok": g.guess(k, d.get("market"))})
                if g is not game: return s.guard(lambda: {"ok": g.reveal() if g.phase == "guess" else g.start()})  # practice players run their own game
            if host and s.path == "/api/start": return s.guard(lambda: {"ok": game.start()})
            if host and s.path == "/api/reveal": return s.guard(lambda: {"ok": game.reveal()})
            if host and s.path == "/api/remove": return s.guard(lambda: {"ok": game.remove(str(d.get("name")))})
            if host and s.path == "/api/reset": return s.guard(lambda: {"ok": game.reset(bool(d.get("keep")))})
            s.send(404, {"error": "Not found"})
        def log_message(s, *a): pass
    return H

def lan_ip():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as x:
        try: x.connect(("10.255.255.255", 1)); return x.getsockname()[0]  # picks the network card; sends nothing
        except OSError: return "127.0.0.1"

class Server(ThreadingHTTPServer):
    daemon_threads = True; request_queue_size = 128; allow_reuse_address = sys.platform != "win32"  # on Windows this would let two games share one port
    def handle_error(s, request, who):  # phones drop connections all the time; that isn't an error
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)): super().handle_error(request, who)

def main():
    a = argparse.ArgumentParser(description="Stampede, the shared-advice experiment")
    a.add_argument("--lan", action="store_true", help="let phones on the same network join"); a.add_argument("--port", type=int, default=8100)
    a.add_argument("--tick", type=float, default=1.0, help="seconds per step; 0.6 gives 36-second markets"); a.add_argument("--no-browser", action="store_true")
    a.add_argument("--online", action="store_true", help="for a public web link: practice games and evidence only")
    a.add_argument("--host-ip", default=None, help="override LAN IP shown in QR code (useful if a VPN is active)"); a = a.parse_args()
    ip = a.host_ip or (lan_ip() if a.lan else "127.0.0.1")
    g = Game(a.tick, f"http://{ip}:{a.port}/play", log=None if a.online else LOG, saved=None if a.online else SAVED)
    try: srv = Server(("0.0.0.0" if a.lan or a.online else "127.0.0.1", a.port), handler(g, online=a.online))
    except OSError: raise SystemExit(f"Port {a.port} is already in use. Close the other Stampede window, or add --port {a.port + 1}.")
    if a.online: print(f"Online version on port {a.port}: /solo and /evidence", flush=True); return srv.serve_forever()
    print(f"Big screen: http://127.0.0.1:{a.port}\nPlayers:    {g.url}" + ("" if a.lan else "   (this computer only; add --lan for phones)") + "\nKeep this window open. Press Ctrl+C to stop.", flush=True)
    if not a.no_browser: webbrowser.open(f"http://127.0.0.1:{a.port}")
    try: srv.serve_forever()
    except KeyboardInterrupt: pass

if __name__ == "__main__": main()
