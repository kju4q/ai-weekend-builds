# 01: Focus Dock

The model could see what was on screen and still got the mode wrong, until it
named the activity first and let the code map activities to modes: 70% to 97%
on the same 30 screens.

A vision model on your own laptop looks at your screen every thirty seconds and
decides what you are doing: building, writing or resting. Notifications that do
not belong to that mode wait in a queue. When the mode changes, the ones the new
mode allows arrive together, as one batch. No screenshot leaves the machine.

| Difficulty | Time | Suggested stack |
|---|---|---|
| Medium | 5-8h | Python (standard library only), Ollama, qwen2.5vl, macOS |

**What I measured, and what I did not.** I built it and ran it on my machine: the
classifier on 30 labeled screens and on 6 held-out ones, and the whole loop
(screenshot, classify, hold, release) replaying those screens with a feed of 15
notifications. I have not yet run it against my live screen. The terminal I
built it in had no Screen Recording permission, so `screencapture` failed, and I
shipped without the 20-minute live run rather than make numbers up. Every number
below comes from the runs that did happen. The transcripts are in
`sample-data/eval-run.txt` and `sample-data/replay-run.txt`.

The setup: a MacBook Pro with an Apple M2 Pro and 16 GB of memory, macOS 26.6.2,
Ollama 0.40.3, `qwen2.5vl` (8.3 billion parameters, 4-bit Q4_K_M, 6.0 GB on
disk), Python 3.9.6.

| What | Number |
|---|---|
| Accuracy, 30 labeled screens, first prompt | 21 of 30 (70%) |
| Accuracy, 30 labeled screens, shipped prompt | 29 of 30 (97%) |
| Accuracy, 6 held-out screens I never tuned on | 5 of 6 |
| Seconds per classification, first call with the model not loaded | 14.0 (eval), 9.9 (replay) |
| Seconds per classification after that, median | 7.45 (eval), 7.56 (replay) |
| Slowest classification | 8.12 |
| The same image a second time | 0.1 |
| Memory: the model, as Ollama reports it, all of it on the GPU | 6.82 GB |
| Memory: Ollama's processes, resident, peak | 7.06 GB |
| Memory: `dock.py` itself, peak | 21 MB |

The 5-minute replay, 30 screens at one every 10 seconds, 15 notifications:

| Screens | Mode changes | Passed at once | Held | Released in one batch | Still held at the end |
|---:|---:|---:|---:|---:|---:|
| 30 | 2 | 9 | 6 | 3 | 3 |

One screen in that replay was misread (the README in a code editor, called
building while I was writing). The mode did not flip, because a change needs two
frames in a row that agree.

## What you'll build

- `dock.py`: the loop. Screenshot with `screencapture`, shrink it with `sips`,
  ask the local model which of 26 concrete activities is on screen, map that
  activity to a mode in code, and pass, hold or release notifications
- `modes.json`: the three modes, the activities that belong to each, and which
  apps may interrupt each one
- `--dry-run`, which prints `PASS`, `HOLD` and `RELEASE` lines and never posts a
  notification
- `--eval`, which scores the classifier against a folder of labeled screens and
  prints accuracy, a confusion table, seconds per call and memory
- `--notify APP TEXT`, which puts a notification into the queue from any script

## What you'll learn

- **Inference on your own hardware**: what one call to a local model costs in
  seconds and memory, and which part of the call is the expensive one
- **Why a model that fits in RAM is enough**: picking one of three modes does not
  need a frontier model. An 8-billion-parameter model at 4 bits fits in 6.8 GB
  and does it in 7.5 seconds, and nothing goes over the network
- **Asking a small model the easy question**: it could describe every screen and
  still got the mode wrong. Asking it what the window is, and grouping in code,
  took accuracy from 70% to 97%
- **Measuring honestly**: a held-out set, and a cache that makes repeated
  timings look more than ten times faster than they are

## Prerequisites

