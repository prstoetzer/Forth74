# The applications' cards

Each section is one card: `category:` and `start:` lines, then
paragraphs, `###` headings, tables (two columns: a key or command and
what it does; three: a word, its stack effect and what it does) and
`text` blocks. A `start:` line is typed as it stands; «keys» after it
are pressed at the prompt it brings (↵ is ENTER), as in the examples
book. tests/t_apps.py types every card's start lines. The examples'
cards come from the examples book.

## SATTRACK: satellite tracking
category: Space
start: INCLUDE 100.SATTRACK
start: SITE 38.88 -77.10 60   UTC 2026-12-13 15:30
start: LOAD AO-7  «↵»
start: PASSES

Where a satellite is, its Doppler-shifted frequencies, and every coming
pass with its sunlight, by G3RUH's Plan13 method, from orbital elements
in `100.SATS`. It takes the whole dictionary.

### Commands
| Command | Does |
|---|---|
| `SITE lat lon m` | the site: degrees north and east (west negative), height in metres |
| `GRID locator` | the site at the middle of a 4- or 6-character locator |
| `UTC date time` | sets the clock: `2026-12-13 15:30`, seconds if wanted |
| `FILE spec` | the element file, `100.SATS` to begin with |
| `LOAD text` | a satellite whose name holds the text, in either case: ENTER takes it, another key looks on |
| `FREQ down up` | the downlink and uplink at the satellite, MHz |
| `PASSES` | the coming passes, two days ahead; T (or t) a table of one |
| `NEXT` | the next pass of every satellite in the file |
| `TRACK` | the satellite live, four pages; a key for the next page |
| `n TO MINEL` | passes must reach n degrees (0) |
| `n TO STEP` | seconds between screens in `TRACK` (2) |
| `n TO CALC` | milliseconds a position takes (24200) |
| `n TO TS` | seconds between lines of a pass table (60) |

### A pass
```text
+1 00:12:46  28 27 162 20:15 V
```
Day (+1 tomorrow, UTC), rise, azimuth at rise, highest elevation,
azimuth at setting, minutes and seconds long, and the sunlight: S sunlit,
P partly, E in shadow, V visible to the eye.

### Tracking
```text
AO-7 A65.01 E22.3 R2735
RX145.951284 TX432.146198
44.3 N 52.8 W 1456km
00:20:00 Eclipse
```
Azimuth, elevation, range in km; the radio's frequencies, corrected for
Doppler; the point below and the height; the time and the sunlight. `+`
and `-` move the clock a second; ENTER or BREAK stops.

### Elements
One satellite to a record of `100.SATS`: `OBJECT_NAME, EPOCH,
MEAN_MOTION, ECCENTRICITY, INCLINATION, RA_OF_ASC_NODE,
ARG_OF_PERICENTER, MEAN_ANOMALY, REV_AT_EPOCH, MEAN_MOTION_DOT` and the
downlink and uplink if wanted, at most 128 characters; `tools/omm2sat.py`
makes the file from GP data, AMSAT's from orbdata.amsat.org with
`--amsat`.

## SATTIME: SATTRACK's clock from a clock
category: Space
start: INCLUDE 100.SATTRACK   INCLUDE 100.SATTIME
start: -300 INCLUDE 100.SATTIME   ( a clock on EST)

Sets `SATTRACK`'s clock from the HEXTIr's clock (device 230) or, if that
does not answer, the BackPack drive's (100), in place of `UTC`, and
shows the time set. It defines nothing and keeps no mark, so it costs no
memory however often it is included. A number before it is the minutes
the clock runs ahead of UTC; none means the clock keeps UTC. With no
clock, `INCLUDE` stops with an I/O error and the time stays as it was.

## SATKEY: elements keyed in
category: Space
start: INCLUDE 100.SATKEY   SATKEY

A satellite's elements typed in from GP data on paper or a screen
(CelesTrak's or AMSAT's OMM: JSON, KVN, CSV or XML) and kept in the file
`SATTRACK`, `EQX`, `ORBITAL` and `ORBVIEW` read: in place of its old
record, or at the end.

### Asked, in the GP data's order
| Field | Typed |
|---|---|
| `Name` | what `LOAD` will find, up to 24 characters |
| `EPOCH` | `2026-12-13T06:39:51.196416` |
| `MEAN_MOTION` to `MEAN_ANOMALY` | as shown: `12.53701004`, `0.0012374` |
| `REV_AT_EPOCH`, `MEAN_MOTION_DOT` | `38296`, `-5e-07` |
| `Downlink MHz`, `Uplink MHz` | empty for none |

### Keys
| Key | Does |
|---|---|
| ENTER | takes the field; on the last screen, saves |
| ←, CLR | takes back a character; clears the field |
| ↑ | back a field: ENTER keeps it, typing replaces it |
| BREAK | leaves without saving |

```text
1439 x 1459 km: add?
```
The heights of perigee and apogee, for a last look; `replace?` when the
name is in the file. `FILE 100.MINE` names another file.

## ORBITAL: what the elements say
category: Space
start: INCLUDE 100.ORBITAL
start: ORBITAL AO-7

What a satellite's orbital elements say about its orbit, a screen at a
time, a key for the next: its type and shape, its size, its heights and
speeds, its footprint, how the orbit turns, whether it is
sun-synchronous, how fast it sinks, and where a geostationary satellite
stands. It reads `SATTRACK`'s file, `100.SATS`.

