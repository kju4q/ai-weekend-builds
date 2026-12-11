# Prompts: The Cook

The prompts I would use with a coding assistant to build this from
[SPEC.md](SPEC.md). Each one ends by holding back the next step, for the reason
in the [build guide](../BUILD-GUIDE.md).

## Prompt 1: Plan it from the spec

```
I am building a local tool that reads my fridge (from a photo, or a text list),
filters it against what I am avoiding this month, and proposes tonight's
dinner with a local model. Here is the spec:

{paste SPEC.md}

Give me a plan: the milestones in order, the files each one creates, and the
two places this is most likely to go wrong. Tell me where a model's answer
could break my constraints even after the filter, and how the check catches
it. Do not write any code yet.
```

## Prompt 2: M1, the filter, no model

```
We are on M1: {paste M1}.

Here is my constraints file and one fridge:

{paste sample-data/constraints.json}
{paste sample-data/fridges/fridge-3.txt}

Write cook.py --list and --check-filter (which runs all five fridges against
sample-data/expected.json). An item is avoided when every word of an
item in any avoid group appears in its name. No model calls. Do not write the next
layer until I confirm this one.
```

## Prompt 3: M2, dinner and the check

```
We are on M2: {paste M2}.

Send the allowed items, pantry_always and the "eats" sentence to a local model
through Ollama and ask for JSON: dinner, uses, from_cupboard, missing. Then
check it in code: every item in uses is in the allowed list, every item in
from_cupboard is in pantry_always, no avoided word appears anywhere in the
answer, missing has at most max_missing items. On failure, send the reason
back once. Write --eval that runs all five sample fridges and prints one line
each. Do not write the next layer until I confirm this one.
```

## Prompt 4: M3 and M4, the refusal and the comparison

```
We are on M3 and M4: {paste M3 and M4}.

--ask checks the dish's words against the avoid groups before any model call and
prints "no: <items> (you are avoiding <group> this month)", then proposes a
dinner the normal way. --compare runs the same fridge twice, with constraints
and with an empty avoid list, and says under each whether it uses an avoided
item. Show me where in the log I can see that --ask made no model call before
refusing. Do not write the next layer until I confirm this one.
```

## Prompt 5: M5, photo to list

```
We are on M5: {paste M5}.

Write see.py PHOTO: send the photo to qwen2.5vl through Ollama and ask for a
JSON list of food items with a rough quantity, then hand the list to the same
cook. Before I run it on my fridge, tell me the three kinds of mistakes a
vision model makes on a fridge photo, and how I should count by hand so the
recall number is fair. Do not write the next layer until I confirm this one.
```

## Prompt 6: M6, from the phone

```
We are on M6: {paste M6}.

Write watch.py: poll a folder every 5 seconds, run see.py and cook.py on each
new photo, write tonight.md, and remember a hash of every photo it has done so
a copy of the same photo does not run the model again. Do not add anything
after this milestone.
```

## Tuning

- **The model "helpfully" adds cheese back**: this is why the check exists. If
  it keeps happening, add the avoided items to the prompt as "never use", and
  keep the check.
- **Dinners need four things from the shop**: add "at most 2 missing, and
  prefer a dinner with none".
- **It ignores the cupboard**: put `pantry_always` first in the prompt, and say
  "these are always available".
- **The photo list names things that are not there**: ask for a confidence per
  item and drop the low ones, then measure recall again.

## A note on privacy

None of these prompts need a photo of your kitchen. Build on the text lists in
`sample-data/`, and only point the vision model at your own fridge on your own
machine.
