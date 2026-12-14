# Example programs

The `examples` folder of the Forth74 repository holds 43 programs and word
libraries. Copy one to the drive as `NAME` (so that the TI-74 sees it as
`100.NAME`), load it with `INCLUDE 100.NAME`, and try the lines in the
comments at its top, which show what to type and what the display should
show. Every example is run with scripted keys by the repository's tests,
and its results are checked against values worked out independently. The
*Forth74 Example Programs* book documents each one in full: every word
with its stack effect, a session, how it works, and the listing. The
`lib` and `apps` folders hold larger libraries and complete
applications, which *Forth74 Libraries and Applications* documents.

Each example uses a few hundred to a couple of thousand bytes of
dictionary. Putting a marker before loading one makes it easy to remove
again:

```session
MARKER -EX  INCLUDE 100.GRID   → FN31pr
41 43 -72 -44 GRID             → FN31pr
-EX  MARKER -EX  INCLUDE 100.SWR
100E 4E PWR>SWR F.             → 1.5
25E 25E 50E RX>SWR F.          → 2.618033989
-EX  MARKER -EX  INCLUDE 100.CALENDAR
2026 12 12 DOW .DAY            → Saturday
2027 EASTER .DATE              → 2027-03-28
-EX
```

GRID shows a locator as it loads, to show that it works; `-EX` then removes
each example before the next is loaded.

## Getting started

| File | Shows |
|------------|------------------------------------------------------------|
| `HELLO` | definitions, loops and output pacing |
| `SIEVE` | the BYTE magazine prime sieve, 4096 flags (1027 primes) |
| `GUESS` | a guessing game: `ACCEPT`, `>NUMBER` and a random number generator |
| `LOG` | writing and reading a file while being `INCLUDE`d |

## Engineering

| File | Shows |
|------------|------------------------------------------------------------|
| `ELEC` | parallel resistors, dividers, reactance, resonance, LED resistors, the nearest E12 or E24 value and the colour code, with values shown with metric prefixes: `10E-6 100E-12 FRES .SI` shows `5.033 M` |
| `COMPLEX` | complex numbers on the float stack, and AC impedances: `Z.POLAR` shows `54.98 /-24.57 deg` for a series RLC circuit |
| `MATRIX` | up to six linear equations by Gaussian elimination with pivoting, and the determinant |
| `STATS` | mean, standard deviation, a least-squares line and the correlation, entered as on a calculator |
| `UNITS` | temperature, length, mass, pressure and power conversions, and wire gauges |

## Mathematics

| File | Shows |
|------------|------------------------------------------------------------|
| `PRIMES` | primality, factoring, GCD and LCM of 32-bit numbers: `2147483646. FACTOR` |
| `NUMERIC` | Newton's method, bisection, Simpson's rule and derivatives of any function passed as an execution token |
| `CALENDAR` | day of the week, Julian day numbers, days between dates, adding days, and Easter |
| `SPIGOT` | the digits of pi and e by a spigot algorithm, in small whole numbers |
| `FRACTION` | exact fractions, and the best fraction for a float: `PI 1000 >Q Q.` shows `355/113` |
| `AUTOMATA` | one-dimensional cellular automata, one generation to a display line |

## Amateur radio

| File | Shows |
|------------|------------------------------------------------------------|
| `GRID` | Maidenhead locators from degrees and minutes: `41 43 -72 -44 GRID` shows `FN31pr` |
| `GCDIST` | great-circle distance and bearing between two locators: `S" FM18LV" S" JO01" PATH` shows `5973 km 49 deg` |
| `RFCALC` | dBm and watts, and free-space path loss |
| `ANTENNA` | dipole, vertical, radial, quad loop and three-element Yagi lengths |
| `SWR` | SWR, return loss, mismatch loss, reflection coefficient and complex loads |
| `COAX` | cable loss for named cables, power at the far end, and quarter-wave stubs |
| `LNET` | L-network matching in its low-pass and high-pass forms |
| `TOROID` | turns on iron-powder and ferrite toroids for an inductance |
| `FILTER` | Butterworth LC low-pass and high-pass filters |
| `MORSE` | Morse code and the phonetic alphabet, and a Morse quiz |
| `QSOLOG` | a logbook on the drive, appended to (access method 3), with a worked-before check |
| `DOPPLER` | satellite Doppler shift across a pass, with `M*/` scaling |
| `ORBIT` | period, height and speed from the mean motion, and Kepler's equation |
| `SATLINK` | slant range, footprint, coverage, pass length, Doppler and path loss for a satellite |
| `SUNPOS` | the Sun's elevation and azimuth for a place and time |

## Games

| File | Shows |
|------------|------------------------------------------------------------|
| `NIM` | three heaps against a machine that plays the nim-sum |
| `MASTER` | Mastermind with a random code, or one set by another player |
| `LUNAR` | landing on the Moon with a limited load of fuel |
| `HANGMAN` | guessing radio and space words a letter at a time |
| `REVERSE` | sorting the digits 1 to 9 by reversing the first n |
| `RELAY` | a ring of seven stations, each key switching one and its neighbours |

## Input and output

| File | Shows |
|------------|------------------------------------------------------------|
| `TERM` | a terminal on a serial port: each key goes out, and what comes in is shown |
| `PRINTER` | reports on a DockBus printer, built a line at a time |
| `COPY` | copying a file to any device (another file, a printer, a serial port) through RAM |
| `CLOCK` | the HEXTIr's real-time clock: `NOW`, the standard `TIME&DATE`, setting the clock, and timing words |
| `DEVICES` | which DockBus devices answer, and what kind they are |

## Machine code

| File | Shows |
|------------|------------------------------------------------------------|
| `MCODE` | `CODE` words in machine code (a bit counter, an upper-caser and a byte sum), each with a Forth twin to compare their speed |
| `CRC16` | a CRC-16 routine called with `MCALL` through `MREGS`, saved to a file with `BSAVE` and loaded back with `BLOAD`, and the CRC of a file |
