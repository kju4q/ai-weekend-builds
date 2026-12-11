# 02: Chalkboard

**Status: plan and prompts.** There is no application code in this folder yet.
What is here is the spec, the prompts, and invented sample data, so you can
build it yourself with an assistant using the [build guide](../BUILD-GUIDE.md).
Nothing on this page is a result I measured, because I have not built it. The
fixture programs in `sample-data/` I did run: the good one draws all four
steps, the broken one fails at step 3.

Ask how anything works. A model writes a small program that draws the
explanation one step at a time, your code checks the program before running
it, and before each new step you get one question, to check you followed the
last one. Get it wrong and you see that step again with a hint.

| Difficulty | Time | Suggested stack |
|---|---|---|
| Medium | 4-6h | Python, matplotlib, a coding model (local through Ollama, or a cloud API) |

## What you will build

- `chalk.py --write "question"`: the model writes `program.py`, a list of steps
  and a `draw(i, ax)` function, to a contract you define
- `chalk.py --check program.py`: reads the program without running it and
  rejects imports and calls a drawing never needs
- `chalk.py --run program.py`: runs it in a separate process with a time limit,
  saves `step-1.png`, `step-2.png` and so on, and asks you one question before
  each step
- A fix loop: when the program crashes, the traceback goes back to the model
  once, and the fixed version is checked again before it runs
- `transcript.md`: the question, every step, what you answered and whether it
  was right

## What you will learn

- **The model writes code and you run it**: that is how every agent acts. It
  never touches the world directly, it hands you a program and your runner
  decides whether to execute it
- **A contract beats a prompt**: `STEPS` and `draw(i, ax)` are the interface.
  The model can be creative inside it, and your runner never has to guess
- **Checking code before running it**: parsing a program with `ast` and
  refusing `import os` is ten lines. It is the same idea as an agent's
  permission system, small enough to read
- **Errors as input**: a traceback sent back to the model is how agents
  recover, and a limit on retries is how they stop

## Prerequisites

- Python 3.10+, `pip install matplotlib`
- A model that writes Python well. Local: `ollama pull qwen2.5-coder:7b` (about
  5 GB). Cloud: any coding model with an API key
- No other services

## Local vs API

| Part | Runs where |
|---|---|
| Writing the program | Your choice: a local coding model through Ollama, or a cloud API |
| Checking the program | 100% local, `ast`, no model |
| Running it and drawing | 100% local, a subprocess with a time limit |
| Judging your answer | 100% local string match first. A model only when the answer is free text |
| Transcript | 100% local, markdown |

If you use a cloud model, what it sees is your question and, in the fix loop,
the program and its traceback. Nothing about you.

## How it will work

```
"How does a hash map find a key so fast?"
   │
   v
model ──> program.py:   STEPS = [{title, question, answer}, ...]
   │                    def draw(i, ax): ...   (the picture after step i)
   v
--check: ast walk. imports only matplotlib, numpy, math. no open, exec, eval,
         __import__, compile, input. Rejected? Back to the model with the reason.
   │
   v
subprocess, 30 s limit, empty working folder ──> step-1.png ... step-N.png
   │            crashed? traceback ──> model, once ──> --check again
   v
for each step:  show step i  ──>  ask STEPS[i].question  ──>  your answer
                right: next step.  wrong: show step i again, with a hint
```

## Build it in steps

The full spec with acceptance checks is in [SPEC.md](SPEC.md). In order:

1. **Run the hand-written program first.** `sample-data/good-program.py` is
   what the model should produce for the hash map question. Write the runner
   against it before any model exists, so the runner is right on a program you
   can read.
2. **Write the check.** `sample-data/bad-program.py` has three planted
   problems on lines 3, 4 and 12. Your check must name all three and run none
   of it.
3. **Let the model write programs.** One question first, then all three in
   `sample-data/questions.json`.
4. **Add the pause.** One question before each new step, and a second look at
   the step when the answer is wrong.
5. **Add the fix loop.** `sample-data/broken-program.py` crashes at step 3 on
   purpose. The model gets one try to fix it.

## Verify checklist

- [ ] The hand-written program renders 4 PNGs with no model involved
- [ ] `bad-program.py` is rejected with all three line numbers, and never runs
- [ ] Each of the three sample questions gets a program that passes the check,
      renders, and has a step count within one of `expected_steps`
- [ ] Scripted answers with one wrong give `3/4 right first time` and show that
      step twice
- [ ] `broken-program.py` is fixed in one attempt or the runner gives up
      cleanly after two
- [ ] A program that loops forever is killed at 30 seconds

## Extend it

- p5.js instead of matplotlib: the same contract as a JavaScript file, run in a
  page, with the check done on the source before you load it
- Animate between steps instead of redrawing
- Let the model choose the check question after seeing your wrong answer
- Keep every program it wrote and every answer you got wrong: a record of what
  you found hard

## Common pitfalls

- **Running the program in your own process.** One `import os` and it has your
  files. Always a subprocess, always a time limit, always the check first.
- **A check that only reads imports.** `__import__("os")` and `open()` need no
  import line. Walk the calls too.
- **Letting the model fix forever.** Two attempts, then stop and show the
  traceback. An agent that never gives up spends your afternoon.
- **Judging answers with a model when a string compare works.** "5" is "5".
  Use the model only for answers in words.
- **Steps that redraw from nothing.** `draw(i, ax)` draws the picture after step
  i, everything so far, so a wrong answer can show one step again on its own.

## Files

- [SPEC.md](SPEC.md): paste-ready spec with milestones and acceptance checks
- [prompts.md](prompts.md): the prompts for your coding assistant
- `sample-data/questions.json`: three questions, the steps each needs, and an
  example check question
- `sample-data/good-program.py`: the hash map explanation, written by hand
- `sample-data/bad-program.py`: three planted problems the check must catch
- `sample-data/broken-program.py`: the good program with one planted crash

## Made by

[@qendresahhoti](https://instagram.com/qendresahhoti) on Instagram, [@qbuilder](https://tiktok.com/@qbuilder) on TikTok.
