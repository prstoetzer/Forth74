# More applications {#more-applications}

The other applications are programs to use rather than words to build
on. Each is loaded with `INCLUDE`, after the libraries it needs, and
then started by a word of its own; the menu programs take one key for
each choice, and ask for numbers with a prompt where the number is
typed, ended by ENTER (the left arrow takes a character back). Q or
BREAK leaves a menu, and BREAK leaves any question.

## SKY: the Sun and the Moon {#app-sky}

`SKY` gives, for a place and a day, the times the Sun rises and sets,
its highest point, civil, nautical and astronomical twilight, the Moon's
rising and setting, its phase and age, the next new and full moons,
where the Sun and the Moon are at a given time, and the Moon's distance
and path loss for EME (moonbounce). The Sun is good to about a minute,
the Moon to a few minutes; the methods are the low-precision ones of
the *Astronomical Almanac*.

```forth
INCLUDE 100.SKY
SITE 38.88 -77.10   ZONE -5   DATE 2026-12-13
SUN
MOON
AT 21:30
EME 144.1
```

`SITE` takes the latitude and longitude (west negative), or `GRID` a
locator, for the middle of its square; `ZONE` the local time's
difference from UTC in hours; `DATE`
the day. Times shown are local. Each command shows its results a screen
at a time, a key for the next:

```text
Sun 07:18 16:47
Noon 12:03 el 27.9
Civil 06:48 17:17
Nautical 06:15 17:50
Astro 05:43 18:23
Moon 10:38 21:00
18% waxing age 4.15
New moon 01-07 15:25
Full moon 12-23 20:38
Sun az 284.5 el -54.
Moon az 253.4 el -6.12
Distance 403154 km
Path loss 252.9 dB
```

`--:--` stands for an event that does not happen that day. `AT 21:30`
shows the azimuth and elevation of the Sun and the Moon at that time;
`EME 144.1` then shows the Moon again, its distance, and the path loss
of an echo at 144.1 MHz. The results above agree with PyEphem's within
a minute for the Sun and four minutes for the Moon, whose rising and
setting PyEphem puts at 10:41 and 20:56.

## ORBITAL: what the elements say {#app-orbital}

`ORBITAL` lists what a satellite's orbital elements say about its orbit:
its type, size and shape, its heights and speeds at apogee and perigee,
the footprint it sees, how the Earth's bulge turns the orbit, whether it
is sun-synchronous, how fast it sinks, and, for a geostationary
satellite, the longitude it stands over. It reads `SATTRACK`'s element
file, `100.SATS` (section \ref{elements}), and needs no library.

```forth
INCLUDE 100.ORBITAL
ORBITAL AO-7
ORBITS
```

`ORBITAL` looks through the file for a satellite whose name holds the
text, in capitals or small letters, and asks, `Show AO-7?`, the name in
capitals: ENTER takes it, any other key looks further. The orbit then shows a screen at a time, a key for the next;
BREAK leaves at any point. For AO-7, from the elements the tests use:

```text
AO-7 rev 30000
Epoch 2026-12-11 06:30:15
Type LEO, near-circular
Inclination 101.98 retrograde
Period 114.87 min
Mean motion 12.5363 rev/day
Semi-major axis 7827 km
Eccentricity 0.0012
Apogee 1459 km, 7.13 km/s
Perigee 1440 km, 7.14 km/s
Footprint 7866 to 7909 km
Node moves 1.01 deg/day
Sun-synchronous
Perigee moves -1.909 deg/day
Next track 28.7 deg west
No decay shown
```

`ORBITS` goes through the whole file, a line for each satellite with
its type and its perigee and apogee heights, `AO-7 LEO 1440x1459`; ENTER
shows that one in full and then goes on, another key goes to the next.
`FILE 100.OTHER` reads another file, as in `SATTRACK`.

The semi-major axis comes from the mean motion by Kepler's third law,
the heights from it and the eccentricity, above the equatorial radius,
6378.137 km, and the speeds by the vis-viva equation. The footprint is
the diameter of the circle of the Earth that sees the satellite above
the horizon, 2*R*acos(R/r), at perigee and at apogee. The Earth's
equatorial bulge, its J2 term, turns the plane of the orbit (the node)
and the orbit within its plane (the perigee) by the amounts shown; an
orbit is *sun-synchronous* when its node keeps pace with the Sun,
moving east 0.9856 degrees a day, here within 0.05, so that it crosses
the equator at the same local time all year, as AO-7 does. The perigee
stands still at the *critical inclinations*, 63.4 and 116.6 degrees,
which is why Molniya orbits use them. Between one orbit and the next
the Earth turns under the satellite, and the next track crosses the
equator further west by the amount shown. `MEAN_MOTION_DOT` gives how
fast the satellite sinks, taken as in a two-line element set, half the
rate the mean motion changes; a satellite whose mean motion is not
rising has `No decay shown`. A satellite with a period of a sidereal day
and a nearly circular orbit also gets the longitude it stands over at
the epoch, east or west, from Greenwich's sidereal time then.

