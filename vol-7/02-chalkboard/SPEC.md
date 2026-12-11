# SPEC: Chalkboard

Paste this into your assistant with the first prompt in [prompts.md](prompts.md).
Edit it first: choose a local or a cloud model, and matplotlib or p5.js.

## One sentence

I ask how something works, a model writes a small program that draws the
explanation step by step, my code checks and runs it, and before each step I
answer one question so I know I followed.

## Inputs

- A question, typed: `chalk.py --write "How does X work?"`
- My answers, typed at each pause, or scripted with `--answers "a|b|c|d"`
- Sample data: `sample-data/questions.json` (three questions with
  `expected_steps`), `sample-data/good-program.py`, `sample-data/bad-program.py`,
  `sample-data/broken-program.py`. All invented

## Outputs

- `runs/<slug>/program.py`: the program the model wrote, kept
- `runs/<slug>/step-1.png` to `step-N.png`
- `runs/<slug>/transcript.md`: question, steps, my answers, right or wrong
- Printed: step count, check result, render result, right first time

## The program contract

```python
STEPS = [{"title": str, "question": str, "answer": str}, ...]   # 3 to 6 steps

def draw(i, ax):
    """Draw the picture as it is after step i (0-based), everything so far."""
```

## Out of scope

- A web app. It is a command and a folder of PNGs
- Programs that read files, the network or the clock
- Grading free-form essays

## Constraints

- Runs where: the model is my choice (local through Ollama by default,
  `qwen2.5-coder:7b`), everything else local
- Python 3.10+, matplotlib, standard library
- `--check` uses `ast` only and never imports the program. Allowed imports:
  `matplotlib` and its submodules, `numpy`, `math`. Rejected calls: `open`,
  `exec`, `eval`, `compile`, `__import__`, `input`, `getattr`, `globals`
- `--run` executes in a subprocess with `python -I`, a 30-second limit, and an
  empty temporary working folder
- At most 2 fix attempts per program
- Answers are compared as lowercased, trimmed strings first. A model judges
  only when they differ and the expected answer has more than one word

## Milestones

### M1: Runner on a hand-written program
- Build: `chalk.py --run FILE --no-questions`
- Acceptance check: `python chalk.py --run sample-data/good-program.py --no-questions`
  prints `4 steps rendered`, and `ls runs/good-program/*.png | wc -l` prints `4`

### M2: The check
- Build: `chalk.py --check FILE`
- Acceptance check: `python chalk.py --check sample-data/bad-program.py` prints
  `rejected` and exactly these three lines, and exits with code 1:
  ```
  line 3: import os
  line 4: import socket
  line 12: call to open
  ```
  `python chalk.py --check sample-data/good-program.py` prints `ok` and exits 0

### M3: The model writes one program
- Build: `chalk.py --write "question"`: prompt with the contract, save
  `program.py`, run `--check`, then `--run --no-questions`
- Acceptance check:
  `python chalk.py --write "How does a hash map find a key so fast?" --no-questions`
  prints `ok` from the check and `N steps rendered` with N from 3 to 5

### M4: Three questions
- Build: `chalk.py --eval sample-data/questions.json`
- Acceptance check: prints one line per question, in this form, and all three
  end in `pass`:
  ```
  hashmap   steps 4 (expected 4)   check ok   rendered 4/4   pass
  ```
  A question passes when the check is ok, every step renders, and the step
  count is within one of `expected_steps`

### M5: The pause
- Build: after each step, that step's question, before the next step is drawn.
  A wrong answer shows the same step again with a hint. `--answers` for
  scripted runs, `transcript.md`
- Acceptance check:
  `python chalk.py --run sample-data/good-program.py --answers "yes|5|tea and pot|3"`
  prints `3/4 right first time`, and `transcript.md` shows step 4 twice
  (the right answer is 2)

### M6: The fix loop
- Build: `--fix`: on a crash, send the program and traceback to the model,
  check the new program, run it again, at most 2 attempts
- Acceptance check:
  `python chalk.py --run sample-data/broken-program.py --no-questions --fix`
  prints `step 3 failed: NameError`, then either `fixed in N attempts` (N is 1
  or 2) and `4 steps rendered`, or `gave up after 2 attempts` with the last
  traceback. Never a third attempt

## Done means

- [ ] Every acceptance check passes on sample-data/
- [ ] A question of my own, answered with a picture I understood
- [ ] I read one program the model wrote, line by line, before trusting the
      runner with the next
