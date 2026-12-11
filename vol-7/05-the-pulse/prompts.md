# Prompts: The Pulse

The prompts I would use with a coding assistant to build this from
[SPEC.md](SPEC.md). Each one ends by holding back the next step, for the reason
in the [build guide](../BUILD-GUIDE.md).

## Prompt 1: Plan it from the spec

```
I want to find hidden rhythms in a year of my own timestamps with a Fourier
transform. Here is the spec:

{paste SPEC.md}

Give me a plan: the milestones in order, the functions each one adds to
pulse.py, and the two places this is most likely to go wrong. Then explain, in
plain words and with no code, what the Fourier transform will tell me about a
series of 365 daily counts, and why a 42-day rhythm will not show up at exactly
42. Do not write any code yet.
```

## Prompt 2: M1, days

```
We are on M1: {paste M1}.

Here are the first 20 lines of my events file:

{paste head -20 sample-data/events.csv}

Write pulse.py daily. Every day from the first event to the last is a row,
days with nothing are 0, value is summed per day per series, and the time zone
is set in one constant. --summary prints the number of days and the rows read
per series. Do not write the next layer until I confirm this one.
```

## Prompt 3: M2, the transform by hand

This is the milestone to slow down on. The point is to read every line.

```
We are on M2: {paste M2}.

Write a discrete Fourier transform for one series with two plain loops,
math.cos and math.sin, no numpy, and a comment on every line saying what it
means in terms of my days. Return the power for every k from 1 to N/2 and the
period N/k in days. Then compute the same with numpy.fft.rfft and print the
largest difference, relative to the largest power. Subtract the mean first and
tell me what happens if I do not. Do not write the next layer until I confirm
this one.
```

## Prompt 4: M3 and M4, peaks and resolution

```
We are on M3 and M4: {paste M3 and M4}.

Write pulse.py peaks: for each series, the top 3 periods between 2 days and
N/3 days, each with its strength (power divided by the median power of that
spectrum), and "no rhythm above 20x" when none reaches 20. Then --pad N, which
zero-pads the mean-subtracted series. Explain why padding moves the 40.56-day
peak toward 42 without adding any information. Do not write the next layer
until I confirm this one.
```

## Prompt 5: M5, the picture

```
We are on M5: {paste M5}.

Write pulse.py draw: one self-contained HTML file, no scripts or fonts from
the network, one SVG per series, period in days on a log x axis from 2 to 122,
power on the y axis, a dashed line at 20 times the median, and every peak
above it labeled with its period. Do not write the next layer until I confirm
this one.
```

## Prompt 6: M6, my own year

```
We are on M6: {paste M6}.

Here are the first 10 lines of one of my own exports, with anything personal
replaced:

{paste the header and a few edited rows}

Write a converter to events.csv for this one format. Then run peaks on it and
help me read the result: for the strongest peak, which days of the year are at
the top of the wave? Do not invent a story for a peak below 20x.
```

## Tuning

- **It reaches for scipy or pandas**: add "numpy and the standard library only.
  I want to see the transform."
- **It smooths the series first**: add "no smoothing. Smoothing removes short
  periods before the transform can see them."
- **It reports a 180-day period**: add "periods longer than N/3 are not
  reported."
- **It explains a noise peak**: add "below 20x is noise. Say so and stop."

## A note on privacy

Your timestamps are a diary. Paste the sample file into an assistant, never
your bank export or your sleep data. Prompt 6 asks for edited rows for that
reason.
