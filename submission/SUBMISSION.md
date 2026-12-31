# Stampede: hackathon submission

Copy each part into the matching box on the hackmas portal.

**Project name:** Stampede

**Team:** Abliterated

**Tagline:** Everyone is building AI advisers. We show what happens when a whole market listens to one.

## Links
| Field | Link |
|---|---|
| Code | https://github.com/ANSHKATIYARAK/stampede |
| Live demo | https://stampede-5zop.onrender.com (can take a minute to wake up) |
| Video | [stampede_demo.mp4](stampede_demo.mp4) (1 minute 44 seconds, recorded with automated players) |
| Slides | [stampede_slides.pdf](stampede_slides.pdf) |

## Short description
Stampede is a live phone game that shows how shared AI advice can make a market crash harder. Players trade through two short markets. In one, everyone secretly gets the same adviser. Can the room tell which?

## Problem
Millions of people now ask AI about money. If many of them get the same answer, they buy and sell together, and nobody notices because each person only sees their own tip.

## What it does
Players scan a code, join on their phones and trade one stock with tips from an "AI adviser". In one market the advisers differ. In the other, everyone shares one. The room votes on which was which, then the big screen reveals the answer, how far each market fell and how often people followed the tips. A solo version and an evidence page let anyone explore it alone.

## What we found
Across 1,000 paired simulations, the average worst fall was 9.8% with different advisers and 16.3% with one shared adviser. The shared adviser did worse in 87% of pairs. We also gave three Claude models and Google Gemini the same 24 market situations. Each model repeated its own tip 75-92% of the time, and different models matched 68-85% of the time.

## How we built it
Python for the game server and market simulation, and plain HTML, CSS and JavaScript for the screens. The only extra package needed to run it makes the QR code. It includes 26 automated tests, and the simulation code and raw AI answers are in the repo.

## Challenges
Making the comparison fair. Each simulated pair uses the same traders and the same luck, so only the sharing of advice changes. We also had to keep the secret off players' phones until the reveal.

## Limits
This is a teaching model with one stock and invented settings. It shows a mechanism and doesn't predict real crashes. The in-game advisers are simple rules, and the real AI test is small and separate.

## What's next
Run it with student groups, with consent, to study whether people notice when they share advice.

## AI use
Built with Claude (Anthropic) and Google Antigravity (Gemini), covering code, tests, text and design.

**Tags:** AI, Finance, Education, Simulation, Python, JavaScript
