# Prompts: Focus Dock

The prompts I would use with a coding assistant to build this from
[SPEC.md](SPEC.md). Each one ends by holding back the next step, for the reason
in the [build guide](../BUILD-GUIDE.md).

## Prompt 1: Plan it from the spec

```
I am building a macOS tool that takes a screenshot every 30 seconds, asks a
local vision model (Ollama, qwen2.5vl) what I am doing, and holds notifications
that do not fit that mode until the mode changes. Here is the spec:

{paste SPEC.md}

Give me a plan: the milestones in order, the functions each one adds to
dock.py, and the two places this is most likely to go wrong. Tell me what you
would change in modes.json and why. Do not write any code yet.
```

## Prompt 2: M1, the queue with no model

The queue is the part you can get completely right before a model is involved.
Do it first, so that every later bug is the model's or the screen's.

```
We are on M1 from the spec: {paste M1}.

Write the Dock class and a --selftest that feeds it a scripted list of modes
and notifications. The selftest must cover: an allowed app passes, a
disallowed one is held, one disagreeing frame does not change the mode, a
change to resting releases everything held in one batch, and an answer that
matches no activity changes nothing. No Ollama, no screenshots. Do not write
the next layer until I confirm this one.
```

## Prompt 3: M2, one classification, measured

```
We are on M2: {paste M2}.

Write classify(image_path, modes, model, host). It sends one image to Ollama on
localhost at temperature 0 and returns the activity the model named and the
mode that activity belongs to in modes.json. The prompt lists the activities,
never the mode names. Then write --eval DIR that runs it on DIR/labels.csv and
prints each result, accuracy, a confusion table, seconds per call (first call
separately) and what Ollama reports for memory at /api/ps.

Before I trust any timing: tell me how to make sure the model has not seen an
image before. Do not write the next layer until I confirm this one.
```

## Prompt 4: Read the misses before you change anything

Run this after the first `--eval`. It is the prompt that took mine from 70% to
97%.

```
Here is my --eval output on 30 labeled screens:

{paste the output}

For each miss, tell me whether the model failed to see what is on the screen or
failed to map what it saw to my mode. Give me one experiment per miss that
tells those two apart (for example, ask it to describe the screen in one
sentence). Do not change the prompt or modes.json yet.
```

## Prompt 5: M3, keep yourself honest

```
I changed the activity list after reading the misses on my 30 labeled screens,
so my accuracy on them is now optimistic. Here is modes.json:

{paste modes.json}

Suggest six screens that are on none of these activity lists, two per mode,
that a real person would have open. I will render them, label them before I run
anything, and score them once. Do not suggest changes to modes.json.
```

## Prompt 6: M4 to M6, the loop

```
We are on M4: {paste M4}.

Write the run loop: screenshot or --source folder, classify, feed the Dock,
read new notifications from --feed and output/inbox.jsonl, print PASS, HOLD and
RELEASE lines, persist output/held.json every tick, and write
output/summary.json at the end. --dry-run never calls osascript. The only
network call is to localhost, and the code exits if --host is anything else.
Do not write the next layer until I confirm this one.
```

## Tuning

- **It forces JSON output to the mode names**: add "the model names an
  activity, code picks the mode. The model never sees the word resting."
- **It reaches for a cloud vision API**: add "localhost only. The code refuses
  any other host."
- **It wants to read the macOS notification database**: add "only notifications
  that go through my own queue. No private APIs."
- **It shrinks the image to speed things up**: ask it to measure that first. On
  my machine 512 and 1024 pixels took the same time.

## A note on privacy

Screenshots of your screen are your email, your messages and your bank. None of
these prompts need one. Paste eval output and code, never a screenshot of your
own screen into a cloud assistant.
