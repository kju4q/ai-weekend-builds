# Vol 7: 5 Builds That Run on Your Own Life (December 2026)

5 projects that start from something you already have: your screen, your
questions, your reading, your fridge, your year. One is built and measured. Four
are plans, with a spec, prompts and sample data, so you can build them with an
assistant using the [build guide](BUILD-GUIDE.md).

| # | Project | Status | Difficulty | Time | What you get |
|---|---------|---|---|---|---|
| 01 | [Focus Dock](01-focus-dock) | Built | Medium | 5-8h | A local model watches your screen and holds the notifications that do not fit what you are doing |
| 02 | [Chalkboard](02-chalkboard) | Plan and prompts | Medium | 4-6h | Ask how anything works and watch a model draw the answer, one checked step at a time |
| 03 | [Reading Map](03-reading-map) | Plan and prompts | Medium | 4-6h | Everything you read as one map, related ideas side by side, the gaps visible |
| 04 | [The Cook](04-the-cook) | Plan and prompts | Easy-Medium | 3-5h | A photo of your fridge becomes tonight's dinner, and it says no to what you said no to |
| 05 | [The Pulse](05-the-pulse) | Plan and prompts | Advanced | Full day | A year of your own timestamps as a spectrum, and the rhythms you did not know you had |

**Built** means the code is in the folder and I ran it: the README has the
numbers from that run, and says plainly which run is still missing. **Plan and
prompts** means a paste-ready spec, the prompts I would use, and invented sample
data, with no application code yet. The times for the plans are estimates.

## Start here: the build guide

[BUILD-GUIDE.md](BUILD-GUIDE.md) is how to turn any of these plans into a
working project with an AI assistant: write the spec first, ask for a plan and
not code, build one milestone at a time, run the acceptance check after each
one, commit what passes, and always run on the sample data before your own.

## Each project teaches a different concept

- **Inference on your own hardware (#1)**: what one call to a local vision model
  costs in seconds and memory, and why a model that fits in RAM is enough for a
  choice between three things.
- **Models that act by writing code (#2)**: the model writes a program, your
  runner checks it and runs it. Every agent works this way.
- **Embeddings (#3)**: meaning as a list of numbers, so "close in meaning" is a
  distance you can compute, cluster and draw.
- **Vision models and constraints (#4)**: a photo becomes words, and rules in
  code change what the model is allowed to answer.
- **The Fourier transform (#5)**: any series is a sum of waves, and the
  transform tells you which waves are in yours.

## Local vs API, at a glance

**#1 Focus Dock** is local only: the model runs in Ollama on your machine, the
code refuses any other host, and no screenshot leaves the laptop. **#5 The
Pulse** has no model and no network at all. **#3 Reading Map** and **#4 The
Cook** are planned local by default, with Ollama for embeddings and vision.
**#2 Chalkboard** can use a local coding model or a cloud one: your choice, and
its README says what the cloud model would see. Each plan has a table saying
which part runs where.

## Pick one

If notifications break every hour you try to work: start with **#1 Focus Dock**.
It is built, and the replay runs without touching your screen.

If you want to see how agents act, small enough to read: **#2 Chalkboard**.

If you save more than you read: **#3 Reading Map**.

If you open the fridge every evening and close it again: **#4 The Cook**.

If you keep data about yourself and have never looked at it as a whole:
**#5 The Pulse**.

## Want an earlier volume?

[Go back to the root](../README.md), where vol 6 through vol 1 are linked.