The type is worked out in this order:

| Type | When |
|------|------|
| `GEO`, `GSO` | a period within about 14 minutes of a sidereal day, the orbit nearly circular: `GEO` within a degree of the equator, `GSO` (geosynchronous) otherwise |
| `Tundra` | the same period, eccentric, at the critical inclination |
| `Molniya` | half that period, an eccentricity over 0.5, at the critical inclination |
| `HEO` | any other eccentricity over 0.25 |
| `LEO`, `MEO` | an apogee below 2000 km; below 35 000 km |
| `above GEO` | anything higher |

The shape is circular for an eccentricity below 0.001, near-circular
below 0.01, elliptical below 0.25, and highly elliptical above. The
inclination is called critical within half a degree of the critical
inclinations, equatorial within a degree of the equator, polar within
two degrees of 90, and otherwise prograde or retrograde. The tests
work out every screen in Python, from the same elements by the same
formulas, and compare.

## SOLVER: mathematics on a formula {#app-solver}

`SOLVER` works on a formula in X typed in algebraic notation: its value,
a table of it, a root, its integral, its derivative, and its smallest
and largest values on an interval. It needs `FORMULA`, and its formulas
are written the way chapter \ref{mathematics} describes, so `SIN(X)/X`
and `EXP(-X^2)` work, and the constants A, B and C can be set and used.

```forth
INCLUDE 100.FORMULA  INCLUDE 100.SOLVER  SOLVE
```

| Key | Does |
|--------|-----------------------------------|
| F | shows the formula (`X^3-2*X-5` to begin with) and asks for a new one; ENTER keeps it |
| = | sets a constant: `A=9.81` |
| V | f at an X |
| T | a table of f, from, to, step |
| R | a root between two values where f changes sign, or at one of them where f is 0 |
| I | the integral between two values |
| D | the derivative at an X |
| M | the smallest and the largest values between two values |
| Q, BREAK | leaves |

Wherever a number is asked for, a formula will do: `PI/4`. With the
first formula, R between 1 and 3 gives `x=2.094551482`, I from 0 to 2
gives `Integral -10.`, D at 2 gives `f'=10.`, and M between -1 and 1
gives the minimum at 0.8164965 (f = -6.088662108) and the maximum at
-0.8164965 (f = -3.911337892). With `SIN(X)/X`, I from 1 to PI gives
0.9058539816.

R uses the Illinois method, which keeps the root between the two values
and closes in fast; I uses Simpson's rule, halving the steps until two
results agree to about nine digits; D a central difference of the fourth
order; M a golden-section search, which finds a smallest or largest
value inside the interval to about eight digits in x, and needs the
function to have only one of each there.

## LOGBOOK: a station log {#app-logbook}

`LOGBOOK` keeps a log of contacts in an ADIF file on the drive, which
logging programs and LoTW's TQSL read as it is. It is built for working
portable, through satellites in particular: few keys to a contact, the
earlier contacts with a call shown as soon as it is typed, and the
grids worked counted.

```forth
INCLUDE 100.LOGBOOK  LOG
```

| Key | Does |
|--------|-----------------------------------|
| S | the station: UTC date (as 20261213; asked only when no clock answers), band, mode, satellite, your call and grid |
| Q | logs a contact: the call (earlier contacts with it are shown), the time (hhmm UTC), the grid, the reports sent and received, and a note |
| D | looks a call up |
| N | counts the contacts and the different 4-character grids, as many as free memory holds (then a `+`; `0+` when there is no room for any) |
| L | lists the log |
| F | names the file, `100.LOGADI` to begin with |
| B | backs the log up, when `VERIFY` is loaded first |
| X, BREAK | leaves |

Each field shows what it holds: ENTER keeps it, typing replaces it, and
`-` empties it. Choosing the mode sets the reports to 599 for CW and 59
for the rest. The menu shows the last call logged. A contact through
AO-91 is written as these three lines, the first two broken here to fit
the page:

