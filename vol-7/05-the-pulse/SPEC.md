# SPEC: The Pulse

Paste this into your assistant with the first prompt in [prompts.md](prompts.md).
Edit it first: your series, your time zone.

## One sentence

A year of my own timestamps goes in, a Fourier transform runs over each series,
and out come the hidden periods in days and a picture of the year as a
spectrum.

## Inputs

- `events.csv`: `timestamp` (ISO 8601), `series` (a name), `value` (1 for an
  event, or an amount such as hours slept or money spent)
- Converters for my own exports into that shape: `git log --format=%aI`, a bank
  CSV, a sleep app export, a platform data download
- Sample data: `sample-data/events.csv`, 365 invented days, four series, two
  planted periods

## Outputs

- `daily.csv`: one row per day, one column per series, the sum of `value`, 0 on
  days with nothing
- `peaks.md` and printed: per series, the top 3 periods in days with their
  strength, or `no rhythm above 20x`
- `spectrum.html`: one spectrum per series, period in days on a log x axis,
  peaks above the threshold labeled, self-contained, no network

## Out of scope

- Prediction or forecasting
- Real-time anything
- Pulling data from APIs. I download my exports by hand

## Constraints

- Runs where: local only. No model, no network
- Python 3.10+, numpy, standard library. No pandas required
- Every day from the first to the last is a row, empty days are 0
- Subtract each series' mean before the transform
- Report only periods from 2 days to N/3 days (at least three full cycles)
- Strength is a peak's power divided by the median power of that series'
  spectrum. A rhythm is a peak with strength 20 or more
- One time zone for everything, set in one place

## Milestones

### M1: Days
- Build: `pulse.py daily events.csv` writes `daily.csv`
- Acceptance check: `python pulse.py daily sample-data/events.csv --summary`
  prints `365 days`, and per series `commit 1073`, `post 288`, `sleep 365`,
  `spend 713` (rows read)

### M2: The transform, by hand
- Build: `pulse.py dft`: a discrete Fourier transform with two loops and
  `math.cos` and `math.sin`, then the same with `numpy.fft.rfft`
- Acceptance check: `python pulse.py dft sample-data/events.csv --series commit --compare-numpy`
  prints `strongest period 8.90 days` and `max difference from numpy` below
  `1e-6` (relative to the largest power)

### M3: Peaks
- Build: `pulse.py peaks events.csv`
- Acceptance check: `python pulse.py peaks sample-data/events.csv` prints
  - for `commit`, a strongest period between 8.5 and 9.5 days, strength 20 or
    more
  - for `spend`, a strongest period between 38 and 46 days, strength 20 or more
  - for `post` and for `sleep`, `no rhythm above 20x`

### M4: Resolution
- Build: `--pad N`: zero-pad each mean-subtracted series to N times its length
- Acceptance check: `python pulse.py peaks sample-data/events.csv --pad 4`
  prints the `spend` peak between 41 and 43 days and the `commit` peak between
  8.9 and 9.1 days

### M5: The picture
- Build: `pulse.py draw events.csv` writes `spectrum.html`
- Acceptance check: `grep -c "<svg" spectrum.html` prints `4`, the file has no
  `http` URLs in `src` or `href` (`grep -cE 'src="http|href="http' spectrum.html`
  prints `0`), and opened with wifi off it shows a labeled peak near 9 days
  on commit and near 41 days on spend

### M6: My own year
- Build: one converter for one of my own exports
- Acceptance check: `python pulse.py peaks my-events.csv` runs on at least 180
  days of my data and writes `peaks.md`, and I have written one sentence
  under it saying what the strongest peak is in my life, or that there is none

## Done means

- [ ] Every acceptance check passes on sample-data/
- [ ] At least two series of my own in `spectrum.html`
- [ ] One rhythm I did not know about, or a clear "none above 20x"