### Words
| Word | Stack | Does |
|---|---|---|
| `ORBITAL` | "text" -- | a satellite whose name holds the text, in either case: `Show AO-7?`, ENTER takes it, another key looks on |
| `ORBITS` | -- | a line for each satellite, `AO-7 LEO 1440x1459`: ENTER shows one in full |
| `FILE` | "spec" -- | reads another element file |

### The screens
Name and rev; epoch; type and shape; inclination; period; mean motion;
semi-major axis; eccentricity; apogee and perigee, heights and speeds;
footprint; how fast the node moves; sun-synchronous or not; how fast the
perigee moves; how far west the next track crosses; decay; and the
longitude of a geostationary satellite. BREAK leaves.

### Types
| Type | When |
|---|---|
| `GEO`, `GSO` | a sidereal day's period, nearly circular: `GEO` within a degree of the equator |
| `Tundra` | the same period, eccentric, at the critical inclination |
| `Molniya` | half a sidereal day, eccentricity over 0.5, critical inclination |
| `HEO` | any other eccentricity over 0.25 |
| `LEO`, `MEO` | apogee below 2000 km; below 35 000 km |

## SKY: the Sun and the Moon
category: Space
start: INCLUDE 100.SKY
start: SITE 38.88 -77.10   ZONE -5   DATE 2026-12-13   SUN   MOON

The Sun's rising and setting, its highest point and the three
twilights; the Moon's rising and setting, phase, age and the next new
and full moons; where both are at a time; and the Moon for EME. Times
are local, UTC plus `ZONE` hours; each result shows a screen at a time,
a key for the next. The Sun is good to about a minute, the Moon to a
few.

### Words
| Word | Stack | Does |
|---|---|---|
| `SITE` | "lat lon" -- | the place, degrees north and east (west negative) |
| `GRID` | "locator" -- | the place at the middle of a locator |
| `ZONE` | "hours" -- | local time's difference from UTC |
| `DATE` | "yyyy-mm-dd" -- | the day |
| `SUN` | -- | rise and set, noon and its elevation, civil, nautical and astronomical twilight |
| `MOON` | -- | rise and set, phase and age, the next new and full moons |
| `AT` | "hh:mm" -- | azimuth and elevation of the Sun and the Moon then |
| `EME` | "MHz" -- | the Moon, its distance, and an echo's path loss |

### Example
```text
Sun 07:18 16:47
Noon 12:03 el 27.9
Moon 10:38 21:00
18% waxing age 4.15
Distance 403154 km
Path loss 252.9 dB
```
`--:--` stands for an event that does not happen that day.

## EQX: equator crossings
category: Space
start: INCLUDE 100.EQX
start: UTC 2026-12-13 00:00
start: LOAD AO-7  «↵»
start: EQX

When a satellite crosses the equator going north (its ascending node)
or south, and how far west: what an OSCARLOCATOR is set to, from
`SATTRACK`'s element file and its Plan13 orbit.

### Words
| Word | Stack | Does |
|---|---|---|
| `UTC` | "date time" -- | the clock: `2026-12-13 00:00` |
| `LOAD` | "text" -- | a satellite whose name holds the text: ENTER takes it |
| `EQX` | -- | the next track and the period, then the crossings |
| `DESCENDING`, `ASCENDING` | -- | crossings going south; going north (the first) |
| `n TO STEP` | -- | minutes between lines of a track (5) |
| `FILE` | "spec" -- | another element file (`100.SATS`) |

### The screens
```text
Next track 28.727 deg west
Period 114.915 min, ascending
30022 12-13 00:38:03 249.3W
+5 15.3N 296.1W 1460km
```
The orbit, the date and time (UTC) and the longitude of each crossing: a
key shows the next, T the track from it, a line every `STEP` minutes
(minutes after the crossing, latitude, longitude, height), and ENTER
goes back. BREAK leaves. `SATTIME` sets the clock from a clock.

## ORBVIEW: an orbit drawn
category: Space
start: INCLUDE 100.LCD   INCLUDE 100.CANVAS
start: INCLUDE 100.ORBVIEW   UTC 2026-12-13 15:30
start: LOAD AO-7  «↵»

A satellite's orbit drawn with `CANVAS`, 35 dots by 7: its ground track
on a map of the world, or its orbit seen from above, with the satellite
moving along it. It reads `SATTRACK`'s element file.

### Words
| Word | Stack | Does |
|---|---|---|
| `MAP` | -- | one orbit's track from the clock, longitude 180 W to 180 E, latitude 90 N at the top; the satellite moves along it with its time and place, then the next orbit |
| `SHAPE` | -- | the ellipse, the Earth at a focus and the perigee to the right; the satellite goes round at its own pace, with its height and speed |
| `UTC`, `LOAD`, `FILE` | | as in `EQX` |

### Keys
| Key | Does |
|---|---|
| + | faster: halves `STEP`, the milliseconds between steps (500) |
| - | slower |
| ENTER, BREAK | leaves |

Beside the picture, at the left, `MAP` shows `15:30:00 46.5S 3.3E` and
`SHAPE` `35498 km 2.01 km/s`. An orbit takes about 80 seconds to work out when it is nearly round (an
eccentricity under 0.002), and 150 when it is not.

## LOGBOOK: a station log
category: Radio
start: INCLUDE 100.LOGBOOK   LOG

A log of contacts in an ADIF file on the drive, `100.LOGADI`, which
logging programs and LoTW's TQSL read as it is: few keys to a contact,
earlier contacts with a call shown as soon as it is typed, and the
grids counted.