```text
<QSO_DATE:8>20261213 <TIME_ON:4>1830 <CALL:4>W1AW <BAND:2>2M
    <MODE:2>FM <RST_SENT:2>59 <RST_RCVD:2>59
<GRIDSQUARE:4>FN31 <SAT_NAME:5>AO-91 <PROP_MODE:3>SAT
    <STATION_CALLSIGN:4>N8HM <MY_GRIDSQUARE:4>FM18 <COMMENT:10>First pass
<EOR>
```

after a header line that starts a new file. ADIF allows a record over
several lines, and `LOGBOOK` keeps its lines to 120 characters, within
the drive's records of 128. Calls, grids, bands and
modes go into capitals; notes keep their case, and BREAK in a note
leaves the next contact's call in capitals again. `LOGBOOK` reads a log
in capitals, so tags and calls that another program wrote in small
letters (`<call:4>w1aw`) are found and counted, and shown in capitals;
the file itself is not changed. A value is taken from after the `>`
that ends its tag, past a type if there is one (`<call:4:s>w1aw`), and
no further than its line holds.

On a BackPack, start the log on the TI-74, or ready a log made on a
computer before adding to it there: the records `LOGBOOK` adds have no
ends of lines, and after a computer's lines they run together, so that
grids and dates are missed. Copying the log with `DOS` (`COPY LOGADI
LOG2`, then `-DOS`, and F to log into `100.LOG2`) writes it as the
drive's records; so does `tools/bpfile.py pack` on the computer
(section \ref{dos-safe}).

### The clock and the backup

With `RTC` loaded before it, `LOGBOOK` takes each contact's date and
time from the clock, in UTC, the moment the call has been typed, and
offers the time as the field's value: ENTER keeps it. Typing another
time, for a contact logged afterwards, brings the date's question as
well, with the clock's date to keep or change. `S` then asks no date,
since the clock gives it. A clock that keeps local time needs `RTC`'s
`ZONE` (section \ref{lib-rtc}); with `-300 TO ZONE`, a contact at 22:00
on New Year's Eve in New York is logged as `20270101` at `0300`, as the
tests check.

```forth
INCLUDE 100.RTC  INCLUDE 100.VERIFY  INCLUDE 100.LOGBOOK  LOG
```

With `VERIFY` loaded before it, B copies the log to another file,
`100.LOGBAK` to begin with or another drive's (`101.LOGADI`), and reads
the copy back and compares it, showing `Copied and checked:` and the
records; an older backup is written over, and one already the same is
left alone (section \ref{lib-verify}). With `ROTATE` loaded as well,
after `VERIFY`, B keeps three generations, `100.LOGBAK1` the newest
(section \ref{lib-rotate}).

The free memory decides how many grids `N` can count and how fast B
works:

| Loaded | Free | Grids `N` counts |
|--------|-----:|-----------------:|
| `LOGBOOK` | 3007 | 735 |
| `RTC`, `LOGBOOK` | 1535 | 367 |
| `RTC`, `VERIFY`, `LOGBOOK` | 339 | 68 |
| `VERIFY`, `ROTATE`, `LOGBOOK` | 1108 | 261 |

`N` keeps a grid in 4 bytes of what is free above 64, and shows a `+`
when it runs out of room. `RTC`, `VERIFY` and `ROTATE` together leave
too little room for `LOGBOOK`: load `RTC` and `VERIFY` for the clock and
a backup, or `VERIFY` and `ROTATE` for generations of backups.
Generations are also made without `LOGBOOK`, at the prompt, after X and
`-LOG` to take `LOGBOOK` away, as `3 ROTATE 100.LOGADI 101.LOG`. With
little memory, B copies and compares a long log in many small parts,
slowly: with `RTC` and `VERIFY` loaded, a backup of a 300-contact log
that has grown takes about 50 minutes, and with `VERIFY` and `ROTATE`
three generations of it take about 18 (section \ref{lib-verify}).
For a long log, back up with `LOGBOOK` taken away, at the prompt: on a
log of 100 contacts, a `BACKUP` made after `-A` below read the drive
about a fourteenth as often as B, the reloading counted (Astra's
measurements on the emulator). For a short log, B is the quicker.
`LOGBOOK` works in decimal, whatever `BASE` is, and leaves `BASE` as it
was.

To keep the clock and still make generations, load `ROTATE` and
`LOGBOOK` in turn, each after a marker, with `RTC` and `VERIFY` below
them. With a clock five hours behind UTC:

