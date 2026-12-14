# Amateur radio {#amateur-radio}

Eleven tools for the radio amateur: grid locators and great-circle paths,
decibels, antennas, feed lines, matching networks, toroids, filters,
Morse code, and a logbook on the drive. The satellite programs have a
chapter of their own after this one.

## GRID: Maidenhead locators {#ex-grid}

The Maidenhead locator of a place from its latitude and longitude in
degrees and minutes, worked out in whole numbers. South and west are
negative, and the minutes take the same sign as the degrees. It takes 218
bytes, and shows the locator of ARRL headquarters as it loads.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `>MIN` | deg min -- minutes | degrees and minutes to minutes |
| `LON'` | deg min -- n | longitude in minutes from 180° west |
| `LAT'` | deg min -- n | latitude in half-minutes from 90° south |
| `GFIELD` | n -- c | the field letter, A to R |
| `GSQUARE` | n -- c | the square digit, 0 to 9 |
| `GSUB` | n -- c | the subsquare letter, a to x |
| `GRID` | latd latm lond lonm -- | shows the six-character locator |

### Try it

ARRL headquarters in Newington, Connecticut (41° 43' N, 72° 44' W), then
Arlington, Virginia (38° 53' N, 77° 06' W) and the Greenwich observatory
(51° 29' N, 0° 0' W):

```session fresh
INCLUDE 100.GRID    → FN31pr
41 43 -72 -44 GRID  → FN31pr
38 53 -77 -6 GRID   → FM18kv
51 29 0 0 GRID      → JO01al
```

### How it works

A locator divides the world into fields of 20° of longitude by 10° of
latitude, each field into squares of 2° by 1°, and each square into
subsquares of 5' by 2.5'. Counting longitude in minutes from 180° west
and latitude in half-minutes from 90° south makes both run from 0 to
21 599, and the same divisions then serve for both: a field is 1200 of
either unit, a square 120 and a subsquare 5. So the field letter is
n/1200, the square digit (n mod 1200)/120 and the subsquare letter
(n mod 120)/5, each added to `A`, `0` or `a`. The locator gives longitude
before latitude at each level, which is why `GRID` emits from the two
numbers in turn.

### Listing

<!--EXAMPLE:GRID-->

## GCDIST: distance and bearing {#ex-gcdist}

The great-circle distance and the bearing from one locator to another,
the two numbers wanted to point a beam or to log a contact's distance.
Locators of four or six characters are taken at the centre of their
square. It takes 724 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `LAT1` `LON1` `LAT2` `LON2` `DL` | -- addr | float variables for the two places |
| `RAD` `DEG` | F: r -- r' | degrees to radians and back |
| `L#` `D#` | c-addr i -- n | the letter or digit at position i, as a number |
| `LOC` | c-addr u -- ; F: -- lat lon | the centre of a locator, in radians |
| `PATH` | c-addr1 u1 c-addr2 u2 -- | shows the distance and bearing from the first to the second |

### Try it

From FM18LV, near Washington DC, to JO01 in south-east England, and back:

```session fresh
INCLUDE 100.GCDIST
S" FM18LV" S" JO01" PATH    → 5973 km 49 deg
S" JO01" S" FM18LV" PATH    → 5973 km 289 deg
S" FN31pr" S" FM18lv" PATH  → 484 km 231 deg
```

### How it works

`LOC` reads the field letters (20° and 10°), the square digits (2° and
1°) and, for six characters, the subsquare letters (5' and 2.5'), and
adds half a unit of the last level given to reach the centre. Letters
are taken in either case: `$DF AND` makes them capitals.

The distance uses the haversine formula, which stays accurate for short
paths as well as long:

a = sin^2^(Δφ/2) + cos φ~1~ cos φ~2~ sin^2^(Δλ/2),
d = 2R atan2(√a, √(1 - a)),

with R = 6371 km, the Earth's mean radius. The bearing is
atan2(sin Δλ cos φ~2~, cos φ~1~ sin φ~2~ - sin φ~1~ cos φ~2~ cos Δλ),
brought into 0 to 360°. It is the bearing at the start of the path; on
a great circle it changes along the way, which is why the two directions
of a path are not opposite.

### Listing

<!--EXAMPLE:GCDIST-->

## RFCALC: decibels {#ex-rfcalc}

Watts to dBm and back, and the free-space path loss between two
antennas. It takes 173 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `W>DBM` | F: watts -- dBm | power in dBm |
| `DBM>W` | F: dBm -- watts | and back |
| `FSPL` | F: km MHz -- dB | free-space path loss |
| `.F` | F: r -- | shows r to 6 significant digits |