### Keys
| Key | Does |
|---|---|
| S | the station: UTC date (as 20261213), band, mode, satellite, your call and grid |
| Q | logs a contact: call, time (hhmm UTC), grid, reports sent and received, a note |
| D | looks a call up |
| N | counts the contacts and the 4-character grids, as many as memory holds |
| L | lists the log |
| F | names the file |
| B | backs the log up and reads it back (with `VERIFY`) |
| X, BREAK | leaves |

### Fields
Each field shows what it holds: ENTER keeps it, typing replaces it, `-`
empties it. The mode sets the reports, 599 for CW and 59 for the rest.

### With RTC, VERIFY, ROTATE
`INCLUDE 100.RTC` first: each contact takes the clock's UTC date and
time when the call is typed; a time typed instead asks the date too,
and S asks none. `-300 TO ZONE` for a clock on EST. `INCLUDE 100.VERIFY`
first: B copies the log, `100.LOGBAK` to begin with, and compares the
copy; with `ROTATE` too, three generations, `100.LOGBAK1` the newest
(not with `RTC`: too little memory).

### Every grid
After `COLD`, `INCLUDE 100.BITSET  INCLUDE 100.GRIDSET`, then `TALLY
100.LOGADI` counts every square in the log, and `S" FN31" WORKED? .`
asks about one.

## ADIFCHK: an ADIF log checked
category: Radio
start: INCLUDE 100.ADIFCHK   CHECK 100.LOGADI

Shows each contact lacking a call, a date, a time, a band or frequency,
or a mode (and a satellite's name with `PROP_MODE` SAT; an empty or
blank field is missing), and each logged twice: the same call, date,
time to the minute, band (or frequency as written, every digit) and
mode. Fields at the end with no `<EOR>`: `no EOR`.

```text
2 K1ABC: no MODE
3 W1AW: as 1
6 contacts, 3 short, 1 twice
```

Contacts count from 1 after the header; `?` for a missing call. A key
after each finding; BREAK stops. Repeats are found by two 16-bit sums
of each contact, 964 contacts' worth; `+` after `twice`: more
contacts than that.

## MINIMUF: the MUF of a path
category: Radio
start: INCLUDE 100.MINIMUF   MUF

The highest frequency an HF path should carry, hour by hour: the US
Navy's MINIMUF 3.5 (Rose and Martin, 1978), as QST printed it in 1982,
checked against David L. Mills's C of it.

### Questions
| Asked | Answer |
|---|---|
| From, To | a grid square (`FM18LV`, `IO91`) or latitude and longitude in degrees, east and north positive: `38.9 -77.0` |
| Month day | `12 16` |
| Sunspots or F flux | the sunspot number, or the 10.7 cm flux with F before it: `F150` |

ENTER keeps the answer given before.

### The screens
```text
Path 5898 km, bearing 49
00 11.3 01 11.1 02 10.9 03 10.7
```
The path's length and its bearing from the first place, while it works;
then the MUF in MHz for each hour UTC, four to a screen. A key shows the
next, BREAK leaves. The first screen takes about 40 seconds, the others
10 to 20. MINIMUF is a simple model, best on paths of 800 to 8000 km; it
knows nothing of the polar summer, the auroral zone or disturbed days.

## AGENDA: appointments
category: Time
start: INCLUDE 100.AGENDA   AGENDA

Appointments by date and time in `100.APPTS`, a line each, as
`20261214 1530 Dentist`, shown in order: `Mo 14 Dec 15:30 Dentist`. With
`RTC` loaded first, the clock gives today and the time.

### Keys
| Key | Does |
|---|---|
| A | adds one: date (yyyymmdd), time (hhmm, `-` for none), what (14 characters) |
| N | what is still to come |
| L | what comes from a date on |
| P | deletes all before a date, after Y |
| F | names the file |
| B | backs it up (with `VERIFY`; in generations with `ROTATE`) |
| X, BREAK | leaves |

On each appointment shown: D deletes it, X or BREAK stops, another key
goes on. A file written again after deletions is read back. 29 February
counts only in a leap year (`Bad date`).

## SOLVER: mathematics on a formula
category: Mathematics
start: INCLUDE 100.FORMULA   INCLUDE 100.SOLVER   SOLVE

Values, tables, roots, integrals, derivatives, and the smallest and
largest values of a formula in X typed in algebraic notation, as
`X^3-2*X-5`, `SIN(X)/X` or `EXP(-X^2)`. Wherever a number is asked for,
a formula will do: `PI/4`.