```forth
INCLUDE 100.RTC  INCLUDE 100.VERIFY  -300 TO ZONE
MARKER -A  INCLUDE 100.LOGBOOK  LOG
```

and after X, for three generations, and then to log again:

```forth
-A  MARKER -A  INCLUDE 100.ROTATE  3 ROTATE 100.LOGADI 100.LB
-A  MARKER -A  INCLUDE 100.LOGBOOK  LOG
```

`-A` takes away all that came after the marker, the mark `INCLUDE`
leaves for each file as well as the words, so each turn leaves the same
memory free, 327 bytes with `LOGBOOK`; `ZONE` and the clock stay as
they were, but `LOGBOOK`'s station and file names start afresh, to be
set again with S and F. For one copy rather than generations,
`-A  BACKUP 100.LOGADI 100.LOGBAK`, and then the marker again before
`LOGBOOK`. The backup's name must be none of the log's own: keep
`100.LOGADI` apart from `100.LB1` to `100.LB3`.

A contact is added to the end of the log. If the drive cannot be read
when `LOGBOOK` looks for the log, it shows the error, as `I/O error 5`,
and writes nothing: only a log that is not there at all is started
afresh. `LOGBOOK`'s words keep clear of Forth74's own, so that `SAVE`,
for one, still saves the dictionary.

### GRIDSET: every grid square in the log

`N` counts as many grids as `LOGBOOK` can keep in the free memory.
`GRIDSET`, a library, counts every square in the log, with a bit for
each of the 32 400 there are. It reads the file `LOGBOOK` writes, and
leaves it alone. With `BITSET`, it takes 5 284 bytes, so it is loaded
on its own, after `COLD`:

```forth
COLD
INCLUDE 100.BITSET  INCLUDE 100.GRIDSET
TALLY 100.LOGADI         S" FN31" WORKED? .
```

`TALLY` shows the number of squares, as `2 grids`, and `WORKED?` asks
about one. A contact counts when its record ends, with the first four
characters of its `<GRIDSQUARE:n>` field in either case; a square that
is not one (`ZZ00`) is left out, and `MY_GRIDSQUARE` is not looked at.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `TALLY` | "file" -- | counts the squares in a log and shows how many |
| `WORKED?` | c-addr u -- flag | true if the square (4 characters or more) is in the log |
| `GINDEX` | c-addr u -- i | the square's number: AA00 is 0, RR99 is 32399 |

## TVMCALC: a financial calculator {#app-tvmcalc}

`TVMCALC` is a financial calculator on `FINANCE` and `BUSINESS`, worked
as an HP-12C or a BA II Plus is: type a number and press the key of the
value it is, or press the key alone to work that value out.

```forth
INCLUDE 100.FINANCE  INCLUDE 100.BUSINESS  INCLUDE 100.TVMCALC  TVM
```

| Key | Does |
|--------|-----------------------------------|
| digits . - E | type a number; CLR clears it, the left arrow takes a character back |
| N I V M F | store the number as N, I%YR (a year), PV, PMT or FV; without a number, work it out |
| up, down | show the other values |
| P | stores payments a year (12) |
| B | payments at the beginning or the end of periods |
| A | amortizes the next payments, as many as typed, or 1: balance, principal, interest |
| S | a schedule, year by year: interest, principal and balance |
| R | the effective rate of the typed rate, or of I%YR |
| C | clears everything |
| Q, BREAK | leaves |

`360N 6.5I 250000V 0F M` shows the payment of the mortgage in chapter
\ref{finance-and-business}, and `12A` its first year:

```text
PMT  -1,580.17 END 12/yr
Bal 247,205.69 after 12
Principal -2,794.31
Interest -16,167.73
```

A value that has no answer, such as a rate when every value has the
same sign, shows `No solution` and keeps the old value. A number that
cannot be read, such as `-.`, shows `Bad number`, and nothing is stored
or worked out.

## CASHCALC: investments from cash flows {#app-cashcalc}

`CASHCALC` analyses cash flows with `CASHFLOW` and `BUSINESS`, and keeps
them in a file on the drive.

```forth
INCLUDE 100.CASHFLOW  INCLUDE 100.BUSINESS  INCLUDE 100.CASHCALC  CASH
```

