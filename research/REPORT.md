# Does sharing one AI adviser make a simulated market fall further?

Results of the tests in [PROTOCOL.md](PROTOCOL.md), run on 30 December 2026. This is a research note, not a peer-reviewed paper.

## Summary

1. **In our simulated market, yes.** Over 10,000 new paired markets, the average worst fall was 9.8% with different advisers and 16.5% with one shared adviser. The gap was 6.7 points (95% range 6.6 to 6.8), and the shared-adviser market fell further in 88% of pairs.
2. **The direction is robust, but the size is not.** One adviser was worse on average in all 500 random combinations of settings, by 0.9 to 14.1 points. With square-root price impact the gap shrank to 1.8 points. With tips arriving at different moments it was 3.8.
3. **Mostly shared mistakes, not shared style.** Sharing only the mistakes gave a gap of 4.1 points. Sharing only the style gave 1.0.
4. **Real models repeat themselves.** On 72 new situations, three Claude models gave the same tip as themselves 78% to 93% of the time. Our rule-based "different" advisers matched each other 50% of the time.

These results show what happens inside our model. They don't show that shared AI advice has caused, or will cause, a real crash.

## Method

**Market.** One stock, 60 steps, 40 simulated traders holding 0 to 4 shares. Every 4 steps each trader gets a tip (buy, sell or hold) based on the recent price move, any news and the adviser's own error, and follows it with 35% probability. Net orders move the price, which is also pulled back towards a fair value. Bad news arrives at step 20.

**Comparison.** "Different": each trader's adviser has its own style and its own mistakes. "One": all traders get the same tip. Both markets in a pair share the same random draws for luck and for whether each trader follows. The outcome is the worst fall from a previous peak.

**AI answers.** Claude Haiku 5.5, Sonnet 5.6 and Opus 5.6 were asked through Claude Code on 30 December 2026, with no tools and no project files. Each model saw 72 new situations in two wordings and two orders. All 84 calls returned readable answers, saved unedited in `raw/`.

**Ranges** are 95% bootstrap intervals over market pairs, or over situations for the AI answers.

## Market results

| Test | Different | One | Gap in points (95% range) | One worse in | Falls of 15%+ |
|---|---|---|---|---|---|
| **2. Replication, 10,000 pairs** | 9.8% | 16.5% | 6.7 (6.6 to 6.8) | 88% | 1.6% → 71.7% |
| 3. Nobody follows tips | 4.7% | 4.7% | 0 | 0% | 0% → 0% |
| 3. Orders don't move the price | 4.7% | 4.7% | 0 | 0% | 0% → 0% |
| 4. Share only the style | 9.8% | 10.8% | 1.0 (1.0 to 1.0) | 79% | 1.6% → 6.9% |
| 4. Share only the mistakes | 9.8% | 13.9% | 4.1 (4.0 to 4.2) | 83% | 1.6% → 46.0% |
| 6. Tips at different moments | 9.6% | 13.5% | 3.8 (3.8 to 3.9) | 81% | 2.0% → 39.3% |
| 6. Square-root price impact | 9.5% | 11.4% | 1.8 (1.8 to 1.9) | 68% | 0.4% → 13.4% |
| 6. Hold up to 20 shares | 12.1% | 22.0% | 9.9 (9.7 to 10.1) | 80% | 24.9% → 69.2% |
| 6. Advisers ignore trends | 8.0% | 12.9% | 4.9 (4.8 to 5.0) | 89% | 0% → 35.8% |
| 6. Advisers bet against trends | 6.6% | 11.6% | 5.0 (4.9 to 5.0) | 99% | 0% → 11.2% |
| 6. No bad news | 7.8% | 17.1% | 9.2 (9.1 to 9.3) | 96% | 0.5% → 81.3% |
| 6. 1,000 traders (1,000 pairs) | 9.0% | 16.4% | 7.4 (7.1 to 7.6) | 92% | 0.1% → 73.1% |

**Test 1, two versions of the code.** The market was written a second time without reusing the game's code. Average falls differed by 0.07 points in both conditions, within sampling error. The game's own code on 3,000 new seeds gave a gap of 6.7 points (6.5 to 6.8).

**Test 5, how many advisers.**

| Separate advisers | 1 | 2 | 3 | 5 | 8 | 20 | 40 |
|---|---|---|---|---|---|---|---|
| Average worst fall | 16.0% | 14.0% | 12.9% | 11.8% | 11.0% | 10.2% | 9.8% |
| Falls of 15%+ | 65.2% | 43.9% | 32.6% | 20.6% | 11.9% | 4.2% | 1.9% |