### Keys
| Key | Does |
|---|---|
| F | shows the formula and asks for a new one; ENTER keeps it |
| = | sets a constant, A, B or C: `A=9.81` |
| V | f at an X |
| T | a table of f: from, to, step |
| R | a root between two values where f changes sign |
| I | the integral between two values (Simpson's rule) |
| D | the derivative at an X |
| M | the smallest and the largest values between two values |
| Q, BREAK | leaves |

### Example
With `X^3-2*X-5`: R between 1 and 3 gives `x=2.094551482`, I from 0 to
2 `Integral -10.`, and D at 2 `f'=10.`

## SCICALC: a scientific calculator
category: Mathematics
start: INCLUDE 100.SCICALC   CALC

An RPN calculator as an HP-48 works: a line of numbers and commands done
when ENTER is pressed, with Y and X shown. The stack is four deep (T Z Y
X) and is kept between uses.

### Keys
| Key | Does |
|---|---|
| ENTER | does the line; alone, copies X |
| + * / ^ | at once, on what is typed and the stack (^ is Y to the X) |
| - | at once, except at the start of a number, which it makes negative |
| +/- | the sign of the number or exponent being typed, or of X |
| ↑, ↓ | swaps X and Y; rolls the stack down |
| ←, CLR | takes back a character, or drops X; clears the line, or X |
| BREAK | leaves |

### Commands
`SQ SQRT INV NEG ABS INT FRAC MOD % %CH ! NCR NPR EXP LN ALOG LOG SIN
COS TAN ASIN ACOS ATAN SINH COSH TANH ASINH ACOSH ATANH PI`, `R>P P>R`
(X and Y to a distance and an angle, and back), `>HMS HMS>` (hours to
H.MMSS), `>RAD >DEG`, `DUP DROP SWAP RDN CLX CLEAR LASTX`, `STO n RCL
n` (memories 0--9), `DEG RAD GRAD`, `FIX n SCI n ENG n STD`, and `HELP`.
`%` takes X percent of Y; sines are exact at quarter turns.

```text
Y=5                      X=0.5
```

## PROGCALC: a programmer's calculator
category: Mathematics
start: INCLUDE 100.PROGCALC   PROG

Whole numbers of 8, 16 or 32 bits in hex, decimal, octal or binary, with
the bitwise operations, shifts and rotates, in RPN as `SCICALC` works.

### Numbers
Typed in the base shown, or with `$` (hex), `#` (decimal), `%` (binary)
or `&` (octal) before them; `-` makes one negative, and `'A` gives a
character's code. A command comes before a number of the same name: type
DEC in hex as `0DEC`. The keys are those of `SCICALC`.

### Commands
| Command | Does |
|---|---|
| `+ - * / MOD NEG ABS` | arithmetic; / truncates toward zero |
| `AND OR XOR NOT` | bitwise |
| `SL SR ASR RL RR` | shifts and rotates by one place |
| `SHL SHR ROL ROR` | Y moved X places |
| `SETB CLRB TSTB` | bit X of Y set, cleared, tested (1 or 0) |
| `#B`, `SWAB` | the bits set; the bytes reversed |
| `HEX DEC OCT BIN` | the base |
| `8BIT 16BIT 32BIT` | the word size (16) |
| `SIGNED UNSIGNED` | for decimal, / and MOD, and ABS |
| `BITS` | X in every base, its character, and its bits by fours |
| `DUP DROP SWAP RDN CLX CLEAR LASTX STO n RCL n HELP` | as in `SCICALC` |

```text
Y=0014                X=0024 h
```

## TVMCALC: a financial calculator
category: Money
start: INCLUDE 100.FINANCE   INCLUDE 100.BUSINESS
start: INCLUDE 100.TVMCALC   TVM

Loans, mortgages, savings, leases and annuities by the time value of
money, with amortization and a yearly schedule.

### Keys
| Key | Does |
|---|---|
| N I V M F | a number typed, then the letter, stores it: periods, rate a year, present value, payment, future value; the letter alone works it out |
| CLR, ← | clears the number; takes a character back |
| ↑ ↓ | show the other values |
| P | payments a year |
| B | payments at the END or the BEGINning of periods |
| A | amortizes the next payments (as many as typed, or 1) |
| S | a yearly schedule |
| R | the typed (or current) rate as an effective rate |
| C | clears everything |
| Q, BREAK | leaves |

Money paid out is negative, money received positive: `360N 6.5I
250000V 0F M` gives a mortgage's payment, `PMT -1,580.17`, and `12A`
its first year.

## CASHCALC: investments from cash flows
category: Money
start: INCLUDE 100.CASHFLOW   INCLUDE 100.BUSINESS
start: INCLUDE 100.CASHCALC   CASH

NPV, IRR, MIRR, NFV, the profitability index and the payback periods of
a series of cash flows, which can be saved to a file and opened again.

### Keys
| Key | Does |
|---|---|
| E | enters the flows: CF0 (money put in is negative), then each amount and how many periods it repeats; an empty amount ends them |
| L | lists them |
| N | asks a rate: NPV, NFV, profitability index, discounted payback |
| I | the IRR |
| M | the MIRR |
| P | the payback period |
| S, O | saves the flows to a file; opens one |
| Q, BREAK | leaves |

A file with a bad record opens nothing: `Bad record n; kept the flows`.

## BIZCALC: a business calculator
category: Money
start: INCLUDE 100.BUSINESS   INCLUDE 100.DATES
start: INCLUDE 100.BIZCALC   BIZ

Markup, margin and selling prices, percent change, tax and discounts,
break-even, growth rates, depreciation tables, and dates for invoices.

### Keys
| Key | Does |
|---|---|
| M | markup and margin; an empty price is worked out from a markup |
| % | percent change |
| T | tax and discount |
| B | break-even |
| G | growth a year |
| D | depreciation, year by year: Straight line, sum of the Years' digits or Declining balance |
| A | days between dates, and the date some days on |
| Q, BREAK | leaves |

## LEDGER: a checkbook
category: Money
start: INCLUDE 100.BUSINESS   INCLUDE 100.LEDGER   BOOK

A checkbook and expense register in a file on the drive, `100.BOOKS`,
one entry a record, `date,amount,category,note`, which any spreadsheet
reads.

### Keys
| Key | Does |
|---|---|
| A | adds an entry: date (ENTER keeps the one shown), amount (in positive, out negative), category, note |
| B | the balance |
| L | lists the entries |
| C | totals each category; case does not count |
| M | totals a month, typed as 2026-12 |
| F | finds entries holding a text, in either case |
| N | names another file |
| Q, BREAK | leaves |

## FOODLOG: food and calories
category: Health
start: INCLUDE 100.FOODLOG   FOOD

What you eat and its calories, kept on the drive, with your usual foods,
a goal for the day and the week at a glance.

### Keys
| Key | Does |
|---|---|
| A | adds what you ate: a food, or part of its name, offers the usual foods that hold it, ENTER taking one; a new one is asked its calories and kept; then the servings (ENTER for 1). A number logs that many calories; below 0 takes them off |
| T | today: eaten, exercise (from `EXLOG`), and what is left of the goal |
| W | the last seven days and their average |
| L | today's entries |
| S | the date (when no clock gives it) and the goal (1800) |
| F | the files: `100.MEALS`, `100.FOODS`, `100.EXERCISE` |
| X, BREAK | leaves |

```text
Eaten 590 kcal, exercise 350
1560 left of 1800
```
With `RTC` included first, the date comes from the clock.

## EXLOG: exercise
category: Health
start: INCLUDE 100.EXLOG   EXERCISE

Your exercise kept on the drive: what, how long, how far, and the
calories, from the activity's MET and your weight; the week against a
goal.

### Keys
| Key | Does |
|---|---|
| A | adds an activity: it, or part of its name, ENTER taking one (a new one is asked its MET); then the minutes and the distance |
| T | today's minutes, distance and calories |
| W | the last seven days, and the week's minutes against the goal (150) |
| L | today's entries |
| S | the date, your weight and the goal |
| F | the files: `100.EXERCISE`, `100.ACTS` |
| X, BREAK | leaves |

Calories are MET x 3.5 x kg / 200 a minute. The first time, twelve
common activities are listed (walk, run, cycle, swim, rowing, weights,
yoga and more). `KG` (the first) or `LB`: kg and km, or lb and miles.

## BODYLOG: weight, pulse, sleep
category: Health
start: INCLUDE 100.BODYLOG   BODY

Your weight, resting pulse, sleep and blood pressure, kept on the
drive, each one's last seven days beside the seven before, and your
BMI.

### Keys
| Key | Does |
|---|---|
| W, R, Z, B | logs weight, resting pulse, hours slept, blood pressure (120/80) |
| A | the averages: the last seven days, and the seven before; the BMI |
| L | the entries of one, oldest first |
| S | the date and your height |
| F | the file: `100.BODY` |
| X, BREAK | leaves |

```text
Weight 82.6 kg, was 83.8
Pressure 122/79, was 128/84
```
`KG` or `LB` as in `EXLOG`. What the records mean for your health is a
matter for your doctor.

## FITCALC: fitness calculators
category: Health
start: INCLUDE 100.FITCALC   FIT

BMI, the calories you use in a day, heart-rate zones, pace, race times,
the most you could lift once, VO2max and body fat. Each asks what it
needs, ENTER keeping what you gave last.

### Keys
| Key | Does |
|---|---|
| B | BMI and its WHO class |
| E | energy: at rest (Mifflin-St Jeor) and in a day, activity 1--5 |
| H | heart-rate zones (Karvonen; maximum 208 -- 0.7 x age) |
| P | pace and speed from a distance and a time (25:30, 1:02:30) |
| R | a race's time from another's (Riegel) |
| M | one-rep maximum (Epley and Brzycki) |
| V | VO2max from a 12-minute run (Cooper) |
| F | body fat from height, neck, waist and hips (US Navy) |
| X, BREAK | leaves |

`KG` or `LB` as in `EXLOG`. The results are estimates.

## INTERVAL: a workout timer
category: Health
start: INCLUDE 100.INTERVAL   TIMER

Rounds of work and rest counted down on the display, a stopwatch with
laps, your pulse from 15 seconds, and paced breathing. The TI-74 has no
beeper: keep it where you can see it.

### Keys
| Key | Does |
|---|---|
| I | work and rest in seconds, the rounds; then `WORK 1/8 0:30`, `REST 1/8 0:15`; a key pauses |
| S | a stopwatch: a key takes a lap, ENTER stops it |
| P | counts 15 seconds while you count your pulse, then asks the beats |
| B | box breathing, 4 seconds each, until a key |
| X | leaves; BREAK stops anything |

A second is `MS`'s thousand milliseconds less `LAG`, the time the display
and keyboard take (130): if a long count runs slow against a watch, make
`LAG` larger.

## DOS: the files on a drive
category: Files
start: INCLUDE 100.DOS   DIR

Disk commands for the HEXTIr, the BackPack drive of the Soigeneris
adapter and other drives, and `FILER`, a browser on the arrows. A name that starts with a digit is a whole spec: `12`, `101.X`.

### Commands
| Command | Does |
|---|---|
| `DIR`, `DIR *.F`, `DIR SUB/` | the catalogue, a pattern, a path |
| `CD SUB`, `CD ..`, `CD /`, `CD` | changes directory; alone, shows it |
| `MD X`, `RD X` | makes a directory, removes an empty one |
| `COPY A B` | copies a text file; to `SUB/` it keeps its name; to `12` it prints |
| `MV A B`, `REN A B` | moves or renames; between drives only |
| `DEL X` | deletes |
| `MORE X` | shows a file |
| `101 DRIVE` | uses drive 101, at its root |
| `VER` | what the drive says it is |
| `SEND text` | commands to the drive: `SEND dev=101,st` |
| `ADAPTER text` | to the Soigeneris adapter: `ADAPTER drv 101` |

### FILER
| Key | Does |
|---|---|
| ↑ ↓ | the entry before, after |
| ENTER, → | opens a directory, shows a file |
| ← | up to the parent directory |
| P | the drive and directory |
| D R C M | deletes (after Y), renames, copies, moves |
| N | a new directory |
| Q, BREAK | leaves |

`DIR` and `MORE` wait for a key at each line unless `DWELL` is 0.

### Safe copies
`COPY` and `MV` never write over a file (`Exists`), or onto itself under
another name (`Same file`); a drive error when they look stops them.
A copy on a drive is read back and compared record by record (`Copy
differs`); `MV` deletes the old file only after that. Device numbers
are decimal in any `BASE`. `FILER` shows `12/181`, the entry and how many,
and reads a long directory a page at a time.

### VERIFY and ROTATE
`INCLUDE 100.VERIFY`: `VERIFY A B` shows `Same: n records` or `Differ at
record n`; `BACKUP A B` copies A over B and compares the copy. Then
`INCLUDE 100.ROTATE`: `3 ROTATE A B` keeps B1 (newest), B2, B3.

## VAULT: passwords
category: Security
start: INCLUDE 100.VAULT   VAULT

Your passwords, enciphered on the drive under a key only your passphrase
opens: a user name and a password for each site, in Speck64/128 counter
mode. The sites' names stay readable, so finding one is quick.

### Keys
| Key | Does |
|---|---|
| F | the sites whose names hold the text (ENTER: all); ENTER shows one's user name, then password |
| A | adds or changes a site: user name, then password (ENTER makes one up) |
| D | deletes a site |
| G | makes up a password: 8 to 24 characters; type at random first |
| P | changes the passphrase |
| X, BREAK | leaves, wiping the key from memory |

The first time it asks a passphrase twice and makes the key. Two files:
`100.PASSWORD` the sites, `100.PASSKEY` the key: keep them together. The
key is no stronger than the passphrase: take five or more words picked
at random. `asm/SPECK` is the cipher's source.

## GRAPH: formulas and numbers as graphs
category: The display
start: INCLUDE 100.FORMULA   INCLUDE 100.LCD
start: INCLUDE 100.CANVAS   INCLUDE 100.GRAPH   GRAPH

A formula in X, or the numbers in a field of a file, drawn on the
display 35 dots wide and 7 high, with its lowest and highest values;
then a step along it shows each point's x and y.

### Keys
| Key | Does |
|---|---|
| F | a new formula in X, as `SIN(X)` (the first) or `X^3-2*X` |
| R | the range of X, -PI to PI at first; each end may be a formula |
| G | draws the formula |
| D | draws a field of a file: fields separated by commas, up to 35 lines |
| ← → | step along the graph, showing x and y |
| Q, BREAK | leaves |

With the libraries it needs, `GRAPH` leaves less than a hundred bytes
free.

## GLYPH: characters of your own
category: The display
start: INCLUDE 100.LCD   INCLUDE 100.GLYPH   GLYPH

Characters drawn dot by dot on the TI-74 and kept as Forth source, and
the TI-74's own characters with their codes.

### Keys
| Key | Does |
|---|---|
| E | edits the character, a row at a time (below) |
| U | puts it into one of the characters 0--6, for use now |
| S | adds it to `100.GLYPHS` as `CREATE name ... C,` for `DEFCHAR` |
| T | the TI-74's characters, six at a time with their codes; the arrows go through them |
| Q, BREAK | leaves |

### Editing
← → choose a dot, SPACE turns it on or off, ↑ ↓ go to another of the
seven rows; C clears the character and I turns every dot over; ENTER
goes back. The character shows at the left as it is made.

## METEOR: through the meteor shower
category: Games
start: INCLUDE 100.LCD   INCLUDE 100.RANDOM
start: INCLUDE 100.METEOR   METEOR

Steer a satellite through a meteor shower. The meteors come from the
right, high or low; the up and down arrows put the satellite above or
below them, and any other key changes it over. Each meteor passed is a
point, and they come faster. The best score stays with the dictionary.
BREAK leaves.

## POKER: video poker
category: Games
start: INCLUDE 100.LCD   INCLUDE 100.RANDOM   INCLUDE 100.GAMES
start: INCLUDE 100.POKER   POKER

Jacks or better, with the card suits drawn on the display. The game
starts with 100 credits, and gives 100 more when they run out.

### Keys
| Key | Does |
|---|---|
| ENTER | deals five cards; after holding, draws new ones for the rest |
| B | changes the bet, 1 to 5 |
| 1--5 | hold a card, or let it go again (an arrow marks it) |
| Q, BREAK | leaves |

### Pays, times the bet
| Hand | Pays |
|---|---|
| Royal flush | 250 (800 for a bet of 5) |
| Straight flush, four of a kind | 50, 25 |
| Full house, flush, straight | 9, 6, 4 |
| Three of a kind, two pair | 3, 2 |
| A pair of jacks or better | 1 |

## BLACKJACK: twenty-one
category: Games
start: INCLUDE 100.LCD   INCLUDE 100.RANDOM   INCLUDE 100.GAMES
start: INCLUDE 100.BLACKJACK   BLACKJACK

Twenty-one against the dealer, with the card suits drawn on the
display. The dealer's second card stays face down until you stand; the
dealer draws to 17 and stands on any 17. A win pays the bet, a blackjack
(an ace and a ten-card, dealt) 3 to 2, and a tie gives the bet back. No
splitting.

### Keys
| Key | Does |
|---|---|
| ENTER | deals from a fresh deck |
| B | changes the bet, 2 to 10 |
| H | takes a card |
| S | stands |
| D | doubles the bet for one card more, on the first two only |
| Q, BREAK | leaves |

## SLOTS: a slot machine
category: Games
start: INCLUDE 100.LCD   INCLUDE 100.RANDOM
start: INCLUDE 100.SLOTS   SLOTS

Three reels of sixteen stops, the fruit drawn on the display. Over all
4096 ways the reels can stop, the machine pays back 3843 for 4096 bet,
94%.

### Keys
| Key | Does |
|---|---|
| ENTER | spins |
| B | changes the bet, 1 to 5 |
| Q, BREAK | leaves |

### Pays, times the bet
| Line | Pays |
|---|---|
| Three sevens, bars, bells | 100, 50, 30 |
| Three cherries | 20 |
| Three oranges or grapes | 15 |
| Three lemons | 10 |
| Cherries on the first two reels | 5 |
| A cherry on the first reel | 2 |

## YACHT: the dice game
category: Games
start: INCLUDE 100.LCD   INCLUDE 100.RANDOM
start: INCLUDE 100.YACHT   YACHT

Twelve rounds, with the dice drawn on the display. A round has up to
three rolls of five dice; then the roll is scored in a category not yet
used.

### Keys
| Key | Does |
|---|---|
| 1--5 | hold a die after a roll, or let it go again (an arrow marks it) |
| ENTER | rolls the others; when scoring, takes the category |
| S | scores now (the third roll does too) |
| arrows | pick a category |
| BREAK | leaves |

### Scores
Ones to sixes score those dice; full house and choice score all five;
four of a kind scores the four; a straight, 1--5 or 2--6, scores 30; a
yacht, five alike, 50.

## SATQSO: a game of satellite passes
category: Games
start: INCLUDE 100.SATQSO   1234 PLAY

Six passes; through each, stations call one at a time:

```text
4:35 W4XYZ  EM73 CW  90s new
```

Time left to LOS, call, grid, mode, the contact's length to 10 s, and
`new` for a grid not worked. W works it: 40 to 60 s on FM, 60 to 80 on
SSB, 80 to 100 on CW, and those who call meanwhile are missed; a contact
not over at LOS is lost. Another key lets it go. The score is the grids
worked, with the best kept. The same number always gives the same passes
and stations. BREAK leaves.

## ASM: an assembler on the TI-74
category: Machine code
start: INCLUDE 100.OPCODES   INCLUDE 100.ASM
start: CREATE CODE 100 ALLOT   CODE ASSEMBLE 100.SRC .

Assembles a TMS7000 source in TI's notation, a file on the drive, into
memory in two passes. The *Forth74 Assembly Language Guide* describes
it, the processor and every instruction.

### Words
| Word | Stack | Does |
|---|---|---|
| `ASSEMBLE` | addr "file" -- u | the file into memory from addr; u bytes made |
| `SYMBOL` | "name" -- n | a label's or constant's value |
| `RUN` | "name" -- | calls the code at a label with `MCALL` |
| `ROUTINE` | addr "name" -- | a word that calls the code at addr |
| `CODE-FILE` | "name" "file" -- | a code word made from the file |

### Source
`label: mnemonic operands ; comment` and `name EQU n`, 80 characters a
line; 24 names, `NEXT` among them, six characters significant. Numbers
`123 0FFh >FF 'c'`, names and `$`, joined by `+` and `-`; no blanks
within an operand. Directives `ORG DB DW DS EQU END`; `DS n` leaves n
bytes, `DS n,b` fills them.

### Operands
| Written | Is |
|---|---|
| `A` `B` `Rn` | registers r0, r1, rn |
| `Pn` | peripheral register |
| `%n` | the byte n (`MOVD`: the word) |
| `@n` `@n(B)` | the address n, n plus B |
| `*Rn` | the address in Rn-1:Rn |
| `%n(B)` | `MOVD`: the word n plus B |
| `n` | where a jump goes: 128 back to 127 on |

### Instructions
`MOV ADD ADC SUB SBB CMP AND OR XOR MPY DAC DSB` and `BTJO BTJZ` take
`B,A Rn,A %n,A Rn,B %n,B Rn,Rn %n,Rn` (`MOV` also `A,B A,Rn B,Rn`).
`MOVP ANDP ORP XORP BTJOP BTJZP` work on `Pn`. `LDA STA CMPA BR CALL`
take `@n @n(B) *Rn`; `MOVD %n,Rn Rn,Rn %n(B),Rn`. `INC DEC INV CLR RR
RL RRC RLC SWAP XCHB PUSH POP DJNZ DECD` take `A B Rn`. `NOP RETS RETI
SETC CLRC TSTA TSTB EINT DINT STSP LDSP IDLE`, `TRAP 0`--`23`.

### Jumps
| Jump | When |
|---|---|
| `JMP` | always |
| `JZ JEQ` / `JNZ JNE` | Z / not Z |
| `JC JHS` / `JNC JL` | C (d $\geq$ s after `CMP s,d`) / not C |
| `JN JLT` / `JPZ JGE` | N / not N |
| `JP JGT` | neither N nor Z |

### Mistakes
`Line n:` unknown mnemonic, bad operands, operands?, unknown name,
defined twice, too many names, too many operands, bad number, no value,
too big, too far, no room, too long (over 80 characters).

### Rules
`MCALL`: r0--r15 from `MREGS` and back; use r0--r31, keep SP (r33 at the
start) below r75, end with `RETS`. A code word: top of stack r10:r11,
r8:r9 points to the second item; A, B, r14--r27 free; keep r4--r7,
r12--r13; end `BR @NEXT`. `TRAP 20` and a byte call the operating
system: KEYIN 04h, DSPCHR 12h, CLRDSP 17h, CHKBRK 1Fh.

## MONITOR: a machine-language monitor
category: Machine code
start: INCLUDE 100.OPCODES   INCLUDE 100.DISASM
start: INCLUDE 100.MONITOR   MON

Memory shown, changed and searched in hexadecimal, code disassembled,
and routines called, at the Forth prompt. Every number is hex; the
register numbers of `R` are decimal.

### Commands
| Command | Does |
|---|---|
| `MON` | shows the commands |
| `D addr` | memory, 8 bytes a line: ENTER or ↓ on, ↑ back |
| `U addr` | the instructions, one at a time: ENTER or ↓ on |
| `M addr` | changes memory: two hex digits replace a byte, ENTER or ↓ keeps it, ↑ goes back |
| `G addr` | calls the code with `MCALL`, shows A and B |
| `R` | r0--r15 in `MREGS`, four a screen |
| `R n hh` | sets register n to hh |
| `F from to hh` | fills memory |
| `C from to n` | copies n bytes |
| `S from to hh` | finds a byte: ENTER for the next |
| `L addr file` | `BLOAD` |
| `W addr n file` | `BSAVE` |

`D` and `U` go on where they were left when no address is given; any
other key leaves a display, and BREAK stops a command.

### Example
```text
L 2FA3 100.MULCODE      0002 bytes
U 2FA3                  2FA3 MPY B,A
R 0 C8  R 1 96
G 2FA3                  A=75 B=30
```

### The disassembler
`DISASM` alone: `HEX 4000 DIS DIS DROP DECIMAL` shows two instructions;
`INSTR ( addr -- addr' )` leaves one's text in `OUT$ #OUT`.

## ASCII: the character table
category: Machine code
start: INCLUDE 100.ASCII   ASCII

A character's code in decimal, hex, octal and binary, the names of the
control codes and the CTL key that types them, or the table sixteen to a
line.

### Keys
| Key | Does |
|---|---|
| any character | shows it |
| ←, → | back and on |
| ↑, ↓ | sixteen back and on |
| ENTER | asks a code: decimal, `$` hex, `%` binary, `&` octal |
| CLR | the table, sixteen to a line, and back |
| BREAK | leaves |

```text
065 41h 101o 01000001 'A'
001 01h 001o 00000001 SOH ^A
40h @ABCDEFGHIJKLMNO
```
The TI-74 shows `\` as a yen sign and `~` as an arrow.

## TICHAR: characters and sprites
category: TI-99/4A
start: INCLUDE 100.TICHAR   DESIGN

An 8 by 8 character or a 16 by 16 sprite for the TI-99/4A, drawn a row at
a time, shown as it will look in the TI-74's own characters, and given
as the hex of `CALL CHAR` and the Editor/Assembler's `DATA` lines.

### Keys
| Key | Does |
|---|---|
| arrows, SPACE | move; turn a dot on or off |
| C, I | clears; inverts |
| M, F, R | mirrors; flips; turns a quarter clockwise |
| S | 8 by 8 or 16 by 16 |
| H | takes a pattern's hex: 16 digits, or 64 for a sprite |
| N | the character code (128) |
| ENTER | each character's code and hex, then its `DATA` line |
| W | adds `CALL CHAR` and `DATA` lines to `100.CHARS` |
| BREAK | leaves |

```text
R 4 #.#..#.# A5
128 3C4281A5A599423C
DATA >3C42,>81A5,>A599,>423C
```
The row, `#` for a dot (`*` and `+` at the cursor), its hex, and the
pattern as it looks at the right. A sprite is four characters, the first
code a multiple of 4: n the top left, n+1 bottom left, n+2 top right,
n+3 bottom right.

## TI99REF: a TI-99/4A reference
category: TI-99/4A
start: INCLUDE 100.TI99REF   TIREF

Colour codes, character sets, the sound chip's bytes for a note, the
speech synthesizer's bytes for an address, the memory map and the VDP's
tables, a screen at a time.

### Keys
| Key | Does |
|---|---|
| C | the colours, TI BASIC's numbers and the VDP's |
| S | a code's set: TI BASIC 1--16 (32--159), Extended BASIC 0--14 (30--143) |
| N | a note (A4, C#5, Bb3) or Hz: the TMS9919's divider (111860.8 / Hz) and the bytes of tones 1, 2 and 3 |
| A | a speech address: the Load-Address bytes, Speak, and the `CALL LOAD` |
| M | the memory map |
| V | the VDP's tables as the Editor/Assembler sets them, and sprites |
| BREAK | back to the menu; leaves |

```text
A4 440.00 Hz, divider 254
Bytes >8E,>0F: 440.4 Hz
>42 >48 >4D >41 >40 then >50
```