| Key | Does |
|--------|-----------------------------------|
| E | enters the flows: CF0, then each amount and how many periods it lasts; an empty amount ends them |
| L | lists them |
| N | asks a rate, and gives NPV, NFV, the profitability index and the discounted payback |
| I | the IRR |
| M | the MIRR, from a finance and a reinvestment rate |
| P | the payback period |
| S, O | saves the flows to a file (`100.FLOWS`), opens one |
| Q, BREAK | leaves |

With -1000, 300.50, and 400 for three periods, N at 10% gives:

```text
NPV 177.49
NFV 259.87
Index 1.177491633
Discounted payback 3.35033625
```

The file holds a flow to a record, amount and periods, as
`-1000.00,1`, which a spreadsheet reads. Opening a file reads and checks
every record before the flows are touched: a record that is not an
amount and a number of periods, from 1 to 32 767 in at most five digits
with nothing after them, or that is too long, stops the opening with
`Bad record`, its number and `kept the flows`, and the flows entered
before stay as they were. An amount left empty or blank (`,1`) is such a
record, though `0,1` is a flow of nothing. `CASHCALC` works in decimal,
whatever `BASE` is.

## BIZCALC: a business calculator {#app-bizcalc}

`BIZCALC`, on `BUSINESS` and `DATES`, answers the everyday questions:
selling prices, changes, tax and discounts, break-even, growth,
depreciation tables, and dates for invoices.

```forth
INCLUDE 100.BUSINESS  INCLUDE 100.DATES  INCLUDE 100.BIZCALC  BIZ
```

| Key | Does |
|--------|-----------------------------------|
| M | markup and margin from a cost and a price; an empty price is worked out from a markup |
| % | the percentage change from an old value to a new |
| T | a discount, then tax on what is left |
| B | the break-even units and sales from fixed costs, a price and a cost each |
| G | the growth rate a year |
| D | depreciation year by year: Straight line, sum of the Years' digits, or Declining balance (at 200% unless another factor is given) |
| A | the days between two dates, actual and 30/360, and the date and weekday some days after a date |
| Q, BREAK | leaves |

For example, A with 2026-01-01 and 2026-12-31 gives `Days 364 30/360
360`, then 90 days after 2026-12-13 gives `2027-03-13 Sat`.

## LEDGER: a checkbook {#app-ledger}

`LEDGER` keeps a checkbook and expense register in a file on the drive,
on `BUSINESS`: entries with a date, an amount, a category and a note,
the balance, a list, totals by category, a month's money in and out,
and a search.

```forth
INCLUDE 100.BUSINESS  INCLUDE 100.LEDGER  BOOK
```

| Key | Does |
|--------|-----------------------------------|
| A | adds an entry: the date (ENTER keeps the one shown), the amount (money in positive, out negative), a category and a note |
| B | the balance and the number of entries |
| L | lists the entries |
| C | the total for each category (twelve at most: a thirteenth shows `More than 12 categories`); `Food`, `FOOD` and `food` are one category, shown as first written |
| M | money in, money out and the difference for a month, typed as `2026-12` |
| F | the entries holding some text, in capitals or small letters |
| N | names another file (`100.BOOKS` to begin with) |
| Q, BREAK | leaves |

Each entry is a record such as `2026-12-01,-1200.00,RENT,Flat`, so any
spreadsheet reads the file as CSV.

## AGENDA: appointments {#app-agenda}

`AGENDA` keeps appointments by date and time in a file on the drive,
and shows them one at a time, in order, with the day of the week. It
needs no library; with `RTC` loaded first, it takes today and the time
from the clock.

```forth
INCLUDE 100.AGENDA  AGENDA
```

| Key | Does |
|--------|-----------------------------------|
| A | adds one: the date (yyyymmdd), the time (hhmm, or `-` for none) and what, 14 characters |
| N | shows what is still to come: from now, by the clock, or from the last date typed |
| L | shows what comes from a date on |
| P | deletes all before a date, after Y |
| F | names the file, `100.APPTS` to begin with |
| B | backs the agenda up, when `VERIFY` is loaded first |
| X, BREAK | leaves |

The fields keep what they held, as in `LOGBOOK`: ENTER keeps it. A date
or a time that cannot be stops with `Bad date` or `Bad time`: 29
February only in a leap year, hours to 23, minutes to 59. N and L show an
appointment at a time, a day's appointments with no time first:

```text
Mo 14 Dec       Holiday
Mo 14 Dec 15:30 Dentist
2027:
Tu  5 Jan 09:00 Gym
```