- macOS (it calls `screencapture`, `sips` and `osascript`)
- Python 3.9+. Standard library only, no `pip install`
- [Ollama](https://ollama.com) and the model: `ollama pull qwen2.5vl` (6.0 GB)
- 16 GB of memory. The model takes 6.8 GB of it while loaded
- Screen Recording permission for your terminal, for the live loop only: System
  Settings > Privacy & Security > Screen & System Audio Recording. The eval and
  the replay do not need it
- No API key. Not optional, not needed, not supported

## Local vs API

| Part | Runs where |
|---|---|
| Screenshots | 100% local, `screencapture`, deleted after each call unless you pass `--keep` |
| Classification | 100% local, Ollama on `localhost`. `dock.py` refuses any other host |
| The queue | 100% local, `output/held.json` and `output/inbox.jsonl` |
| Notifications | 100% local, `osascript`, and only without `--dry-run` |

Nothing leaves the machine. The only network call in `dock.py` goes to
`localhost:11434`, and `check_local()` exits if you point it anywhere else.

## How it works

```
every 30 s
   │
   ├── screencapture -x  ──>  sips: longest side 1024 px, JPEG
   │
   ├── Ollama, qwen2.5vl: "which one of these best describes the main window?"
   │      code editor, terminal, ... document being written, ... video, game, recipe ...
   │      answer: "game"
   │
   ├── modes.json: game -> resting          (the model names it, code groups it)
   │
   ├── two frames in a row agree?  ──no──> keep the old mode
   │          │ yes, and it is a new mode
   │          v
   │      RELEASE every held notification the new mode allows, as one batch
   │
   └── new notifications (from --feed or --notify):
          app allowed in this mode?  yes ──> PASS (macOS notification)
                                     no  ──> HOLD (output/held.json)
```

The three modes and who may interrupt them, from `modes.json`:

| Mode | Allowed through | Everything else |
|---|---|---|
| building | Calendar, Build | held |
| writing | Calendar | held |
| resting | everything | nothing is held, the queue empties |

## Build it

### Step 1: Check the queue logic, no model needed

```
python3 dock.py --selftest
```

Holds, passes, a one-frame blip that must not change the mode, a release on
resting, and the activity-to-mode mapping. It prints `selftest ok`.

### Step 2: Get the model

```
ollama pull qwen2.5vl
```

6.0 GB. If you have 8 GB of memory, try a smaller vision model with `--model` and
run step 3 to see what it costs you in accuracy.

### Step 3: Score it on the 30 labeled screens

```
python3 dock.py --eval sample-data
```

`sample-data/screens/` holds 30 invented screens, 10 per mode, and
`sample-data/labels.csv` says which mode each one is. I wrote every screen to be
one mode, so the labels are mine, made at the same time as the screens. My run
printed `accuracy 29/30 = 97%`, a first call of 14.0 seconds (that includes
loading the model) and a median of 7.45 after. The whole transcript is in
`sample-data/eval-run.txt`.

Then the six it was never tuned on:

```
python3 dock.py --eval sample-data/holdout
```

A REST client, vim on a Dockerfile, a wiki edit, a screenplay, a podcast player
and a page of football scores. None of those is on the activity list. Mine
printed `accuracy 5/6 = 83%`.

### Step 4: Run the whole loop on the replay

```
python3 dock.py --dry-run --source sample-data/screens --every 10 --minutes 5 --feed sample-data/notifications.jsonl
```

`--source` replays a folder in name order instead of your screen: 10 building
screens, then 10 resting, then 10 writing. `--feed` drips 15 invented
notifications in, one every 18 seconds. You see each frame's mode and the
activity the model named, every `HOLD` and `PASS`, and the moment the three held
ones come out together. Compare yours with `sample-data/replay-run.txt`.

### Step 5: Watch your own screen, dry run

```
python3 dock.py --dry-run
```

One screenshot every 30 seconds, nothing posted. If it prints
`screencapture failed`, your terminal needs Screen Recording permission (see
Prerequisites), and you must quit and reopen the terminal after granting it.
From another terminal, send it something to hold:

```
python3 dock.py --notify Messages "are you coming saturday?"
```

### Step 6: Turn it on

```
python3 dock.py
```

Same loop, and now `PASS` posts a real macOS notification, and a release posts
one that says how many waited and from which apps. Leave it for 20 minutes and
read `output/summary.json`: screenshots, mode changes, held, released, seconds
per call and memory. Those are the numbers this README is still missing.

## Verify it works

- [ ] `python3 dock.py --selftest` prints `selftest ok`
- [ ] `python3 dock.py --eval sample-data` prints an accuracy of at least 27/30
- [ ] `python3 dock.py --eval sample-data/holdout` prints at least 4/6
- [ ] The replay in step 4 ends with `screenshots 30`, `held 6`, `released 3`
- [ ] `python3 dock.py --dry-run` prints one line per screenshot with a mode,
      or exits with the Screen Recording message
- [ ] With a video playing, a `--notify` from Messages passes. While you are in
      your code editor, it is held, and it comes out when you open the video
      again
- [ ] `output/` holds no screenshots unless you passed `--keep`

## What the run taught me

Every item below is something I saw in these runs, not a general lesson I looked
up.

**It could see the screen and still got the mode wrong.** My first prompt gave
the model the three mode names, a description of each, and forced the answer to
one of the three. It got 21 of 30. Eight of the ten resting screens came back as
writing or building, the chess game among them. Asked "describe this screen in
one sentence", it said: "a chess game in progress with the first two moves made,
and it is now the player's turn". Seeing was never the problem. Mapping a chess
game to the word "resting" was. With the JSON constraint off it answered
"watching", "reading", "shopping": words from my descriptions, not mode names.

**So I asked it the easy question.** The shipped prompt lists 26 concrete
activities (code editor, terminal, document being written, video, game, recipe)
and asks which one is on screen. `modes.json` decides that a game is resting.
29 of 30. The small model is good at naming what it sees and bad at my
categories, so the categories live in code.

**That 97% flatters it.** I chose the activity list while looking at the
failures on those same 30 screens, and I wrote the screens. That is why the six
held-out screens exist: apps that are on no list, scored once, never tuned on.
5 of 6. The miss was a page of football scores, which it called a "browser
developer console". A closed list pushes anything new onto its nearest item, and
the nearest item can be wrong. Six screens is too few for a percentage. "Most of
the time on apps it has not seen" is the honest claim.

**The one miss on the 30 is my label, not its eyes.** A README open in a code
editor: I labeled it writing, it said "code editor", which is true. Whether that
is building or writing is a choice in `modes.json`, and no model can make it for
you.

**The cache fooled me twice.** My first timing test said a call took 0.64
seconds. It was 7.4. Those images had been through the model minutes earlier,
and the same image a second time comes back in 0.1 seconds. The same mistake
made me think the JSON constraint cost six seconds a call. On images the model
had never seen, with and without it, both took about 7.4. Time a model on inputs
it has not seen.

**Shrinking the screenshot did not make it faster.** 512, 768 and 1024 pixels
all became 1224 tokens of prompt and took between 7.4 and 8.7 seconds, with no
trend by size, because Ollama
resizes the image to the model's own size before it looks. Shrinking still makes
the request smaller. It just is not the speed knob.

**A model that fits in RAM is enough.** 6.82 GB of a 16 GB laptop, 7.5 seconds
for a call every 30 seconds, so the GPU is busy a quarter of the time. For a
choice between three modes that is plenty, and the screenshot of your inbox
never goes to anyone's server. The things that broke were the prompt, a label
and the cache, and a bigger model fixes none of them.

**Two frames in a row was worth it.** In the replay the README screen arrived in
the middle of writing and the model said building. Without the confirm rule that
is two mode changes and a wrong release. With it, the mode never moved.

## What it does not do

macOS gives no public way for one app to hold another app's notifications. So
Focus Dock holds what goes through its own queue: the `--feed` file,
`--notify`, or any script that appends a line to `output/inbox.jsonl`. It does
not intercept Mail or Messages by itself. The first item in Extend is how to get
that, using Focus modes.

## Extend it

**The Focus modes version, which catches Mail and Messages.** The local queue
only holds what is sent through it. To hold real notifications, let macOS do
the holding: make a Focus mode for building and one for writing in System
Settings, each with its own allowed apps, then one Shortcut per mode. Each
Shortcut needs two actions: **Set Focus** to turn the other Focus off, then
**Set Focus** to turn this mode's Focus on until turned off (the resting
Shortcut only turns Focus off). `dock.py` then runs `shortcuts run "Building"`
on each mode change, macOS holds Mail and Messages while the Focus is on and
shows them when it turns off, and your queue becomes a log of what happened.

