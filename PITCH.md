# Stampede: pitch practice sheet

The full script is in the speaker notes of the slides. Fill in the [brackets] on the first and last slides.

## Set up (10 minutes before)
1. Connect the laptop and one phone to the same network. A phone hotspot is safest.
2. Start the game: double-click **Start Stampede.bat**
3. Join from the phone and play once. Then press **New players**. This also saves a recorded game you can fall back on.
4. Open the slides in one window and the game in another. Practise switching between them.

## Which version to run
| Your slot | Do this |
|---|---|
| 5 minutes or more | Full version, 60-second markets |
| About 4 minutes | Start from a terminal with `& ".\Start Stampede.bat" --tick 0.6` (36-second markets) and skip the "What changed" slide |
| 3 minutes or less | Play with teammates beforehand. On the day, press **Show the last recorded game** and say it was played earlier. Let judges play afterwards |

## Timing for 5 minutes
| Time | What |
|---|---|
| 0:00 | Cover: the question |
| 0:20 | Many advisers and one adviser |
| 0:45 | Judges join |
| 1:15 | Market 1 |
| 2:20 | Market 2 |
| 3:20 | The room votes on which market had one adviser |
| 3:30 | Press **Reveal**. Pause before you speak |
| 3:45 | What changed |
| 4:00 | Simulation chart |
| 4:15 | How we tested ourselves |
| 4:30 | Real AI models |
| 4:45 | Close |

## If something goes wrong
- **Phones can't join:** switch both to the hotspot and restart the game. If that fails, open `http://127.0.0.1:8100/play` on the laptop and let one judge play there. The 40 simulated traders keep the market moving.
- **The shared adviser does better:** say "One game can go either way, which is why we ran 1,000 markets both ways." Then show the evidence page. Don't hide it.
- **Only one judge plays:** that's fine.
- **Someone types a rude name:** click it in the lobby to remove them.
- **Extra time, or a judge at your table:** open **See the evidence** and let them drag the slider.

## Likely questions
**Is this real AI?** No. The advisers are simple rules that react to price and news, each with some error. That lets us change only one thing: whether advice is shared. We tested real models separately (next answer).

**Didn't you build in the answer?** Partly. Orders that match move prices more, by design. How large the effect is, how fast it grows with sharing, and whether people follow tips are not things we typed in. We changed our settings 22 ways, and the shared adviser was worse on average each time.

**Do real AI assistants give the same advice?** Often, in our small test. We gave four models across two companies — three Claude models (Anthropic) and Google Gemini — the same 24 market moments, six times each. The same model repeated its own tip 75-92% of the time, and even across companies Gemini matched Claude Opus and Haiku 85% of the time, against 48% for our "everyone different" advisers. It is still 24 simulated situations, so it's a first look, not proof. All the raw answers are in the project.

**Isn't this just herd behaviour, which is well known?** Herding is well studied. What we add is a live experiment that isolates one cause, a shared adviser, and lets people feel it.

**How often does the shared adviser do worse?** In 87% of 1,000 paired simulations. On average the worst fall was 16.3% instead of 9.8%, a gap of 6.5 points (95% range 6.2 to 6.8).

**How do you know the comparison is fair?** Each pair uses the same traders and the same random draws. Only who shares an adviser changes, and a test in the code checks this.

**How do you measure obeying?** Every buy or sell tip is scored by the player's first tap while it was showing: followed, opposite or no trade. Tips they couldn't follow are left out.

**Is it realistic?** It is a teaching model. It has one stock, 40 simulated traders and simple rules. It shows a mechanism; it doesn't predict real crashes.

**What data do you store?** Each tip and what the player did, under a player number. No names. It stays on our laptop.

**Who is it for?** Colleges and investor-education groups first, because it needs one laptop and phones.

**Did you use AI to build it?** Answer truthfully: yes, with Claude. Be ready to explain the market model in your own words. Read `stampede/market.py`; it is short.
