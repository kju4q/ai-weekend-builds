# 05: The Pulse

**Status: plan and prompts.** There is no application code in this folder yet.
What is here is the spec, the prompts, and invented sample data, so you can
build it yourself with an assistant using the [build guide](../BUILD-GUIDE.md).
Nothing on this page is a result I measured on a build, because I have not
built it. I did check the sample data: a 15-line Fourier transform in plain
Python finds both planted rhythms in it, and the numbers in the acceptance
checks come from that check.

A year of your own timestamps goes in: commits, posts, sleep, spending. Each
one becomes a count per day, a Fourier transform turns each count into a
spectrum, and the peaks are the rhythms you did not know you had. A nine-day
loop in your commits. A Thursday dip. The thing that happens every six weeks.
Then the whole year as one picture: four spectra, with the real rhythms
labeled.

| Difficulty | Time | Suggested stack |
|---|---|---|
| Advanced | Full day | Python, numpy, one self-contained HTML file for the picture |

## What you will build

- `pulse.py daily`: any export of timestamps (git log, a sleep app, a bank CSV,
  post dates) becomes one number per day per series
- `pulse.py dft`: a Fourier transform written by hand, slow and readable, to
  check against numpy's
- `pulse.py peaks`: the strongest periods per series, in days, with a strength,
  and "no rhythm" when nothing stands out
- `spectrum.html`: every series as a spectrum, period on the x axis, the peaks
  labeled, works offline

## What you will learn

- **The Fourier transform**: any series is a sum of waves, and the transform
  tells you how much of each wave. A strong wave at 9 days means something in
  your life repeats every 9 days
- **Frequency resolution**: a year holds only 8.7 six-week cycles, so a 42-day
  rhythm shows up at 40.6 days. Zero-padding moves it to 41.7. Neither is
  wrong. They are the limits of 365 data points
- **Harmonics**: a sharp spike every 42 days is not one wave. It is a 42-day
  wave plus 21, 14 and 10.5, and the harmonics can be louder than the
  fundamental. I saw that happen in the first version of the sample data
- **Telling a rhythm from noise**: random data has peaks too. A threshold (here,
  20 times the median power) is how you decide which ones to believe

## Prerequisites

- Python 3.10+, `pip install numpy`
- A year (or at least six months) of your own timestamps. Good sources:
  `git log --format=%aI`, your bank's CSV export, a sleep app's export, the
  data download from any platform you post on
- No API key, no model. This project has no AI model in it at all: it is the
  maths underneath a lot of them

## Local vs API

| Part | Runs where |
|---|---|
| Your exports | Local files, downloaded by you |
| Bucketing, the transform, peaks | 100% local, numpy |
| The picture | One local HTML file, no network |

No part of this calls a service.

## How it will work

```
events.csv  (timestamp, series, value)
   │
   v
daily counts per series         commit: [3, 5, 1, 0, 4, 7, ...]   365 numbers
   │  subtract the mean, so the average day is 0
   v
Fourier transform               for every k from 1 to 182: how much of a wave
   │                            that repeats every 365/k days is in the series?
   v
power per period                8.90 days: 117x the median   <- a rhythm
   │                            2.92 days: 9x the median     <- noise
   │  keep periods from 2 days to 365/3 days (at least three full cycles)
   v
peaks.md + spectrum.html
```

## Build it in steps

The full spec with acceptance checks is in [SPEC.md](SPEC.md). In order:

1. **Days first.** Bucket `sample-data/events.csv` into one value per day per
   series. Get the counts exactly right before any maths.
2. **The transform by hand.** Two loops, cosines and sines. It is slow and you
   will understand every line. Then check it against `numpy.fft.rfft`.
3. **Find the peaks.** The sample has two planted rhythms. Your peaks command
   must find both and find nothing in the other two series.
4. **Resolution.** Zero-pad and watch the 40.6-day peak move toward 42.
5. **The picture.** Four spectra in one offline HTML file.
6. **Your year.** Your own exports, and a note of what you found, including
   "nothing", which is a result too.

## The sample data

`sample-data/events.csv` is 365 invented days, 2026-01-01 to 2026-12-31, 2,439
rows, four series:

| Series | Rows | What is in it |
|---|---:|---|
| commit | 1,073 | Planted: a 9-day loop, busy days and quiet days |
| spend | 713 | Planted: a 6-week rhythm in how much and how often |
| post | 288 | Random, 0 to 4 a day, no rhythm |
| sleep | 365 | One row a night, hours slept, random, no rhythm |

The planted periods are the answer key. The acceptance checks say where the
peaks must land.

## Verify checklist

- [ ] `daily` gives 365 days and the row counts in the table above
- [ ] The hand-written transform and numpy agree to six decimal places
- [ ] `peaks` finds commit between 8.5 and 9.5 days and spend between 38 and 46
- [ ] `peaks` says "no rhythm" for post and sleep
- [ ] With 4x zero-padding the spend peak lands between 41 and 43 days
- [ ] `spectrum.html` opens with wifi off and labels both planted peaks
- [ ] One series of your own, with what you found written down

## Extend it

- A weekly rhythm in your own data shows up at 7 days and again at 3.5. Find
  out which weekday makes it
- Sliding windows: a spectrum per quarter, to see a rhythm start or stop
- Two series at once: does the spending rhythm line up with the commit one?
- Hours instead of days, for anything with more than one event a day

## Common pitfalls

- **Forgetting to subtract the mean.** The average day dominates the spectrum
  at period "infinity" and squashes everything else.
- **Missing days.** A day with no commits is a 0, not a missing row. If your
  bucketing skips empty days, every period is wrong.
- **Trusting periods longer than a third of your data.** A 200-day "rhythm" in
  365 days has happened less than twice. Cut the spectrum at 365/3.
- **Reading 40.56 as "not 42".** It is the nearest point the transform can
  see. Zero-padding or more data sharpens it.
- **Time zones.** A commit at 23:30 in one zone is tomorrow in another. Pick one
  zone for everything before bucketing.

## Files

- [SPEC.md](SPEC.md): paste-ready spec with milestones and acceptance checks
- [prompts.md](prompts.md): the prompts for your coding assistant
- `sample-data/events.csv`: 365 invented days with two planted rhythms

## Made by

[@qendresahhoti](https://instagram.com/qendresahhoti) on Instagram, [@qbuilder](https://tiktok.com/@qbuilder) on TikTok.