A new year is shown by itself first, as `2027:`. On each appointment, D
deletes it, X or BREAK stops, and any other key goes on to the next;
after deletions, `AGENDA` writes the file again, in order, reads it back
to check it, and shows how many it deleted. N, by the clock, leaves out
the day's appointments whose time has gone, but not those with no time.

The file holds an appointment to a line, as `20261214 1530 Dentist`, so
any editor reads and writes it; `A` adds a line to its end, and the
order is put right as the file is read. `AGENDA` reads the whole file
into the free memory to sort it, which holds about 90 appointments with
`AGENDA` alone and about 50 with `RTC` as well, and stops with `Too many`
rather than show part of them;
P makes room. With no appointments to show, N and L say `Nothing`.
`AGENDA` works in decimal, whatever `BASE` is.

With `VERIFY` loaded before it, B backs the agenda up, to `100.APPTBK`
to begin with, reading the copy back and comparing it, as `LOGBOOK`'s B
does; with `ROTATE` as well, it keeps three generations, `100.APPTBK1`
the newest. `VERIFY`, `ROTATE` and `AGENDA` together leave 1024 bytes,
room for about 30 appointments.

## SATQSO: a game of satellite passes {#app-satqso}

`SATQSO` is a game for the one-line display, of working stations through
satellite passes. It needs no library, and no clock: its clock is
simulated.

```forth
INCLUDE 100.SATQSO  1234 PLAY
```

Six passes come over, each of six to fourteen minutes, and through each
pass stations call, one at a time:

```screen
INCLUDE 100.SATQSO
1234 PLAY


```

The display shows the time left before the satellite sets (LOS), the
call, the grid, the mode, how long the contact would take, to the
nearest 10 seconds, and `new` for a grid not worked yet. W works the
station: a contact takes 40 to 60 seconds on FM, 60 to 80 on SSB and 80
to 100 on CW, and the stations that call meanwhile are missed. A contact
not over by LOS is lost, and with it the rest of the pass; one whose
length, as shown, is just the time left may be lost by a few seconds. Any other key
lets the station go, and the next calls a few seconds later. Half the
stations call from a dozen busy grids, the rest from anywhere, so a
station is worth working for a new grid more than for one more contact.
The score is the grids worked; after six passes the game shows it, the
contacts, and the best score so far.

The number given to `PLAY` chooses the passes and the stations, and the
same number always brings the same ones, whatever is worked, so a game
can be played again another way: with 1234, working every station that
calls scores 29 grids, and working only the new grids whose length, as
shown, fits the time left scores 37, as the tests check against a model
of the game in Python that sees only what the display shows. BREAK
leaves.

## ADIFCHK: an ADIF log checked {#app-adifchk}

`ADIFCHK` reads an ADIF log, `LOGBOOK`'s or another program's, and shows
each contact that lacks a field it needs, and each contact logged twice.
It needs no library.

```forth
INCLUDE 100.ADIFCHK  CHECK 100.LOGADI
```

A contact needs a call, a date, a time, a band or a frequency, and a
mode, which LoTW asks for, and one through a satellite (`PROP_MODE` of
`SAT`) the satellite's name; a field that is there but empty
(`<MODE:0>`), or holds only blanks (`<CALL:4>` and four spaces), counts
as missing. A contact repeats another when its call, date, time to the
minute, band and mode are the same, in capitals or not and in any order
of fields; a contact with a frequency and no band is compared by the
frequency as it is written, every digit of it, so that 14.050 and 28.050
are two contacts, and so are 10489.55001 and 10489.55002; `ADIFCHK`
works out no band from a frequency, and 14.05 and 14.050 are two
frequencies. Fields at the end of the file with no `<EOR>` after them
are shown as a contact with `no EOR`, and counted as short: a log cut
off in its last contact. Each finding is a line, which waits for a key;
BREAK stops:

```text
2 K1ABC: no MODE
3 W1AW: as 1
4 N8HM: no SAT_NAME
6 ?: no CALL
6 contacts, 3 short, 1 twice
```

The contacts are counted from 1, after the header, and `?` stands for a
missing call. The last line is the whole log. For repeats, each contact
keeps two 16-bit sums of its five fields, a rolling sum and a CRC-16, as
many as free memory holds, 964 with `ADIFCHK` alone; a `+` after
`twice` says that later contacts had no room and were not compared. Two
different contacts would have to share both sums to be taken for one, a
chance of about one in four billion for a pair. A value must be on its
tag's line, as `LOGBOOK` writes them; `ADIFCHK` works in decimal,
whatever `BASE` is.

