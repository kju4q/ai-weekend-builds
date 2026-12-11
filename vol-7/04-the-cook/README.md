# 04: The Cook

**Status: plan and prompts.** There is no application code in this folder yet.
What is here is the spec, the prompts, and invented sample data, so you can
build it yourself with an assistant using the [build guide](../BUILD-GUIDE.md).
Nothing on this page is a result I measured, because I have not built it.

Tell it once how you eat and what you are avoiding this month. Point your phone
at the fridge. A vision model on your own computer lists what is in there, and
the cook proposes tonight's dinner, says what is missing, and says no to the
thing you said no to, even when you ask for it by name.

| Difficulty | Time | Suggested stack |
|---|---|---|
| Easy-Medium | 3-5h | Python, Ollama with a vision model (qwen2.5vl) and a text model |

## What you will build

- `constraints.json`, written once a month: how you eat, what you avoid, what
  is always in the cupboard
- `see.py photo.jpg`: a local vision model turns a fridge photo into a list
- `cook.py`: filters the list against your constraints in code, asks a model
  for one dinner from what is left, then checks the answer in code before you
  see it
- `--ask "dish"`: says no, and names the items, when the dish needs something
  you are avoiding
- `--compare`: the same fridge with and without your constraints, side by side

## What you will learn

- **Vision models, photo to words**: what a local model gets right in a fridge
  (labels, shapes, colors) and what it invents (the jar it cannot read)
- **Why constraints change the answer**: the same fridge gives a different
  dinner once the cheese is off the table, and `--compare` shows both
- **Rules in code, taste in the model**: "no dairy" is a filter you write, not a
  sentence you hope the model remembers. The model is for the part that needs
  taste: what goes with what
- **Checking a model's answer**: every item the dinner uses must be in the
  fridge or the cupboard. That is a set check, and it catches invented
  ingredients every time

## Prerequisites

- Python 3.10+
- [Ollama](https://ollama.com) with `qwen2.5vl` for photos and any 7B text model
  for the menu (or the same model for both)
- A phone camera and a way to get photos onto your computer (AirDrop, or a
  synced folder)
- No API key needed

## Local vs API

| Part | Runs where |
|---|---|
| Your constraints | A local JSON file |
| Photo to list | 100% local, vision model through Ollama |
| Filtering against constraints | 100% local, plain code, no model |
| Proposing dinner | 100% local, text model through Ollama |
| Checking the proposal | 100% local, plain code |

A photo of your fridge says a lot about you. In this build it never leaves your
machine.

## How it will work

```
constraints.json (once a month)          photo of the fridge
        │                                        │
        │                          see.py: vision model ──> ["spinach", "eggs", "cheddar", ...]
        v                                        │
   avoid, pantry_always  ─────────────>  filter in code
                                         allowed:  spinach, eggs, ...
                                         skipped:  cheddar (dairy)
                                                 │
                                   text model: one dinner from allowed + pantry
                                                 │
                                   check in code: every item used is allowed or pantry,
                                   no avoided item anywhere, missing <= 2
                                       fails? back to the model once, with the reason
                                                 │
                                                 v
                                   tonight.md: dinner, uses, missing, skipped
```

## Build it in steps

The full spec with acceptance checks is in [SPEC.md](SPEC.md). In order:

1. **Filter first, no model.** Read a fridge list, apply `constraints.json`,
   print allowed and skipped. `sample-data/expected.json` says which items each
   fridge must skip.
2. **Propose dinner from the text lists.** `sample-data/fridges/` is five
   fridges written as text, so you can build the cook without a single photo.
3. **The refusal.** `--ask` checks the dish against your avoid list before any
   model call.
4. **Compare with and without constraints.** Fridge 3 is the one where it
   matters most.
5. **Photos last.** Point `see.py` at your own fridge and count by hand what it
   got right and what it made up.
6. **From the phone.** A watched folder: a new photo in, a new `tonight.md` out.

## Verify checklist

- [ ] All five sample fridges skip exactly the items in `expected.json`
- [ ] Five dinners, each using only fridge and cupboard items, none avoided, at
      most two missing
- [ ] `--ask "mushroom pasta with cream and parmesan"` on fridge 3 says no and
      names cream and parmesan, before any model call
- [ ] `--compare` on fridge 3 gives two different dinners, and only the
      unconstrained one uses an avoided item
- [ ] Fridge 5 gets a dinner, not "go shopping": the cupboard is in play
- [ ] On three photos of your own fridge, the list finds at least 80% of what
      you counted, and you have written down everything it invented

## Extend it

- A shopping list for the week from the gaps in five dinners
- Expiry: tell it what you bought on which day, and cook the oldest first
- A second person's constraints in the same kitchen: what can you both eat?
- A month of `tonight.md` files: what did you actually eat?

## Common pitfalls

- **Putting the rules in the prompt only.** "Remember I avoid dairy" works most
  of the time. Most of the time is the problem. Filter in code, then also tell
  the model.
- **Matching names too literally.** "Plain yogurt" is yogurt and "parmesan" is
  dairy. Match on words inside the name, and keep a short list of items per
  avoided group.
- **Forgetting the cupboard.** Fridge 5 looks empty. With rice, garlic and soy
  sauce it is egg fried rice. A cook that ignores `pantry_always` sends you to
  the shop for nothing.
- **Trusting the photo list.** Vision models read labels well and guess at
  everything else. A jar it cannot read still gets a name. Count by hand once,
  so you know its habits.
- **"Creamy" is not "cream" to a word match.** Ask for "creamy pasta" and a
  plain word filter lets it through. Add the forms you actually type to
  its group in `avoid`, or match on the start of each word, and test it with `--ask`.
- **A photo with the door half open.** Half the shelves, half the list. Take
  two photos.

## Files

- [SPEC.md](SPEC.md): paste-ready spec with milestones and acceptance checks
- [prompts.md](prompts.md): the prompts for your coding assistant
- `sample-data/constraints.json`: one invented person's month
- `sample-data/fridges/fridge-1.txt` to `fridge-5.txt`: five fridges as text,
  what a photo would turn into
- `sample-data/expected.json`: what each fridge must skip, and the refusal test

## Made by

[@qendresahhoti](https://instagram.com/qendresahhoti) on Instagram, [@qbuilder](https://tiktok.com/@qbuilder) on TikTok.
