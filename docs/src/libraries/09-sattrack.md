# SATTRACK: satellite tracking {#sattrack}

`SATTRACK` turns the TI-74 into a satellite tracker for portable
operation: where a satellite is now, its Doppler-shifted frequencies,
where it passes over, when it is in sunlight, and every coming pass,
with a table of azimuth, elevation and frequency for pointing an antenna
by hand through a pass. It takes the whole dictionary (44 bytes are left
after it) and needs a drive for the orbital elements.

The orbit is worked out by James Miller G3RUH's Plan13 method,
published in 1990 and used by many tracking programs since: a Keplerian
orbit with the
precession of the node and perigee that the Earth's flattening causes,
the slow decay of the orbit from the elements' first derivative of the
mean motion, the Sun from its mean orbit, and the observer on the WGS-84
ellipsoid. It is written for the TI-74's floats, carrying 16 digits, and
checked against a Python transcription of the same method
(`tests/plan13.py`): positions agree to within a ten-millionth of a
degree, and every pass, its times, azimuths, highest point and sunlight,
to the second.

## Elements {#elements}

`SATTRACK` reads orbital elements as OMM (CCSDS Orbit Mean-Elements
Message) fields, the form CelesTrak, Space-Track and AMSAT publish
general perturbations (GP) data in, from a file on the drive, one
satellite to a record:

```text
OBJECT_NAME,EPOCH,MEAN_MOTION,ECCENTRICITY,INCLINATION,RA_OF_ASC_NODE,
ARG_OF_PERICENTER,MEAN_ANOMALY,REV_AT_EPOCH,MEAN_MOTION_DOT[,DOWN,UP]
```

