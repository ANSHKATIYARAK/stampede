# Stampede: the shared-advice experiment

**[Play it now](https://stampede-5zop.onrender.com)** (it can take a minute to wake up), [watch the demo](submission/stampede_demo.mp4) or [see the slides](submission/stampede_slides.pdf).

What happens when everyone in a market asks the same AI what to do with their money?

Players join on their phones and trade one stock through two one-minute markets, with tips from an "AI adviser".
In one market everyone's adviser is different. In the other, everyone secretly has the same one. The room votes on
which was which, then the big screen reveals the answer, how far each market fell, and how often people obeyed.

![Simulated markets that fell 15% or more, by share of traders using the same adviser](results/chart.svg)

## Start
Install [Python 3.10 or newer](https://www.python.org/downloads/), then:

- **Windows:** double-click `Start Stampede.bat`
- **Mac or Linux:** `sh start.sh`

The first start needs the internet for one small package. After that it works offline. The big screen opens at
http://127.0.0.1:8100 and phones scan the code. They must be on the same Wi-Fi or hotspot, and Windows may ask you to
allow access. Only do this on a network you trust, because traffic is not encrypted.

Options: `--tick 0.6` for 36-second markets, `--port 8200` if the port is taken.

| Page | Who | What |
|---|---|---|
| `/` | The computer running the game | Big screen and host controls |
| `/play` | Phones | Join and trade |
| `/solo` | Anyone | Practise alone. Nothing is saved |
| `/evidence` | Anyone | Try a market yourself, all results, the real-AI test |

**Web version:** `python -m stampede.server --online --port 8100` serves only `/solo` and `/evidence`, so anyone can try Stampede from a
link. The live game with phones and a big screen still runs from a laptop in the room. `render.yaml` holds the settings for hosting it on Render.

## What we found
**In simulation (1,000 markets, each run with different advisers and with one):**

| | Different advisers | One adviser |
|---|---|---|
| Average worst fall | 9.8% | 16.3% |
| Markets that fell 15% or more | 1.7% | 70.2% |

The average gap is 6.5 points (95% range 6.2 to 6.8). The same market fell further with one adviser 87% of the time, so a
single game can go the other way. We changed the settings 22 ways. One adviser was worse on average every time, in
75-94% of pairs.

**With real AI models:** we gave four models across two companies — Claude Haiku 5.5, Sonnet 5.6, Opus 5.6 (Anthropic)
and Google Gemini (Gemini Neon, medium, as named in Antigravity) — the same 24 market moments, six times each. The same model repeated its own tip 75-92% of the time,
and two different models matched 68-85% of the time (including 85% between Google Gemini and Claude Opus/Haiku). Our
rule-based "different" advisers match 48% of the time.

## How it works
```mermaid
flowchart LR
  P[Phones] -- orders and votes --> S[server.py<br>game, scoring, limits]
  S -- price and tip --> P
  S <--> M[market.py<br>40 simulated traders,<br>advisers, price]
  S --> H[Big screen]
  S --> D[(decisions.csv<br>no names)]
  M --> X[experiment.py<br>thousands of markets] --> R[(results/)]
  A[ai_study.py<br>real AI models] --> R
  R --> E[Evidence page]
```
Orders move the price, which also drifts back towards fair value. Bad news arrives partway through. Advisers react to recent
price moves and news, each with some error. They are equally good on average in both markets; only their variety
differs. A seed fixes the traders and all the luck, so a pair of simulated markets differs only in who shares an adviser. In a live game
the bad news comes at a different second in each market, so players can't learn when to expect it.

**How we count obeying.** Each buy or sell tip gets one outcome, decided by the player's first tap while it was on screen:
followed, opposite or no trade. Tips that couldn't be followed (no shares left to sell, or already holding 4) are
counted separately and left out of the percentage. "Wait" tips don't count.

## Reproduce the results
```
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pytest tests
.venv\Scripts\python.exe -m stampede.experiment        (about 15 seconds; writes results/runs.csv, summary.json and chart.svg)
.venv\Scripts\python.exe -m stampede.ai_study score    (re-scores the saved AI answers)
```
Every prompt and unedited AI answer is in `results/ai_prompts` and `results/ai_raw`. To add another AI, paste each prompt
into a new chat, save the reply as `results/ai_raw/gemini__A1.txt` (and so on), then run `score`.

## Deeper tests

[research/REPORT.md](research/REPORT.md) repeats the main result on 10,000 new market pairs and tests where it weakens, with 72 new situations for the AI models. The gap was 6.7 points, close to the 6.5 above. It shrank to 1.8 points under a different price rule, so treat the direction as firmer than the size.

## Limits
- This is a teaching model with one stock and invented settings. It shows a mechanism; it does not predict crashes.
- Matching orders moving the price more is built in. The size of the effect, and how fast it grows, is not.
- The game's advisers are simple rules, not AI products. The real-AI test is separate and does not feed the game.
- That test covers four models from two companies (Anthropic and Google) and 24 situations. Each answer sheet covered all 24 at once. The 48% comparison
  depends on how varied we made our own advisers; it says nothing about human advisers.
- A room of players is not a representative sample.

## Privacy
Names stay in memory on the host computer and are gone when the game closes. `decisions.csv` keeps tips and outcomes under player
numbers. `saved_game.json` keeps the last game's prices and totals for replay. No accounts, no real money, nothing sent online.
The web version asks for no name and saves no games.

## AI assistance
Built with Claude (Anthropic) and audited/extended with Google Antigravity (Gemini): code, tests, text and design. The AI answers in `results/ai_raw` were collected through Claude Code (Anthropic) and Antigravity (Google Gemini).