### Try it

```session fresh
INCLUDE 100.RFCALC
25E W>DBM .F          → 43.9794
50E DBM>W .F          → 100.
2000E 145.9E FSPL .F  → 141.752
```

25 W is 44 dBm; 50 dBm is 100 W; a path of 2000 km at 145.9 MHz loses
141.75 dB.

### How it works

dBm is 10 log~10~ of the power in milliwatts: 10 log~10~ P + 30 for P in
watts. The free-space loss between isotropic antennas is
20 log~10~ d + 20 log~10~ f + 32.45 dB, with d in kilometres and f in
megahertz; the constant gathers the units and the 4π of the formula
(4πd/λ)^2^.

### Listing

<!--EXAMPLE:RFCALC-->

## ANTENNA: wire antennas {#ex-antenna}

The lengths of wire antennas for a frequency in megahertz, from the
rules of thumb in the handbooks: dipoles, verticals and their radials,
quad loops and a three-element Yagi. Cut a little long and trim to
resonance. It takes 481 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `FIX.` | n -- ; F: r -- | shows r with n decimals |
| `.LEN` | F: feet -- | shows a length in feet and metres |
| `LEN/` | F: mhz k -- | shows k/mhz feet |
| `DIPOLE` | F: mhz -- | a half-wave dipole, end to end |
| `LEG` | F: mhz -- | each half of the dipole |
| `VERTICAL` | F: mhz -- | a quarter-wave vertical |
| `RADIAL` | F: mhz -- | a radial for it |
| `QUAD` | F: mhz -- | a full-wave quad loop |
| `QUADSIDE` | F: mhz -- | one side of the loop |
| `YAGI` | F: mhz -- | reflector, driven element, director and spacing |
| `LAMBDA` | F: mhz -- | the free-space wavelength in metres |

### Try it

```session fresh
INCLUDE 100.ANTENNA
14.2E DIPOLE         → 32.96 ft 10.046 m
14.2E RADIAL         → 17.32 ft 5.280 m
14.2E QUAD           → 70.77 ft 21.572 m
14.2E YAGI           → Refl  34.65 ft 10.561 m
                     → Drive 33.31 ft 10.153 m
                     → Dir   31.62 ft 9.638 m
                     → Space 13.87 ft 4.229 m
145.9E LAMBDA        → 2.055 m
```

### How it works

Each length is a constant divided by the frequency: 468 for a dipole
(the free-space half wave, 492/f feet, shortened about 5 per cent for
the end effect of real wire), 234 for a quarter wave, 1005 for a full-wave
loop, and so on. `.LEN` shows the result in feet and in metres.

`FIX.` shows a float with a fixed number of decimals, which `F.` cannot
do. It scales the number by 10^n^, rounds it to a double with `FROUND
F>D`, and converts the double with pictured numeric output, putting the
point in with `HOLD` after n digits. `TUCK DABS ... ROT SIGN` keeps the
sign for the end, the usual way to show a signed double.

### Listing

<!--EXAMPLE:ANTENNA-->

## SWR: standing waves {#ex-swr}

Standing wave ratio, return loss, mismatch loss and the reflection
coefficient, from forward and reflected power or from a complex load on a
line. It takes 398 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `GAMMA>SWR` | F: g -- swr | reflection coefficient to SWR |
| `SWR>GAMMA` | F: swr -- g | and back |
| `PWR>SWR` | F: fwd refl -- swr | SWR from forward and reflected power |
| `SWR>RL` | F: swr -- dB | return loss |
| `RL>SWR` | F: dB -- swr | and back |
| `SWR>MML` | F: swr -- dB | mismatch loss |
| `Z0` | -- addr | the line's impedance |
| `RX>SWR` | F: r x z0 -- swr | SWR of a load r + jx on a line of z0 |
| `REFLECTED` | F: fwd swr -- watts | the power reflected |
| `DELIVERED` | F: fwd swr -- watts | the power the load gets |

### Try it

```session fresh
INCLUDE 100.SWR
100E 4E PWR>SWR F.      → 1.5
1.5E SWR>RL F.          → 13.97940009
1.5E SWR>MML F.         → 0.1772876696
1.5E SWR>GAMMA F.       → 0.2
20E RL>SWR F.           → 1.222222222
25E 25E 50E RX>SWR F.   → 2.618033989
100E 1.5E DELIVERED F.  → 96.
```

### How it works

