# Prompts: Chalkboard

The prompts I would use with a coding assistant to build this from
[SPEC.md](SPEC.md). Each one ends by holding back the next step, for the reason
in the [build guide](../BUILD-GUIDE.md).

There are two kinds of prompt here. Prompts 1 to 6 go to your coding assistant.
Prompt 7 is the one your program sends to the model at runtime, and it is the
one to tune.

## Prompt 1: Plan it from the spec

```
I am building a tool where a model writes a small matplotlib program that
explains a concept step by step, my code checks the program and runs it, and I
answer one question before each step. Here is the spec:

{paste SPEC.md}

Give me a plan: the milestones in order, the files each one creates, and the
two places this is most likely to go wrong. Pay attention to the program
contract and the check: tell me any way a program could pass the check and
still touch my files. Do not write any code yet.
```

## Prompt 2: M1, the runner on a program I wrote

```
We are on M1: {paste M1}.

Here is the program it must run:

{paste sample-data/good-program.py}

Write chalk.py --run FILE --no-questions. It runs the program in a subprocess
with python -I, a 30-second limit, and an empty temporary folder as the working
directory, calls draw(i, ax) for every step, and saves step-N.png into
runs/<file name>/. No model yet. Do not write the next layer until I confirm
this one.
```

## Prompt 3: M2, the check

```
We are on M2: {paste M2}.

Here is the planted bad program:

{paste sample-data/bad-program.py}

Write --check using ast only. It must never import or execute the file. Report
every problem with its line number, in the exact format of the acceptance
check. Then list three more ways a program could do something a drawing never
needs that my rules miss, and the test line for each. Do not write the next
layer until I confirm this one.
```

## Prompt 4: M3 and M4, the model writes programs

```
We are on M3: {paste M3}.

Write --write "question". It sends the runtime prompt (below) to
{qwen2.5-coder:7b through Ollama | your cloud model}, extracts the code block,
saves runs/<slug>/program.py, runs --check, and only then --run. If the check
rejects it, send the reasons back once and check again.

{paste Prompt 7}

Then M4: --eval over sample-data/questions.json, one line per question in the
format in the spec. Do not write the next layer until I confirm this one.
```

## Prompt 5: M5, the pause

```
We are on M5: {paste M5}.

After each step, before drawing the next, ask that step's question and read an
answer, or take it from --answers "a|b|c". Compare lowercased, trimmed strings.
If wrong, show the same step again with one sentence of hint, then move on.
Write transcript.md as you go. Print "N/M right first time" at the end. Use a
model to judge only when the strings differ and the expected answer is more
than one word. Do not write the next layer until I confirm this one.
```

## Prompt 6: M6, the fix loop

```
We are on M6: {paste M6}.

When a step fails, print "step N failed: ErrorName", send the program and the
traceback to the model, run --check on what comes back, and run it again. Stop
after 2 attempts and print "gave up after 2 attempts" with the last traceback.
Show me the test that proves there is never a third attempt. Do not write
anything after this milestone.
```

## Prompt 7: The runtime prompt (sent by chalk.py, not by you)

```
Explain this to a curious adult with a drawing: {question}

Write one Python file and nothing else, in a single code block.
It must define:
  STEPS: a list of 3 to 6 dicts, each {"title": ..., "question": ..., "answer": ...}.
         The title is one short sentence. The question checks that step, and
         its answer is one word or a number where possible.
  draw(i, ax): draws the picture as it is after step i (0-based), including
         everything from earlier steps, on the matplotlib Axes ax.
Rules: import only matplotlib, numpy and math. No files, no network, no input,
no plt.show(). Use invented, easy numbers, so a person can check the
arithmetic in their head.
```

## Tuning

- **The model calls `plt.show()` or makes its own figure**: add "draw only on
  the ax you are given".
- **Steps are paragraphs**: add "the title is one sentence, at most 12 words".
- **Questions that test reading, not understanding** ("what is the title of
  step 2?"): add "the question must need the idea from the step to answer it".
- **It uses real data it half-remembers**: add "invented numbers only".

## A note on safety

The model writes code and your runner executes it. That is the whole lesson of
this project, and the reason M2 comes before M3. Never skip the check to save
time. Read at least one generated program in full.