- Run your own 20-minute live session with `--keep`, label the screenshots by
  hand, and run `--eval` on them. That is the accuracy number that matters
- Add a fourth mode, such as meeting, with its own activities
- Try a smaller vision model with `--model` and compare accuracy and seconds on
  the same 30 screens
- Skip the model call when the screen has not changed: compare the shrunk JPEG
  to the last one first

## Common pitfalls

- **`could not create image from display`.** The terminal has no Screen
  Recording permission. Grant it, then quit and reopen the terminal. A new tab
  is not enough.
- **Timing a model on images it has already seen.** Ollama caches them, and the
  second time is about seventy times faster. Unload the model first
  (`curl localhost:11434/api/generate -d '{"model":"qwen2.5vl","keep_alive":0}'`)
  and use fresh images.
- **Writing modes as categories for the model.** It names things well and sorts
  them badly. Give it things to name.
- **Tuning on your test set.** If you change `modes.json` after reading the
  misses, your 30-screen number goes up and means less. Keep a held-out folder.
- **A slow first call.** The first call loads 6.8 GB into memory: 14 seconds on
  my machine. `keep_alive` is 15 minutes, so a 30-second loop keeps it loaded.
- **Leftover held notifications.** `output/held.json` survives a restart on
  purpose. Delete it to start empty.

## Files

- `dock.py`: the loop, the classifier, the queue, `--eval`, `--notify` and
  `--selftest`
- `modes.json`: modes, activities, and who may interrupt each mode
- [SPEC.md](SPEC.md): the spec this was built from, with acceptance checks
- [prompts.md](prompts.md): the prompts for your coding assistant
- `sample-data/screens/` and `labels.csv`: 30 invented screens, 10 per mode
- `sample-data/holdout/`: 6 more, never used for tuning
- `sample-data/notifications.jsonl`: 15 invented notifications for the replay
- `sample-data/eval-run.txt`, `sample-data/replay-run.txt`: my runs, in full

## Made by

[@qendresahhoti](https://instagram.com/qendresahhoti) on Instagram, [@qbuilder](https://tiktok.com/@qbuilder) on TikTok.