Everything turns on the magnitude of the reflection coefficient, Γ:
SWR = (1 + Γ)/(1 - Γ) and Γ = (SWR - 1)/(SWR + 1). The reflected power is
Γ^2^ of the forward, so Γ = √(P~refl~/P~fwd~). The return loss is
-20 log~10~ Γ, and the mismatch loss, the power that does not reach the
load, is -10 log~10~(1 - Γ^2^).

For a load Z = r + jx on a line of impedance Z~0~,
Γ = |(Z - Z~0~)/(Z + Z~0~)|, and `RX>SWR` works out its square as
((r - Z~0~)^2^ + x^2^)/((r + Z~0~)^2^ + x^2^) before taking the root.

### Listing

<!--EXAMPLE:SWR-->

## COAX: feed line loss {#ex-coax}

The loss in a length of coaxial cable, the power left at the far end,
and quarter-wave stubs. A cable is chosen by naming it; `CABLE` makes new
ones from your own figures. It takes 602 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `CUR` | -- addr | the cable in use |
| `CABLE` | "name" -- ; F: k1 k2 vf -- | makes a cable: `name` then chooses it |
| `RG58` `RG8X` `RG213` `LMR240` `LMR400` | -- | choose a cable (`LMR400` at first) |
| `LOSS/100` | F: mhz -- dB | the loss in 100 feet |
| `LOSS` | F: mhz feet -- dB | the loss in a length in feet |
| `MLOSS` | F: mhz metres -- dB | the loss in a length in metres |
| `PEND` | F: watts dB -- watts | the power left after a loss |
| `VF` | F: -- vf | the cable's velocity factor |
| `FIX.` | n -- ; F: r -- | shows r with n decimals |
| `STUB` | F: mhz -- | a quarter wavelength of the cable |

### Try it

```session fresh
INCLUDE 100.COAX
LMR400 146E 100E LOSS F.       → 1.515595692
RG58 14.2E 50E LOSS F.         → 0.8419799501
100E 1.5E PEND F.              → 70.79457844
RG213 7.1E STUB                → 6.967 m 22.86 ft
0.3E 0.004E 0.8E CABLE MYCOAX
MYCOAX 50E 100E LOSS F.        → 2.321320344
```

### How it works

A cable's loss per 100 feet is close to k~1~√f + k~2~f: the first term is
the loss in the conductors, which grows with the square root of the
frequency through the skin effect, and the second the loss in the
dielectric. The figures here are typical of the makers' tables, with f
in megahertz.

`CABLE` is a defining word. Its `CREATE` part makes a word with room for
three floats and stores k~1~, k~2~ and the velocity factor there; its
`DOES>` part, run when the new word is used, leaves that word's address,
which `CUR !` makes the cable in use. The other words fetch the figures
through `CUR`.

A quarter-wave stub is a quarter of the wavelength in the cable: the
free-space wavelength 299.792458/f metres, times the velocity factor.

### Listing

<!--EXAMPLE:COAX-->

## LNET: L-network matching {#ex-lnet}

The two parts of an L network that matches one resistance to another at
a frequency, in its low-pass form (series inductor, shunt capacitor) and
its high-pass form (series capacitor, shunt inductor). It takes 598
bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `PFX` `.4` `.SI` | | as in `ELEC` |
| `W` `XS` `XP` `RHI` | -- addr | float variables: ω, the reactances, the higher resistance |
| `LNET` | F: r1 r2 hz -- | shows the Q and both networks |

### Try it

Matching a 50 Ω transmitter to a 200 Ω load at 7.1 MHz:

```session fresh
INCLUDE 100.LNET
50E 200E 7.1E6 LNET  → Q 1.732
                     → Low-pass:
                     →  series L 1.941 uH
                     →  shunt C 194.1 pF
                     → High-pass:
                     →  series C 258.8 pF
                     →  shunt L 2.588 uH
                     → Shunt across 200. ohms
```

### How it works

An L network's Q is fixed by the two resistances:
Q = √(R~high~/R~low~ - 1). The series arm, on the side of the lower
resistance, needs a reactance X~s~ = Q R~low~; the shunt arm, across the
higher resistance, X~p~ = R~high~/Q. With ω = 2πf, the low-pass network
is a series inductor X~s~/ω and a shunt capacitor 1/(ωX~p~); the
high-pass network a series capacitor 1/(ωX~s~) and a shunt inductor
X~p~/ω. `LNET` takes the resistances in either order and swaps them if
need be; equal resistances need no network.

### Listing

<!--EXAMPLE:LNET-->

