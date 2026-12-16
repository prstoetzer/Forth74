# The applications' cards

Each section is one card: `category:` and `start:` lines, then
paragraphs, `###` headings, tables (two columns: a key or command and
what it does; three: a word, its stack effect and what it does) and
`text` blocks. The examples' cards come from the examples book.

## SATTRACK: satellite tracking
category: Space
start: INCLUDE 100.SATTRACK
start: SITE 38.88 -77.10 60   UTC 2026-12-13 15:30
start: LOAD AO-7   PASSES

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
makes the file from GP data.

## SATTIME: SATTRACK's clock from a clock
category: Space
start: INCLUDE 100.SATTRACK   INCLUDE 100.SATTIME
start: -300 INCLUDE 100.SATTIME   (a clock on EST)

Sets `SATTRACK`'s clock from the HEXTIr's clock (device 230) or, if that
does not answer, the BackPack drive's (100), in place of `UTC`, and
shows the time set. It defines nothing and keeps no mark, so it costs no
memory however often it is included. A number before it is the minutes
the clock runs ahead of UTC; none means the clock keeps UTC. With no
clock, `INCLUDE` stops with an I/O error and the time stays as it was.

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
