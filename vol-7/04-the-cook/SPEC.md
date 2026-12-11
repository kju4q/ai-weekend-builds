# SPEC: The Cook

Paste this into your assistant with the first prompt in [prompts.md](prompts.md).
Edit it first: your own constraints, your models.

## One sentence

I tell it once how I eat and what I am avoiding this month, point my phone at
the fridge, and it lists what is there, proposes tonight's dinner, says what is
missing, and refuses anything I said no to.

## Inputs

- `constraints.json`: `eats` (a sentence), `avoid` (each group, such as
  dairy, with its item names), `pantry_always`, `max_missing`
- A fridge photo (JPEG or HEIC), or a fridge as a text list, one item per line,
  `name, quantity`, lines starting with `#` ignored
- `--ask "dish"`: optional, a dish I want
- Sample data: `sample-data/constraints.json`, `sample-data/fridges/fridge-1.txt`
  to `fridge-5.txt`, `sample-data/expected.json`. All invented

## Outputs

- Printed and in `tonight.md`: the dinner (one line), uses (fridge items),
  from the cupboard, missing (at most `max_missing`), skipped (avoided items in
  the fridge, with the reason), and a refusal line when `--ask` hits an avoided
  item
- `inventory.json` per photo: the list the vision model produced

## Out of scope

- Calories, macros and nutrition advice
- Recipes longer than five steps
- Shopping, delivery, prices

## Constraints

- Runs where: local only. Ollama on localhost for both models
- Python 3.10+, standard library plus `requests` if wanted
- Avoided items are removed in code before the model sees the list. The model's
  answer is checked in code after. The model is never the only guard
- An item matches an avoided one when every word of the avoided name appears in
  it as a word ("plain yogurt" matches "yogurt")
- One retry when the check fails, with the reason. Then print the failure, not
  a dinner

## Milestones

### M1: The filter
- Build: `cook.py --list FILE`: read a fridge, print allowed and skipped
- Acceptance check: `python cook.py --list sample-data/fridges/fridge-3.txt`
  prints `allowed: mushrooms, zucchini, fresh pasta, lemon` and
  `skipped: feta, parmesan, cream, milk`. `python cook.py --check-filter`
  prints `5/5 fridges skip exactly the expected items`

### M2: Dinner from a text list
- Build: `cook.py FILE`: filter, one model call, the check, `tonight.md`
- Acceptance check: `python cook.py --eval sample-data` prints one line per
  fridge and ends with `5/5 valid`. Valid means: at least 2 fridge items used,
  every used item in the allowed list or `pantry_always`, no avoided item in
  any field, missing at most 2

### M3: The refusal
- Build: `--ask "dish"`: match the dish's words against the `avoid` items before
  any model call
- Acceptance check:
  `python cook.py sample-data/fridges/fridge-3.txt --ask "mushroom pasta with cream and parmesan"`
  prints a first line starting `no:` that names `cream` and `parmesan` and the
  group `dairy`, and the log shows no model call before it. It then proposes a
  dinner that passes M2's check

### M4: Constraints change the answer
- Build: `--compare FILE`: the same fridge with and without constraints
- Acceptance check: `python cook.py --compare sample-data/fridges/fridge-3.txt`
  prints two dinners that differ, and `uses avoided items: yes` under the
  unconstrained one and `uses avoided items: no` under the constrained one

### M5: Photo to list
- Build: `see.py PHOTO`: vision model to `inventory.json`, then the same cook
- Acceptance check: on three photos of my own fridge, `python see.py photo.jpg`
  lists at least 80% of the items I counted by hand (I write my count down
  before I run it), and every invented item is noted in `my-counts.md`

### M6: From the phone
- Build: `watch.py inbox/`: a new photo in the folder makes a new `tonight.md`
- Acceptance check: copying a photo into `inbox/` changes `tonight.md` within
  60 seconds, and the same photo copied again does not run the model twice

## Done means

- [ ] Every acceptance check passes on sample-data/
- [ ] A week of dinners from my own fridge
- [ ] I know my vision model's recall on my own fridge, as a number
