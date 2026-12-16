# Health and fitness {#health-and-fitness}

Five applications keep a TI-74 useful through the day: a food log, an
exercise log and a log of weight, pulse, sleep and blood pressure, kept
as files on the drive; a set of fitness calculators; and a workout
timer. Each is loaded with `INCLUDE` and started by a word of its own,
and needs no library; `FOODLOG`, `EXLOG` and `BODYLOG` take the date
from `RTC`'s clock when `RTC` is loaded first, and otherwise ask for it
once (S) and keep it. They take one key for each choice, and ask for
numbers with a prompt that shows the value given last, which ENTER
keeps. X or BREAK leaves.

The logs are plain text, a line for each entry, so that they can be
read on a computer, put into a spreadsheet, or mended with an editor:
`20261216,W,82.2` is a weight. They use separate files, named so that
none is the name of an application on the drive.

These programs keep records and work out published formulas; what
the figures mean for your health is a matter for your doctor.

## FOODLOG: food and calories {#app-foodlog}

`FOODLOG` keeps what you eat and its calories, with a list of your usual
foods and a goal for the day.

```forth
INCLUDE 100.FOODLOG
FOOD
```

| Key | Does |
|-----|------|
| A | adds what you ate (below) |
| T | today: what you have eaten, the exercise `EXLOG` logged, and what is left of the goal with the exercise added back |
| W | the last seven days, a day to a screen, and their average over the days with entries |
| L | today's entries |
| S | the date, when no clock gives it, and the goal (1800 kcal to begin with) |
| F | the files: `100.MEALS`, `100.FOODS`, and `EXLOG`'s `100.EXERCISE` |
| X, BREAK | leaves |

A asks for a food. Type its name, or part of it, and the usual foods
that hold the text are offered in turn, ENTER taking one; a food not in
the list is asked its calories a serving, and kept for next time. Then
it asks the servings: ENTER for one, or `0.5`, `2` and so on. A number
in place of a food logs that many calories, and a number below 0 takes
them off again, to mend a mistake. T shows two lines:

```text
Eaten 590 kcal, exercise 350
1560 left of 1800
```

and W a day to a screen, `Wed 590 kcal`, then `Average 506 kcal, 3
days`. `100.MEALS` has a line for each entry, `date,food,servings,kcal`,
and `100.FOODS` the usual foods, `name,kcal`.

## EXLOG: exercise {#app-exlog}

`EXLOG` keeps your exercise: what you did, for how long and how far, and
the calories it took, from the activity's MET and your weight.

```forth
INCLUDE 100.EXLOG
EXERCISE
```

| Key | Does |
|-----|------|
| A | adds an activity: it, or part of its name, with ENTER taking one; then the minutes, and the distance (ENTER for none) |
| T | today's minutes, distance and calories |
| W | the last seven days, and the week's minutes against the goal |
| L | today's entries |
| S | the date, your weight, and the week's goal in minutes (150) |
| F | the files: `100.EXERCISE` and `100.ACTS` |
| X, BREAK | leaves |

A MET is how many times the rate at rest an activity works you; the
calories are MET × 3.5 × kg / 200 a minute, as one MET is 3.5 ml of
oxygen a kilogram a minute and a litre of oxygen is about 5 kcal. The
first time, `100.ACTS` is made with twelve common activities and their
METs from the 2011 edition of the *Compendium of Physical Activities*:
walking (3.5), brisk walking (4.3), running (9.8), cycling (7.5),
swimming (5.8), rowing (7), the elliptical trainer (5), weights (3.5),
yoga (2.5), hiking (6), tennis (7.3) and golf (4.3). An activity not
there is asked its MET and kept.

```text
Today 155 min 6.7 km 1559 kcal
Week 255 min, goal 150
```

A week short of the goal says so, as `Week 90 min, goal 150 (short)`. The
150 minutes are the World Health Organization's least for adults.
`KG`, typed before `EXERCISE`, gives the weight in kg and distances in
km, as at first; `LB` in pounds and miles.

## BODYLOG: weight, pulse, sleep and pressure {#app-bodylog}

`BODYLOG` keeps four measures: your weight, your resting pulse, the
hours you slept and your blood pressure; and shows each one's average
over the last seven days beside that of the seven before, which says
more than a single day can.