## TOROID: winding a toroid {#ex-toroid}

The number of turns to wind on an iron-powder or ferrite toroid for an
inductance, and the inductance of a number of turns. Cores are chosen by
their names. It takes 807 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `AL` | -- addr | the core in use: µH per 100 turns |
| `CORE` | "name" -- ; F: al -- | makes a core: `name` then chooses it |
| `T-37-2` ... `FT-50-61` | -- | choose a core (`T-50-2` at first) |
| `PFX` `.4` `.SI` `FIX.` | | as in `ELEC` and `ANTENNA` |
| `TURNS` | F: microhenries -- | turns for an inductance |
| `IND` | n -- | the inductance of n turns |

The cores are the iron-powder T-37, T-50, T-68, T-80 and T-106 in mixes 2
and 6, the T-130-2 and T-200-2, and the ferrite FT-37, FT-50 and FT-82 in
mix 43 and FT-37 and FT-50 in mix 61.

### Try it

```session fresh
INCLUDE 100.TOROID
T-50-2 1.941E TURNS  → 62.9 turns: wind 63
T-68-2 20 IND        → 228. nH
FT-37-43 10 IND      → 35. uH
5.2E CORE MYCORE
MYCORE 10E TURNS     → 138.7 turns: wind 139
```

### How it works

A toroid's inductance grows with the square of the turns: with A~L~ in
microhenries per 100 turns, L = A~L~ (N/100)^2^ µH, so
N = 100 √(L/A~L~). `IND` works the other way and gives henries, so that
`.SI` can show them with a prefix. Ferrite makers quote A~L~ in
millihenries per 1000 turns; that figure times 10 gives microhenries per
100 turns, which is how the FT cores' values were set. `CORE` is a
defining word like `CABLE` in `COAX`: its `DOES>` part stores the core's
A~L~ in `AL`.

### Listing

<!--EXAMPLE:TOROID-->

## FILTER: Butterworth filters {#ex-filter}

The parts of a Butterworth LC low-pass or high-pass filter of 1 to many
poles, between equal terminations, for an impedance and a cutoff
frequency. A low-pass filter starts with a shunt capacitor, a high-pass
one with a shunt inductor. It takes 553 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `PFX` `.4` `.SI` | | as in `ELEC` |
| `Z0` `WC` | -- addr | the impedance and 2π × the cutoff |
| `G` | k n -- ; F: -- g | the Butterworth prototype value g~k~ of n poles |
| `SETUP` | F: ohms hz -- | stores the impedance and ω~c~ |
| `.PART` | k c -- | shows a part's name, such as `C1` |
| `LOWPASS` | n -- ; F: ohms hz -- | shows the parts of a low-pass filter |
| `HIGHPASS` | n -- ; F: ohms hz -- | shows the parts of a high-pass filter |

### Try it

A five-pole 30 MHz low-pass filter for an HF transmitter, and a
three-pole 1.8 MHz high-pass filter to keep broadcast stations out of a
receiver:

```session fresh
INCLUDE 100.FILTER
5 50E 30E6 LOWPASS    → C1 65.58 pF
                      → L2 429.2 nH
                      → C3 212.2 pF
                      → L4 429.2 nH
                      → C5 65.58 pF
3 50E 1.8E6 HIGHPASS  → L1 4.421 uH
                      → C2 884.2 pF
                      → L3 4.421 uH
```

### How it works

A Butterworth filter of n poles is built from the normalised prototype
values g~k~ = 2 sin((2k - 1)π/2n), for k from 1 to n. Scaled to an
impedance R~0~ and a cutoff ω~c~ = 2πf~c~, the low-pass filter's shunt
capacitors are g/(ω~c~R~0~) and its series inductors gR~0~/ω~c~. The
high-pass filter swaps each part for its opposite: shunt inductors of
R~0~/(gω~c~) and series capacitors of 1/(gω~c~R~0~). Odd positions are
the shunt parts, even ones the series parts.

### Listing

<!--EXAMPLE:FILTER-->

## MORSE: Morse code {#ex-morse}