DOWN and UP, the satellite's downlink and uplink frequencies in MHz, are
optional. A record holds at most 128 characters, so the fields have to be
written compactly, and `tools/omm2sat.py` does that from GP data in any
of its usual forms: OMM JSON (CelesTrak's `FORMAT=json`, Space-Track,
and AMSAT's daily bulletin, whose `AMSAT_NAME` it uses as the name), OMM
CSV, OMM XML, OMM KVN, and old two- and three-line element sets.

AMSAT's daily bulletin of the amateur satellites is at
[orbdata.amsat.org](https://orbdata.amsat.org), made again by 00:00 and
12:00 UTC each day, in these forms:

```text
https://orbdata.amsat.org/gpdata/current/daily-bulletin.json   OMM JSON
https://orbdata.amsat.org/gpdata/current/daily-bulletin.xml    OMM XML
https://orbdata.amsat.org/gpdata/current/daily-bulletin.kvn    OMM KVN
https://orbdata.amsat.org/tle/current/daily-bulletin.txt       TLEs
```

`--amsat` fetches the JSON, and an address may be given in place of a
file; AMSAT asks that a program fetch the bulletin no more than twice a
day, a few minutes after those times. The TLE file holds only the
satellites numbered up to 69999, and the OMM forms all of them.

```text
python3 tools/omm2sat.py --amsat -o SATS
python3 tools/omm2sat.py daily-bulletin.json -o SATS
python3 tools/omm2sat.py amateur.csv --select AO-7,SO-50,ISS --freq freqs.csv -o SATS
python3 tools/omm2sat.py gp.tle --short -o SATS
```

`--select` keeps the satellites whose names contain one of the texts, or
whose catalogue numbers are given; `--freq` names a CSV file of
name-or-number, downlink and uplink lines. To both, an OSCAR number is
the same with the leading zero AMSAT's names give it or without (`AO-7`
finds `AO-07`); `SATTRACK`, though, looks in the names as the file has
them, so with AMSAT's names it is `LOAD AO-07`. `--short` uses an OSCAR
designation in brackets as the name, so that `OSCAR 7 (AO-7)` becomes
`AO-7`. Copy the result to the drive as `SATS`, the file `SATTRACK`
looks for; `FILE 100.OTHER` names another. Two records from it, each a
single line in the file, broken here to fit the page:

```text
AO-07,2026-12-13T06:39:51.196,12.53701004,.00123747,101.985,2.3536,
    148.8481,222.6392,38296,-5E-7,145.95,432.15
ISS (ZARYA),2008-09-20T12:25:40.104,15.72125391,.0006703,51.6416,
    247.4627,130.536,325.0288,56353,-2.182E-5,145.8,145.99
```

### Keying elements in: SATKEY {#app-satkey}

Away from a computer, `SATKEY` takes a satellite's elements typed in
from GP data on paper or on a screen, as CelesTrak and AMSAT give them in
OMM form (JSON, KVN, CSV or XML), and keeps them in the file that
`SATTRACK`, `EQX`, `ORBITAL` and `ORBVIEW` read. It asks for the name to
load the satellite by, then for each field the trackers need, by its OMM
keyword and in the order the GP data gives them, so that a printout is
read from the top down and the fields it does not ask for (`OBJECT_ID`,
`NORAD_CAT_ID`, `BSTAR` and the rest) are passed over:

```screen
INCLUDE 100.SATKEY
SATKEY
AO-7
2026-12-13T06:39:51.196416
12.53701004
0.0012374
101.985
2.3536
148.8481
222.6392
38296
-5e-07
145.95
432.15{ENTER}
```

| Asked | Typed |
|-------|-------|
| `Name` | what `LOAD` will find it by: the `OBJECT_NAME`, AMSAT's `AMSAT_NAME` or a name of your own, up to 24 characters |
| `EPOCH` | as `2026-12-13T06:39:51.196416`; any marks between the numbers will do |
| `MEAN_MOTION` | revolutions a day, 0.01 to 20 |
| `ECCENTRICITY` | from 0 to less than 1 |
| `INCLINATION` | 0 to 180 degrees |
| `RA_OF_ASC_NODE`, `ARG_OF_PERICENTER`, `MEAN_ANOMALY` | 0 to 360 degrees |
| `REV_AT_EPOCH` | a whole number, up to 8 digits |
| `MEAN_MOTION_DOT` | -1 to 1, as `0.00016717` or `-5e-07` |
| `Downlink MHz`, `Uplink MHz` | left empty for none |

Each field is checked when ENTER ends it, and asked again, with what was
typed, if it is wrong: `Not a number`, `From 0 to 1` and the like. The
left arrow takes back a character and CLR clears the field. The up arrow
goes back a field: ENTER keeps what it holds, the first character typed
replaces it, and the left arrow keeps it to edit. Last come the heights
of perigee and apogee the elements give, in kilometres, for a look before
saving, since a mistake in the mean motion or the eccentricity shows
there: the picture above is that screen, for an AO-7 that the file had
already.

ENTER saves the record, in the short form `tools/omm2sat.py` writes
(`.0012374`, `-5E-7`, the epoch to the millisecond); the up arrow goes
back to the fields, and any other key leaves without saving, as BREAK
does at any time. A satellite of the same name, in capitals or not, is
replaced where it stands in the file, and its frequencies are offered
again so that ENTER keeps them (the last screen asks `replace?`, as in
the picture, in place of `add?`); a new one is added at the end. A record holds at most 128
characters: one that would be longer shows by how much and goes back to
the name, which can be made shorter.

Adding a satellite takes about a second. Replacing one rewrites the
file, and since the TI-74 keeps one file open at a time, the file is
copied as much at a time as memory holds to a copy whose name ends in
`$` (`SAT$` for `SATS`), the record replaced on the way, then copied
back, and the copy deleted: about 7 seconds for a file of 10 satellites
and a minute for 60, as the emulator times the processor, with the
drive's own time on top. If it is stopped part way, either the file is
as it was or the copy holds all of it. For quick changes in the field,
the satellites keyed in can be kept in a small file of their own: `FILE
100.MINE` names it, in `SATKEY` as in the trackers.

Elements age. For a satellite in a low orbit, a week or two of age adds
kilometres of error, mostly along the track, which shows first as passes
starting a few seconds early or late; `LOAD` shows the age in days.
Fetch fresh elements before going out.

## A first session

Load the program, say where you are and what the time is, choose a
satellite and ask for its passes:

```forth
INCLUDE 100.SATTRACK
SITE 38.88 -77.10 60
UTC 2026-12-13 15:30
LOAD AO-7
PASSES
```

`SITE` takes the latitude and the longitude in degrees, north and east
positive (so west is negative), and the height in metres; `GRID FM18lv`
takes a Maidenhead locator instead, 4 or 6 characters, and puts the
site at the middle of the square. The TI-74 has no clock, so `UTC` sets
one: the date and the time in UTC, with seconds if wanted
(`UTC 2026-12-13 15:21:07`). `LOAD AO-7` looks through the file for the
first satellite whose name holds `AO-7`, in capitals or small letters
(`LOAD ao-7` does as well), and asks, showing the name in capitals:

```text
AO-7 ?
```

ENTER takes it, any other key goes on to the next whose name holds the
text, and `Not found` ends the search. Once taken, `LOAD` shows the
age of the elements and sets the frequencies, if the record has them.

### The time from a clock: SATTIME

With a real-time clock on the DockBus, the HEXTIr's or the BackPack
drive's, `SATTIME` sets `SATTRACK`'s clock from it in place of `UTC`,
and shows the time it set. `SATTRACK` leaves too little memory for the
`RTC` library, and `RTC`'s `NOW` would be another word than
`SATTRACK`'s; `SATTIME` defines nothing at all, and even takes away the
mark that `INCLUDE` leaves for `REQUIRE`, so that it can be included as
often as wanted at no cost:

```forth
INCLUDE 100.SATTRACK
SITE 38.88 -77.10 60
INCLUDE 100.SATTIME
```

It reads the HEXTIr's clock, device 230, or, if that does not answer,
the BackPack drive's clock through device 100. The clock is best kept on
UTC; for one that keeps local time, the minutes it runs ahead of UTC go
before it, as `RTC`'s `ZONE` takes them: `-300 INCLUDE 100.SATTIME` for
Eastern Standard Time. With no clock on the bus, `INCLUDE` stops with an
I/O error and the time stays as it was. `SATTIME` reads the clock's
numbers in decimal, turning `BASE` decimal only once a clock has
answered, and leaves `BASE` as it was, so that with no clock `BASE` is
not changed at all. `SATTIME` sets `EQX`'s clock in the same way, loaded
after it in place of `SATTRACK` (section \ref{app-eqx}).

## Passes

`PASSES` shows the coming passes, one to a screen, searching up to two
days ahead. With the elements made up for the tests in `tests/t_apps.py`
(an orbit like AO-7's, from Arlington, Virginia, on 13 December 2026):

```text
+1 00:12:46  28 27 162 20:15 V
```

`+1` is the day, counted from the day of the clock (UTC); then come the
time the satellite rises (AOS), its azimuth then, its highest elevation
in the pass, its azimuth when it sets (LOS), how long the pass lasts in
minutes and seconds, and a letter for the sunlight. A time is rounded to
the second once, and the day goes with it: a rise at 23:59:59.8 shows as
`+1 00:00:00`, never as 24:00:00.

| Letter | Means |
|--------|-------|
| `S` | sunlit all through the pass |
| `P` | partly sunlit |
| `E` | in the Earth's shadow all through |
| `V` | visible to the eye at some point: above the horizon and sunlit while the Sun is at least 6° below the site's horizon |

A star after the letter means the satellite was already up when the
search began. Any key shows the next pass; T (or t) shows a table of the pass
shown, a line a minute, with the time, azimuth, elevation and the
Doppler-corrected downlink frequency (or the range in km, without
frequencies), a key for each line:

```text
03:58:55   3  0 145.952134
03:59:55 359  2 145.952005
```

BREAK goes back to the prompt. `n TO MINEL` leaves out passes that do
not reach n degrees, `30 TO TS` makes the table's lines 30 seconds
apart. After two days with no pass, `PASSES` says `No pass in 2 days`.

`NEXT` goes through every satellite in the file and shows its next pass,
`MINEL` and all, on a line each: the name, the day, the time of AOS, the
highest elevation and the letter; `none` if it has none. ENTER keeps the
satellite shown loaded, any other key goes on.

```text
ISS +0 16:39:02 28 S
AO-7 +1 00:12:46 27 V
```

A satellite of less than about 1.1 revolutions a day is taken to be
geostationary, and has one pass that lasts the two days if it is above
`MINEL`, and none if it is not.

Each pass takes the TI-74 a while to find: it works out the
satellite's position 25 to 35 times, each taking 2.4 to 2.9 seconds
under TI's ROMs in the emulator, so about a minute and a quarter a
pass there, and several times as long on a TI-74, which reads its ROMs
more slowly (chapter \ref{benchmarks}). Searching ahead before setting out, and
writing the passes down, is the way to use it in the field.

## Tracking

`TRACK` shows the satellite live, updating every few seconds, on four
pages; any key goes to the next page:

```text
AO-7 A65.01 E22.3 R2735
RX145.951284 TX432.146198
44.3 N 52.8 W 1456km
00:20:00 Eclipse
```

The first page has the azimuth, elevation and range in km (in full, as
`R37207` for a geostationary satellite); the second
the frequencies to set the radio to, the downlink as received and the
uplink to send so that it arrives on frequency, corrected for the
Doppler shift (or the range rate in km/s if the satellite has no
frequencies: `RR -2.638 km/s`); the third the point on the Earth below
the satellite and its height; the fourth the time, and whether the
satellite is sunlit and visible (`Visible` only while it is above the
horizon). `FREQ 145.95 432.15` sets the downlink and uplink in MHz at
the satellite.

The clock runs on its own while tracking: after each screen `TRACK`
waits `STEP` seconds (2), then adds the time waited and `CALC`
milliseconds, the time the TI-74 takes to work out a position (24200,
from timing the cartridge on a TI-74), to the clock. `+` and `-` move the clock a second forward or back, to keep
it on time against a watch; ENTER or BREAK stops. A TI-74 that gains or
loses steadily needs a different `CALC`: if the clock loses 10 seconds
in 100 screens, `CALC` is 100 milliseconds short, and `24300 TO CALC`
puts it right. `STEP` can be as long as wanted: the time waited is added
in a double number.

## Commands

| Command | Does |
|----------------------|------------------------------|
| `SITE lat lon height` | the site, in degrees north and east and metres |
| `GRID locator` | the site at the middle of a 4- or 6-character locator |
| `UTC date time` | sets the clock, as `2026-12-13 15:30` or `2026-12-13 15:30:07.5` |
| `INCLUDE 100.SATTIME` | sets the clock from the HEXTIr's or the BackPack's clock |
| `FILE spec` | the element file, `100.SATS` to begin with |
| `LOAD text` | a satellite whose name holds the text, in capitals or not |
| `FREQ down up` | the downlink and uplink frequencies, MHz |
| `PASSES` | the coming passes; T or t shows a table of one |
| `NEXT` | the next pass of every satellite in the file |
| `TRACK` | the satellite live |
| `n TO MINEL` | passes must reach n degrees (0) |
| `n TO STEP` | seconds between screens in `TRACK` (2) |
| `n TO CALC` | milliseconds a position takes to work out (24200) |
| `n TO TS` | seconds between the lines of a pass table (60) |

## How good it is

Plan13 is a simpler model than SGP4, the one GP elements are made for,
and the TI-74 takes it on to save time and memory. Compared with SGP4
(the `python-sgp4` package) from the same elements, over several days:

| Orbit | Largest difference in position | in azimuth or elevation |
|-------|-------------------------------:|------------------------:|
| low (the ISS), 3 days | 13 km | 0.8° |
| low and older (Vanguard 1), 5 days | 11 km | |
| AO-7's | 15 km | |
| Molniya | 105 km | 0.14° |
| geostationary | 24 km | |

That is far closer than an antenna for amateur satellites needs to be
pointed. The difference in position is mostly along the track, a second
or two of the satellite's motion, so passes start within a few seconds
of SGP4's, and the Doppler correction is off by at most a few hundred
hertz at 435 MHz, in the middle of a high pass. The elements' age
matters more than the model.