```forth
INCLUDE 100.BODYLOG
BODY
```

| Key | Does |
|-----|------|
| W | logs your weight |
| R | your resting pulse, beats a minute |
| Z | the hours you slept |
| B | your blood pressure, as `120/80` |
| A | the averages, and your BMI from the average weight |
| L | the entries of one measure, oldest first: `12-16 82.2` |
| S | the date, when no clock gives it, and your height |
| F | the file: `100.BODY` |
| X, BREAK | leaves |

A value that is not a number, or a pressure without its `/`, is asked
again. A shows, for a week's entries:

```text
Weight 82.6 kg, was 83.8
BMI 25.5
Pulse 57, was 60
Sleep 7.0 h, was 7.0
Pressure 122/79, was 128/84
```

A measure with no entries in a week is left out. `100.BODY` has a line
for each entry: the date, the measure's letter, and the value. `KG` and
`LB` give weight and height in kg and cm, or in pounds and inches.

## FITCALC: fitness calculators {#app-fitcalc}

`FITCALC` works out eight figures from published formulas. Each
calculator asks what it needs, and keeps what you gave for the next.

```forth
INCLUDE 100.FITCALC
FIT
```

| Key | Works out |
|-----|-----------|
| B | your BMI and its WHO class |
| E | your energy: at rest, by Mifflin-St Jeor, and in a day at an activity from 1 (sitting) to 5 (very hard work), by its factor |
| H | heart-rate zones by Karvonen, from your resting rate and a maximum of 208 − 0.7 × age (Tanaka's) |
| P | pace and speed from a distance and a time (`25:30`, `1:02:30`, or minutes) |
| R | a race's time from another's, by Riegel's exponent of 1.06 |
| M | the most you could lift once, from a lift and its reps, by Epley and by Brzycki |
| V | VO2max from the distance run in 12 minutes, by Cooper |
| F | body fat from height, neck, waist and, for a woman, hips, by the US Navy's formula |
| X, BREAK | leaves |

For a man of 35, 80 kg and 180 cm, at activity 3, resting at 60:

```text
BMI 24.7, normal
BMR 1755, day 2720 kcal
Max 184, rest 60 (Karvonen)
Zone 1 50-60% 122-134
```

and the zones go on to zone 5 at 90 to 100 per cent. Ten kilometres in
50 minutes is `5:00 /km, 12.0 km/h`; 100 kg lifted 5 times, `1RM 116.7
Epley, 112.5 Brzycki`. `KG` and `LB` choose kg, cm, km and metres, or
pounds, inches and miles. The results are estimates: each formula is a
fit to a population, and a person can be well off it.

## INTERVAL: a workout timer {#app-interval}

`INTERVAL` counts rounds of work and rest down on the display, times
laps, takes your pulse from a count of 15 seconds, and paces your
breathing. The TI-74 has no beeper, so keep it where you can see it.

```forth
INCLUDE 100.INTERVAL
TIMER
```

| Key | Does |
|-----|------|
| I | intervals: the seconds of work, of rest, and the rounds; then a count from 3, and each round, `WORK 1/8 0:30`, then `REST 1/8 0:15` |
| S | a stopwatch: a key takes a lap, ENTER stops it |
| P | your pulse: it counts 15 seconds while you count the beats, then asks how many |
| B | box breathing, 4 seconds in, hold, out and hold, until a key |
| X | leaves |

In the intervals a key pauses the count, `Paused: a key goes on`, and
BREAK stops anything. The end says how long it all took:

```text
WORK 1/2   0:05
REST 1/2   0:03
Done: 2 rounds, 0:13
Time 0:00  Lap 2 0:00.0
Pulse 72 a minute
```

The TI-74 has no clock of its own to read seconds from, so `INTERVAL`
counts with `MS`, polling the keyboard between. A second is
`MS`'s thousand milliseconds less `LAG`, the time the display and the
keyboard take (130 to begin with, from the TI-74's measured speed): time
a long count against a watch, and make `LAG` larger if the timer runs
slow, smaller if it runs fast.

The tests run each program against the formulas worked out in Python:
the logs' totals and averages from the files they wrote, every
calculator, and every second of the timer's counts.