Text into Morse code, call signs spelled in the phonetic alphabet, the
code of any character, and a quiz to practise reading code. It takes 959
bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `MTAB` | -- addr | the codes of the characters from `,` to `Z` |
| `UPC` | c -- C | a small letter to a capital |
| `.CODE` | c -- | shows a character's code in dots and dashes |
| `>MORSE` | c-addr u -- | shows a text in Morse, `/` between words |
| `,S` | c-addr u -- | lays down a counted string |
| `NATO` | -- addr | the phonetic alphabet and the digits, as counted strings |
| `NTH` | addr n -- c-addr u | string n of a list |
| `.WORD` | c -- | the phonetic word for a character |
| `SPELL` | c-addr u -- | spells a text phonetically |
| `SEED` `RANDOM` | -- addr ; n -- 0..n-1 | a random number generator |
| `RANDOMIZE` | -- | seeds it from the time to the next key |
| `QUIZ` | n -- | n characters to name from their codes |

### Try it

```session fresh
INCLUDE 100.MORSE
S" N8HM" >MORSE    → -. ---.. .... --
S" CQ DX" >MORSE   → -.-. --.- / -.. -..-
S" N8HM" SPELL     → November Eight Hotel Mike
CHAR Q .CODE       → --.-
CHAR ? .CODE       → ..--..
```

`QUIZ` asks for a key first, to seed the random numbers from how long
that takes. Then it shows the code of a random letter or digit and waits
for the character to be typed, says whether it was right, and at the end
gives the score: `10 QUIZ` asks ten.

### How it works

Each character's code is packed in a byte: a 1 as a marker, followed by
the elements from the left, 0 for a dot and 1 for a dash. A is dot dash,
so its byte is binary 101, 5; Q, dash dash dot dash, is 11101, 29. The
table covers the characters from `,` to `Z`, with 0 for those that have
no code. `.CODE` finds the marker by testing bits from 64 downwards, then
reads the bits below it from the left, `2/` stepping the mask down.

The phonetic alphabet is a list of counted strings laid down with `,S`:
a count byte, then the characters. `NTH` steps over n of them with
`COUNT +`, which goes from one string to the next, and leaves the one it
lands on. The digits follow the letters, so that one list serves both.

`RANDOMIZE` counts as fast as it can until a key is pressed; nobody can
press a key at the same count twice, so the count makes a good seed.

### Listing

<!--EXAMPLE:MORSE-->

## QSOLOG: a logbook {#ex-qsolog}

A logbook kept on the drive, a contact to a line of the file
`100.QSODATA`. Contacts are added at the end of the file, so the log
grows from one session to the next, and `WORKED` says whether a station
is in it already. It takes 808 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `PLACE` | c-addr u dest -- | stores a counted string |
| `+PLACE` | c-addr u dest -- | adds to the end of one |
| `UPCASE` | c-addr u -- | makes a text capitals, in place |
| `-LEADING` | c-addr u -- c-addr' u' | drops leading spaces |
| `DATE$` | -- addr | today's date, counted |
| `REC` `PAT` | -- addr | a record buffer, and the pattern to look for |
| `LOGFILE` | -- c-addr u | `100.QSODATA` |
| `DATE` | "yyyy-mm-dd" -- | sets the date for the contacts that follow |
| `QSO` | "time call band mode sent rcvd" -- | logs a contact |
| `LIST` | -- | shows the whole log, a contact a line |
| `CONTACTS` | -- n | the number of contacts in the log |
| `WORKED` | "call" -- | shows the first contact with a station, or `New` |

### Try it

```session fresh
INCLUDE 100.QSOLOG
WORKED W1AW                   → New
DATE 2026-12-12
QSO 1845 W1AW 20M CW 599 579
QSO 1850 k1abc 40m ssb 59 57
WORKED W1AW                   → Worked: 2026-12-12 1845 W1AW 20
                              → M CW 599 579
WORKED N8HM                   → New
CONTACTS .                    → 2
LIST                          → 2026-12-12 1845 W1AW 20M CW 599
                              →  579
                              → 2026-12-12 1850 K1ABC 40M SSB 5
                              → 9 57
```

### How it works

`QSO` takes the rest of the line as it was typed: `SOURCE >IN @ /STRING`
is the text after the word, and setting `>IN` to the end of the line
stops Forth from interpreting it. With the date in front, the record is
made capitals and written to the end of the file. Access method 3 opens a
file for appending; the TI-74's drives keep the records already there.

`WORKED` builds the pattern " CALL " with a space on each side, so that
W1AW does not match W1AWX, and reads the log a record at a time, looking
for it with `SEARCH`. It closes the file before leaving, whichever way it
leaves. `CONTACTS` counts records, and a log not yet written counts as
empty rather than as an error.

Records are read into a buffer of 129 bytes, one more than the longest a
record can be, so that a record of exactly 128 characters is read whole
and not taken for a line too long for its buffer.

### Listing

<!--EXAMPLE:QSOLOG-->
