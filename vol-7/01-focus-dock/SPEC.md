# SPEC: Focus Dock

The spec this project was built from. Paste it into your assistant with the
first prompt in [prompts.md](prompts.md) if you want to rebuild it yourself, or
change it first: your modes, your apps, your model.

## One sentence

A local vision model looks at my screen every 30 seconds, decides whether I am
building, writing or resting, and holds the notifications that do not belong to
that mode until the mode changes, then gives them to me in one batch.

## Inputs

- The screen, via `screencapture -x`, every `--every` seconds (default 30)
- `modes.json`: per mode, the activities that belong to it and the apps allowed
  to interrupt it
- Notifications: lines appended to `output/inbox.jsonl` (by `--notify` or any
  script), and an optional `--feed` file of timed notifications
- Sample data: `sample-data/screens/` and `labels.csv` (30 invented screens,
  10 per mode), `sample-data/holdout/` (6 more, never tuned on),
  `sample-data/notifications.jsonl` (15 invented notifications)

## Outputs

- One printed line per screenshot: time, mode, the activity the model named,
  seconds, number held
- `PASS`, `HOLD` and `RELEASE` lines, and without `--dry-run` a macOS
  notification for each pass and one for each released batch
- `output/held.json`: the queue, surviving a restart
- `output/run.jsonl`: one row per screenshot
- `output/summary.json`: screenshots, mode changes, passed, held, released,
  seconds per call (first, median, max), memory
- `output/eval.json` from `--eval`: accuracy, confusion table, per-screen results

## Out of scope

- Intercepting other apps' notifications. macOS has no public API for it. Focus
  modes are an extension, not this version
- Windows and Linux
- Any cloud model, ever
- Keeping screenshots by default

## Constraints

- Runs where: local only. The model host must be `localhost`, and the code
  refuses any other
- Python 3.9+, standard library only. macOS tools: `screencapture`, `sips`,
  `osascript`
- Model: `qwen2.5vl` through Ollama, temperature 0, changeable with `--model`
- The model names an activity. Code maps the activity to a mode. The model never
  sees the mode names
- A mode change needs `--confirm` frames in a row (default 2)
- Screenshots are deleted after each call unless `--keep`

## Milestones

Each milestone ends in something I can run.

### M1: The queue, no model
- Build: the `Dock` class (see, arrive, hold, release), `modes.json`, `--selftest`
- Acceptance check: `python3 dock.py --selftest` prints `selftest ok`

### M2: One classification
- Build: `classify()`: shrink with `sips`, one call to Ollama, map the answer to
  a mode
- Acceptance check: `python3 dock.py --eval sample-data` prints 30 lines and
  ends with `accuracy N/30` where N is at least 27, and a confusion table whose
  rows each sum to 10

### M3: Held-out
- Build: nothing new. Run M2's check on screens it was never tuned on
- Acceptance check: `python3 dock.py --eval sample-data/holdout` prints
  `accuracy N/6` with N at least 4. If it is lower, the activity list is
  overfitted to the 30, and that is the thing to fix, not the check

### M4: The loop, on a replay
- Build: the run loop with `--source`, `--feed`, `--dry-run`, `--minutes`
- Acceptance check:
  `python3 dock.py --dry-run --source sample-data/screens --every 10 --minutes 5 --feed sample-data/notifications.jsonl`
  ends with a summary that says `screenshots 30`, `mode_changes 2`, `passed 9`,
  `held 6`, `released 3`, `still_held 3`, and prints one `RELEASE 3` line

### M5: The live screen, dry run
- Build: `grab_screen()` and the permission message
- Acceptance check: `python3 dock.py --dry-run --minutes 1` either prints two
  lines with a mode each, or exits with `screencapture failed` and the
  sentence naming Screen & System Audio Recording

### M6: Real notifications from the queue
- Build: `--notify`, and `osascript` delivery when not in dry run
- Acceptance check: with `python3 dock.py` running and a code editor on screen,
  `python3 dock.py --notify Messages "test"` prints `HOLD  Messages: test`. Open
  a video and within two screenshots it prints `RELEASE 1` and a macOS
  notification says `1 held while building: Messages`

## Done means

- [ ] Every acceptance check passes on sample-data/
- [ ] A 20-minute live run, with `output/summary.json` kept
- [ ] 30 screenshots from my own live run, labeled by hand, scored with `--eval`