Going from one adviser to five removes about two thirds of the extra fall. (The single adviser's style varies between markets here, so its figures differ slightly from test 2.)

**Test 7, all settings changed at once.** One adviser was worse on average in 500 of 500 combinations, each with a 95% range that excluded zero. The middle gap was 5.3 points. In the smallest case (0.9 points) it was worse in only 58.5% of pairs. The gap grew most with price impact, how often people follow tips, and the size of advisers' mistakes.

**Test 8, other measures** (different → one). Falls of 10%+: 43.7% → 85.1%. Falls of 20%+: 0% → 18.9%. Volatility per step: 0.75% → 1.22%. Average largest rise: 12.2% → 20.1%, so shared advice exaggerates rises too.

## AI results

| Test 9: 72 new situations | Same tip | 95% range | Kappa | First test (24 situations) |
|---|---|---|---|---|
| Haiku with itself | 80% | 74 to 86 | 0.69 | 81% |
| Sonnet with itself | 78% | 72 to 84 | 0.62 | 75% |
| Opus with itself | 93% | 88 to 97 | 0.89 | 85% |
| Haiku and Sonnet | 74% | 69 to 80 | 0.59 | |
| Haiku and Opus | 78% | 71 to 84 | 0.65 | |
| Sonnet and Opus | 81% | 75 to 86 | 0.67 | |
| Our "different" advisers | 50% | 47 to 53 | 0.23 | 48% |

Kappa removes agreement expected by luck: 0 is luck, 1 is perfect.

- **Wording matters for Sonnet:** 91% agreement with the same wording, 72% across wordings.
- **Some situations were easy.** All answers from all models matched in 28 of 72. Without those, agreement was 68% (Haiku), 64% (Sonnet) and 89% (Opus), against 48% for our advisers. This check was added after seeing the data.
- **Different models from one company also agree**, so switching between them may add little variety.

**Test 10, one question at a time.** Haiku answered the original 24 situations singly. Those answers matched its batch answers 77% of the time, about as often as batches matched each other (75%). We saw no sign that batching creates the agreement, but 24 situations is a small check of one model.

**Test 11, illustration only.** We gave the simulated advisers one style and enough shared error to agree as often as the real models did. The average worst fall was then 14.8% to 16.1%, and 55.8% to 69.2% of markets fell 15% or more. This assumes that real disagreements behave like our random errors, which we haven't tested.

## Limits

- **Part of the effect is built in.** Orders move the price, so matching orders move it more. The useful findings are the size, what drives it and where it shrinks.
- **Settings are invented**, not fitted to real trading data. There are no market makers or professional traders to buy a dip. Percentages shouldn't be read as real-world forecasts.
- **One company's models**, one day, one style of question. The situations came from our own simulator.
- **No human comparison.** People shown the same situations might agree just as much.
- **The game's advisers are rules**, and no real AI traded in these markets.
- **The plan was not registered publicly.** It was written before these tests, by the same people who had seen the first results.

## Closest related work

Based on abstracts found in a short search. This isn't a full literature review.

- **[Kohli (2026)](https://arxiv.org/abs/2610.37705)** is the closest, and partly disagrees with us. It models AI wealth advice calibrated to real data and reports that index-level tail losses do not rise with model concentration. Synchronised automation drives them, and using more providers doesn't help. Our smaller gap when tips are staggered fits the point about timing. Our adviser-count result points the other way, and a paper must explain why.
- **[Hansen and Lee (2025)](https://arxiv.org/abs/2510.01451)** find that AI agents rely mostly on private information and may herd less than people.
- **[Henning and others (2025)](https://arxiv.org/abs/2502.15800)** find that markets of AI traders price close to fair value, with only muted bubbles.
- **[Lopez-Lira (2025)](https://arxiv.org/abs/2504.10789)** builds a simulated market of AI traders and discusses how prompts can create correlated behaviour.
- **[Qiu and Han (2026)](https://arxiv.org/abs/2604.22818)** study how similar representations among AI traders could create instability.
- **[Kleinberg and Raghavan (2021)](https://doi.org/10.1073/pnas.2018340118)** study the wider problem of many decision-makers using one algorithm.

"Shared AI advice can destabilise markets" is therefore **not a new claim**. A possible contribution is a controlled experiment with real people: do they follow shared advice, notice it, and move the market together? We didn't find one, but that needs a proper search.

## What a paper still needs

1. **People.** Many separate rooms, with the order of the two markets randomised. The room is the unit of analysis, not the player, so one hackathon game is one data point.
2. **Ethics approval and consent before collecting that data.** Game logs from the hackathon shouldn't be used as research data without it.
3. **More AI companies**, several dates, and situations taken from real price histories.
4. **Calibration** of price impact and following behaviour to published estimates.
5. **A public registration** of the plan before the main data is collected.
6. **A full literature review** and a direct comparison with Kohli's model.

## Run it again

```
python -m pip install -r research/requirements.txt
python research/run_market.py     # tests 1 to 8, about 25 seconds
python research/score_ai.py       # tests 9 to 11, from the saved answers
python -m pytest tests
```

`python research/run_ai.py` only asks for answers missing from `raw/`. Live-game check: 120 simulated phones on one computer made about 9,500 requests in a minute with no errors, and 99% were answered within 27 ms. That did not test real phones or Wi-Fi.
