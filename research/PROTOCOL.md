# Test plan, written 30 December 2026 before these tests were run

We had already seen the first results (1,000 paired markets, 24 situations with three Claude models). Those count as **exploratory**.
Everything below uses new random seeds or new situations, and every result is reported, including the ones that go against us.

**Main question.** Does sharing one adviser make the worst fall in a simulated market larger than having different advisers?

| # | Test | What would count against us |
|---|---|---|
| 1 | Second implementation of the market, written separately with numpy, compared with the game's | The two disagree by more than sampling error |
| 2 | Replication: 10,000 new pairs | The 95% range of the average gap includes zero |
| 3 | Controls where no effect should appear: nobody follows tips; orders don't move the price | A gap appears anyway, which would mean a bug |
| 4 | Which part matters: shared mistakes, or everyone having the same style? | The gap comes only from style, so "shared advice" is the wrong explanation |
| 5 | How many advisers are enough: 1, 2, 3, 5, 8, 20, 40 | No steady improvement with more advisers |
| 6 | Different market rules: tips at different moments, square-root price impact, larger holdings, advisers who bet against trends | The gap shrinks to nothing or reverses. We expect it may for some |
| 7 | 500 random combinations of all settings at once, each 50% to 150% of its default | One adviser is not worse on average in a sizeable share |
| 8 | Other measures: falls of 10% and 20%, volatility, largest rise | Only our chosen 15% measure shows the effect |
| 9 | Real AI: three Claude models on 72 new situations, four answer sheets each | Same-model agreement falls to the level of our "different" advisers |
| 10 | Does asking 24 questions at once distort the AI answers? Haiku asked one at a time | Single answers agree much less than batch answers |
| 11 | Illustration: set our advisers to agree as often as the real models did, then rerun the market | None. Reported as an illustration, not evidence |

Ranges are 95% bootstrap intervals over seeds (markets) or over situations (AI answers).
