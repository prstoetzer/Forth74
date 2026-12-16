# SATTRACK, line by line

A walk through [`apps/SATTRACK`](../apps/SATTRACK), line by line; the line numbers are that file's.

## How the program is laid out

SATTRACK is 239 lines of Forth that predict and follow satellites with James Miller G3RUH's Plan13 method. Loaded, it takes 6,070 bytes of dictionary, leaving 40 free, and compiles in about 37 seconds under TI's ROMs in the emulator.

The file builds from the bottom up: every word uses only words defined above it. So it reads from small float helpers, through the orbit and the view from the site, to the pass search and finally the commands.

| Lines | Part | Main words |
| --- | --- | --- |
| 1–7 | Header | `-SAT` |
| 8–22 | Constants and float helpers | `RE` `DR` `FMOD` `[]` `DOT` |
| 23–40 | Values and vectors | `EPO` to `B0`, `LAT` `NOW`, `SV` `OBS` |
| 41–67 | The orbit | `KEPLER` `PQ` `TURN` `AT` |
| 68–97 | The Sun, the view from the site, the site | `SUN` `LOOK` `RATE` `LIT?` `(SITE)` |
| 98–119 | Dates, times and showing numbers | `DAY#` `>TIME` `.TM` `.F` `WAIT` |
| 120–143 | Reading elements | `FLD` `EL!` `OPEN` `READ` |
| 144–187 | Finding passes | `ZERO` `PASS` `PASS?` `.PASS` `TABLE` |
| 188–239 | Tracking and the commands | `.P0` to `.P3`, `TRACK` `PASSES` `SITE` `GRID` `UTC` `LOAD` `NEXT` |

![How the parts of SATTRACK fit together: the inputs, AT, the view from the site, the pass search, and what you see](img/sattrack-parts.svg)

Every prediction comes down to `AT` and `LOOK`: `PASSES` and `NEXT` reach them through the pass search, and `TRACK` goes to them directly.

Conventions used throughout:

- **Stack comments.** `( a u -- f )` is the data stack; `F:` marks the float stack, so `( F: t -- )` takes a time from it.
- **Time.** Plan13 day numbers: whole days in one continuous count, with the time of day as the fraction. 2026-12-13 00:00 UTC is 739978.
- **Angles.** Radians inside the orbit; degrees where people see them: the elements as read, the site, azimuth and elevation.
- **Distances.** Kilometres, except the site's height, typed in metres.
- **Numbers.** Floats are Forth74's decimal floats, 16 significant digits in 10 bytes. In source, a number with an E is a float. Cells are 16 bits, so integers stop at 32,767: larger ones appear as floats (`86400E`) or doubles (`730134.`).

### Lines 1–5: the header

```forth
\ SATTRACK - satellite tracking and pass prediction for Forth74.
\ James Miller G3RUH's Plan13 orbit, from OMM (GP) elements on a drive.
\ INCLUDE 100.SATTRACK, then, for example:
\   SITE 38.88 -77.10 60   UTC 2026-12-13 15:30, then LOAD AO-7 (ENTER takes it), then PASSES
\ docs/Forth74-Libraries.pdf explains every command.
```

`\` makes the rest of a line a comment. The header names the method and the element format, shows a first session (site, clock, satellite, passes), and points to the Libraries guide.

### Line 6: replacing an earlier copy

```forth
[DEFINED] -SAT [IF] -SAT [THEN]  MARKER -SAT
```

- `[DEFINED] -SAT` is true if a word called `-SAT` exists, which means SATTRACK was loaded before.
- `[IF] -SAT [THEN]` then runs it. A marker, when run, removes itself and every word defined after it, so the old copy goes and its memory comes back.
- `MARKER -SAT` makes a fresh marker before anything else is defined.

Loading SATTRACK twice therefore replaces it rather than stacking a second copy, which would not fit. Typing `-SAT` removes it.

### Line 7

```forth
DECIMAL
```

Everything after is read in base 10, whatever `BASE` was left at.

## Lines 8–40: constants, helpers and storage

Lines 8–22 define constants and small float helpers; lines 23–40 reserve every value and vector the rest of the program uses. Nothing here calculates an orbit yet.

### Lines 8–14: constants

```forth
6378.137E FCONSTANT RE                 \ WGS-84 equatorial radius, km
PI 180E F/ FCONSTANT DR                \ radians per degree
PI 2E F* FCONSTANT 2PI
1E FCONSTANT F1
0.5E FCONSTANT HALF  86400E FCONSTANT DAY    \ seconds in a day
1E 298.257223563E F/ FCONSTANT FL      \ the Earth's flattening
2PI 1.00273790935E F* FCONSTANT WE     \ the Earth's rotation, rad/day
```

- **Line 8.** `RE` is the Earth's equatorial radius on the WGS-84 ellipsoid, 6378.137 km. `FCONSTANT` takes a float off the float stack and makes a word that puts it back.
- **Line 9.** `DR` is π/180, the radians in a degree. `PI` is Forth74's own π.
- **Line 10.** `2PI` is a full turn in radians.
- **Lines 11–12.** `F1` (1.0), `HALF` (0.5) and `DAY` (86400, the seconds in a day) are there to save memory. A float written inside a definition costs 12 bytes, the literal's runtime plus 10 bytes of number; a call to an `FCONSTANT` costs 2. `F1` is used 10 times, `HALF` twice and `DAY` 12 times: times are kept as days, and every conversion to or from seconds goes through `DAY`.
- **Line 13.** `FL` is the WGS-84 flattening, 1/298.257223563: how much shorter the polar radius is than the equatorial one, as a fraction of it.
- **Line 14.** `WE` is the Earth's rotation against the stars, in radians per day of clock time. The Earth turns 1.00273790935 times a day, because it also goes round the Sun.

### Lines 15–22: float helpers

```forth
: RAD ( F: deg -- rad ) DR F* ;
: DEG ( F: rad -- deg ) DR F/ ;
: FMOD ( F: x m -- x' ) FOVER FOVER F/ FLOOR F* F- ;
: [] ( a i -- a' ) FLOATS + ;
: ADD ( F: r -- ) ( a -- ) DUP F@ F+ F! ;
: V! ( F: x y z -- ) ( v -- ) DUP 2 [] F! DUP FLOAT+ F! F! ;
: DOT ( v w -- F: v.w )
  0 S>F 3 0 DO OVER I [] F@ DUP I [] F@ F* F+ LOOP 2DROP ;
```

- **Lines 15–16.** `RAD` and `DEG` convert degrees to radians and back.
- **Line 17.** `FMOD` brings x into the range 0 to m by computing x − m·floor(x/m). `FOVER FOVER` copies both (x m x m), `F/ FLOOR` counts the whole m's in x, `F*` multiplies back, and `F-` takes that from x. Because `FLOOR` rounds down, a negative angle comes out positive: −30 mod 360 is 330.
- **Line 18.** `[]` turns a vector's address and an index, 0 to 2, into that element's address. `FLOATS` multiplies by 10, the size of a float.
- **Line 19.** `ADD` adds a float to the one stored at an address, as `+!` does for integers: fetch, add, store.
- **Line 20.** `V!` stores x, y and z as a vector. z is on top of the float stack, so it goes first, into element 2; then y into element 1 (`FLOAT+` is the next float's address); then x into element 0.
- **Lines 21–22.** `DOT` is the dot product, v·w = v₀w₀ + v₁w₁ + v₂w₂. It starts the sum with `0 S>F`, 6 bytes where `0E` would take 12. For each I from 0 to 2 it fetches v\[I\] (`OVER I [] F@`) and w\[I\] (`DUP I [] F@`), multiplies and adds. `2DROP` clears the two addresses.

Dot products do most of the geometry later: elevation, azimuth, sunlight and the range all come from them.

### Lines 23–27: the elements

```forth
\ The elements, and what Plan13 works out from them
0E FVALUE EPO   0E FVALUE MM    0E FVALUE EC    0E FVALUE RA
0E FVALUE WP    0E FVALUE MA    0E FVALUE DC    0E FVALUE SI
0E FVALUE CI    0E FVALUE QD    0E FVALUE WD    0E FVALUE A0
0E FVALUE B0
```

An `FVALUE` is a named float: its name pushes the value, and `TO name` replaces it. All start at 0; `EL!` (line 133) sets them when a satellite is loaded.

| Value | Holds | Units |
| --- | --- | --- |
| `EPO` | epoch of the elements | day number |
| `MM` | mean motion | radians a day |
| `EC` | eccentricity |  |
| `RA` | right ascension of the ascending node, at epoch | radians |
| `WP` | argument of perigee, at epoch | radians |
| `MA` | mean anomaly, at epoch | radians |
| `DC` | drag term, from the change in mean motion | per day |
| `SI` `CI` | sine and cosine of the inclination |  |
| `QD` | rate the node moves | radians a day |
| `WD` | rate the perigee moves | radians a day |
| `A0` `B0` | semi-major and semi-minor axes | km |

The inclination is kept only as its sine and cosine, since nothing needs the angle itself.

### Lines 28–30: the site, the clock and the radio

```forth
\ The site, the clock and the radio
38.88E FVALUE LAT  -77.1E FVALUE LON  60E FVALUE HT  739978E FVALUE NOW
0E FVALUE FDN   0E FVALUE FUP   0 VALUE MINEL
```

- `LAT` and `LON` are the site in degrees, north and east positive, so the default, 38.88 and −77.1, is Arlington, Virginia. `HT` is the height in metres.
- `NOW` is the clock, as a day number: 739978 is 2026-12-13 at 00:00 UTC. `UTC` sets it, and `TRACK` moves it on.
- `FDN` and `FUP` are the downlink and uplink in MHz, 0 when not known.
- `MINEL` is the elevation, in whole degrees, a pass must reach to be shown. It is a plain `VALUE`, an integer.

### Lines 31–35: working values

```forth
\ Working values, and the results
0E FVALUE T     0E FVALUE X     0E FVALUE TG    0E FVALUE CQ
0E FVALUE SQ    0E FVALUE CE    0E FVALUE SE    0E FVALUE DNOM
0E FVALUE RS    0E FVALUE CG    0E FVALUE SG    0E FVALUE AZ
0E FVALUE EL    0E FVALUE RNG   0E FVALUE RR
```

These carry intermediate results between words, which keeps the float stack, 16 deep, from turning into a juggling act.

| Value | Holds |
| --- | --- |
| `T` | days since the epoch |
| `X` | the drag term DC·T, then 1 + 4·DC·T |
| `TG` | days since 2000 January 0.0 UT, the midnight that began 31 December 1999 |
| `CQ` `SQ` | cosine and sine of the node's right ascension; in `(SITE)`, of the latitude |
| `CE` `SE` | cosine and sine of the eccentric anomaly |
| `DNOM` | 1 − e·cos E |
| `RS` | the satellite's distance from the Earth's centre, km |
| `CG` `SG` | cosine and sine of the Greenwich hour angle of Aries; in `(SITE)`, of the longitude |
| `AZ` `EL` | azimuth and elevation from the site, degrees |
| `RNG` | range from the site, km |
| `RR` | range rate, km/s, positive when going away |

`X`, `CQ`, `SQ`, `CG` and `SG` each do two jobs that never overlap, to save memory.

### Lines 36–40: vectors

```forth
\ Vectors: the satellite's position, then the site's
\ position and its up, east and north; the range and the Sun use PAD
CREATE SV 30 ALLOT  CREATE OBS 120 ALLOT
OBS 30 + CONSTANT OU  OBS 60 + CONSTANT OE  OBS 90 + CONSTANT ON
PAD CONSTANT RU  PAD 30 + CONSTANT HV
```

A vector is three floats in a row, 30 bytes.

- **Line 38.** `SV` holds the satellite's position, x, y and z in km. `OBS` holds four vectors: the site's position, then its up, east and north directions, each of length 1.
- **Line 39.** `OU`, `OE` and `ON` are the addresses of those three directions inside `OBS`.
- **Line 40.** `RU`, the direction from the site to the satellite, and `HV`, the direction of the Sun, live in `PAD`. That is a fixed 84-byte scratch area in Forth74's system RAM, outside the dictionary, so they cost no dictionary space. Number formatting builds its digits downwards from `PAD`, below it, so showing a number does not disturb them.

The positions are in a frame fixed to the Earth: x towards longitude 0 on the equator, y towards 90° E, z towards the North Pole. `AT` first works in the celestial frame, with x towards the First Point of Aries, then turns the result into this one.

## Lines 41–67: the satellite's position

`AT` turns a time into the satellite's position in kilometres, in the Earth-fixed frame. It follows Plan13: a Kepler ellipse whose node and perigee drift because of the Earth's equatorial bulge, and whose mean motion slowly changes with drag. `KEPLER`, `PQ` and `TURN` are its parts.

### Lines 41–47: Kepler's equation

```forth
\ Kepler's equation E - e sin E = M, by Newton's method
: KEPLER ( F: M -- )
  FDUP BEGIN
    FDUP FSINCOS TO CE TO SE  F1 EC CE F* F- TO DNOM
    FDUP EC SE F* F- 2 FPICK F- DNOM F/
    FDUP FABS 1E-5 F< >R F- R>
  UNTIL FDROP FDROP ;
```

The mean anomaly M grows evenly with time; the eccentric anomaly E locates the satellite on its ellipse. Kepler's equation ties them, and has no closed-form solution for E:

```math
E - e\sin E = M
```

Newton's method improves a guess by

```math
E \leftarrow E - \frac{E - e\sin E - M}{1 - e\cos E}
```

- **Line 43.** `FDUP` copies M as the first guess for E. The float stack holds M and E from here on.
- **Line 44.** `FSINCOS` leaves sin E and cos E; the cosine is on top, so it goes to `CE` first, then the sine to `SE`. `DNOM` becomes 1 − e·cos E, the slope of the equation and Newton's divisor.
- **Line 45.** `FDUP EC SE F* F-` is E − e·sin E; `2 FPICK` copies M from beneath it; `F-` and `DNOM F/` leave the correction D. The stack is M, E, D.
- **Line 46.** `FDUP FABS 1E-5 F<` asks whether D is under 10⁻⁵ radians, 0.0006°. The flag waits on the return stack while `F-` takes D from E, and `R>` brings it back.
- **Line 47.** `UNTIL` goes round again until the correction is that small; `FDROP FDROP` clears M and E.

The results are `CE`, `SE` and `DNOM`, the three numbers the position needs. For a nearly circular orbit the loop runs twice; for a Molniya orbit, e = 0.72, four or five times.

### Lines 48–54: a direction in the orbit's plane

```forth
\ Add a*p to SV, where p is the unit vector in the orbit's plane at
\ angle (c,s) from the ascending node
: (PQ) ( F: c s a p -- c s a ) ( i -- ) FOVER F* SV SWAP [] ADD ;
: PQ ( F: c s a -- )
  2 FPICK CQ F* 2 FPICK CI F* SQ F* F- 0 (PQ)
  2 FPICK SQ F* 2 FPICK CI F* CQ F* F+ 1 (PQ)
  1 FPICK SI F* 2 (PQ)  FDROP FDROP FDROP ;
```

`PQ` adds a·p to `SV`, where p is the unit vector in the orbit's plane at an angle u past the ascending node, given as c = cos u and s = sin u. With Ω the node's right ascension and i the inclination, in the celestial frame:

```math
\mathbf{p} = \begin{pmatrix} \cos u\cos\Omega - \sin u\cos i\sin\Omega \\ \cos u\sin\Omega + \sin u\cos i\cos\Omega \\ \sin u\sin i \end{pmatrix}
```

- **Line 50.** `(PQ)` adds one component: it multiplies the component by a (`FOVER F*`) and adds the product to element i of `SV` (`SV SWAP [] ADD`), keeping c, s and a for the next.
- **Line 52.** The x component, c·cos Ω − s·cos i·sin Ω. The first `2 FPICK` copies c from beneath s and a; the second reaches s, because the first product now sits on top.
- **Line 53.** The y component, c·sin Ω + s·cos i·cos Ω.
- **Line 54.** The z component, s·sin i (`1 FPICK` is s). The three `FDROP`s then clear c, s and a.

`AT` calls `PQ` twice: along the line to perigee, u = ω, and at right angles to it in the direction of motion, u = ω + 90°. Between them they apply the rotation that Plan13 writes out as nine matrix terms, a column at a time.

### Lines 55–58: turning with the Earth

```forth
\ Turn a vector about the pole by the Greenwich hour angle
: TURN ( v -- )
  DUP F@ DUP FLOAT+ F@  FOVER CG F* FOVER SG F* F+
  FROT SG F* FNEGATE FROT CG F* F+  DUP FLOAT+ F! F! ;
```

`TURN` takes a vector from the celestial frame into the Earth's. G is the Greenwich hour angle of Aries, the angle the Earth has turned past the equinox; its cosine and sine are in `CG` and `SG`.

```math
x' = x\cos G + y\sin G, \qquad y' = -x\sin G + y\cos G, \qquad z' = z
```

- **Line 57.** Fetches x and y and computes x′ = x·cos G + y·sin G, keeping x and y beneath it: the stack is x, y, x′.
- **Line 58.** `FROT` brings x up for −x·sin G; the second `FROT` brings y up for y·cos G; `F+` gives y′. y′ goes to element 1 and x′ to element 0. z does not change, so it is never touched.

### Lines 59–67: `AT`

```forth
\ The satellite's position SV, in km, at day number t, in the rotating
\ Earth's frame
: AT ( F: t -- )
  FDUP 730134. D>F F- TO TG  EPO F- TO T  DC T F* TO X
  F1 X 7 S>F F* F- T F*  FDUP QD F* RA F+ FSINCOS TO CQ TO SQ
  WD F* WP F+  MA MM T F* F1 X 3 S>F F* F- F* F+  2PI FMOD KEPLER  F1 X 4 S>F F* F+ TO X  A0 X F* DNOM F* TO RS
  SV 30 ERASE  FSINCOS FSWAP FOVER FOVER  A0 X F* CE EC F- F* PQ
  FNEGATE FSWAP  B0 X F* SE F* PQ
  WE TG F* 1.727563546E F+ 2PI FMOD FSINCOS TO CG TO SG  SV TURN ;
```

With T the days since the epoch and X = DC·T, `AT` works out, in order, the node, the perigee and the mean anomaly now:

```math
\Omega = \Omega_0 + \dot\Omega\,T(1-7X), \qquad \omega = \omega_0 + \dot\omega\,T(1-7X), \qquad M = M_0 + n\,T(1-3X)
```

then the size of the orbit and the satellite's distance:

```math
a = a_0(1+4X), \qquad b = b_0(1+4X), \qquad r = a(1 - e\cos E)
```

and the position, with P pointing to perigee and Q 90° ahead of it:

```math
\mathbf{r} = a(\cos E - e)\,\mathbf{P} + b\sin E\,\mathbf{Q}
```

X is small and negative for a decaying orbit after its epoch. The (1 − 3X) makes the mean anomaly run ahead as drag speeds the satellite up, and (1 + 4X) shrinks the orbit, since a varies as n to the power −2/3.

- **Line 62.** `FDUP 730134. D>F F- TO TG`: the days since 2000 January 0.0, the zero for the Earth's rotation and the Sun. 730134 is that date's day number. It is too big for a 16-bit cell, so it is written as a double (the trailing point) and made a float with `D>F`. Then `EPO F- TO T` is the time since the epoch, and `DC T F* TO X` the drag term.
- **Line 63.** `F1 X 7 S>F F* F- T F*` leaves T·(1 − 7X), the time the node and perigee have drifted for. `FDUP QD F* RA F+` is Ω, the node's right ascension now; its cosine and sine go to `CQ` and `SQ`. The copy of T·(1 − 7X) stays on the stack.
- **Line 64.** Four steps:
  1. `WD F* WP F+` uses that copy to give ω, the argument of perigee now, which waits on the stack for line 65.
  2. `MA MM T F* F1 X 3 S>F F* F- F* F+` is M. `2PI FMOD` reduces it to one revolution, and `KEPLER` solves for E.
  3. `F1 X 4 S>F F* F+ TO X` reuses `X` for 1 + 4X.
  4. `A0 X F* DNOM F* TO RS` is r = a·(1 − e·cos E), the distance from the Earth's centre, used later for the height and the shadow.
- **Line 65.** `SV 30 ERASE` clears the position. `FSINCOS FSWAP` turns ω into cos ω and sin ω, in the order `PQ` wants; `FOVER FOVER` keeps a copy for line 66. `A0 X F* CE EC F- F*` is a·(cos E − e), the distance along P, and `PQ` adds it in that direction.
- **Line 66.** `FNEGATE FSWAP` turns cos ω, sin ω into −sin ω, cos ω: the cosine and sine of ω + 90°, the direction Q. `B0 X F* SE F*` is b·sin E, and `PQ` adds it along Q. `SV` now holds the position in the celestial frame.
- **Line 67.** The Greenwich hour angle of Aries, G = 1.727563546 + WE·TG, reduced to one turn. 1.727563546 radians is 98.9821°, its value at 2000 January 0.0. Its cosine and sine go to `CG` and `SG`, and `SV TURN` brings the position into the Earth's frame.

`AT` leaves nothing on either stack. Its results are `SV` and `RS`, plus `TG`, `CG` and `SG`, which `SUN` uses for the same moment.

## Lines 68–97: the Sun, the view from the site, and the site

These words turn the position into what an operator needs: where to point, how fast the range is changing, and whether the satellite is in sunlight. `(SITE)`, at the end, sets up the observer the others measure from.

### Lines 68–72: the Sun

```forth
\ The Sun's direction HV at the time AT was given
: SUN ( -- )
  0.017201969995E TG F* 6.214257019E F+ FSIN 0.03342E F*
  0.0172027918E TG F* F+ 4.869156199E F+ FSINCOS HV F!
  FDUP 0.9174820004E F* HV FLOAT+ F!  0.3977772983E F* HV 2 [] F!  HV TURN ;
```

`SUN` finds the Sun's direction from its mean orbit, as Plan13 does, for the moment of the last `AT`: it uses the `TG`, `CG` and `SG` that `AT` left.

- **Line 70.** The Sun's mean anomaly, 6.214257019 + 0.017201969995·TG radians: 356.0507° at 2000 January 0.0, gaining 0.98560028° a day. Its sine times 0.03342 is the equation of centre, up to 1.915°, by which the Sun runs ahead of or behind its average place because the Earth's orbit is an ellipse.
- **Line 71.** The Sun's longitude λ: its mean longitude, 4.869156199 + 0.0172027918·TG radians (278.9821° at 2000 January 0.0, then 360° per 365.2422 days), plus the equation of centre. `FSINCOS` leaves sin λ and cos λ, and the cosine is the direction's x.
- **Line 72.** y = sin λ·cos ε and z = sin λ·sin ε, where ε = 23.4393° is the tilt of the Earth's axis; 0.9174820004 and 0.3977772983 are its cosine and sine. `HV TURN` brings the direction into the Earth's frame.

278.9821° is 98.9821° + 180°: at midnight at Greenwich the average Sun is opposite the meridian, 180° from where Aries is then. Plan13 has a second, smaller term in the equation of centre, 0.00035·sin 2M (0.02°), which SATTRACK leaves out; tests/plan13.py keeps it, and the difference is too small to change any result in the tests.

### Lines 73–75: normalising

```forth
\ Normalise a vector, leaving its length
: NORM ( v -- F: len )
  DUP DUP DOT FSQRT 3 0 DO DUP I [] DUP F@ FOVER F/ F! LOOP DROP ;
```

`NORM` divides a vector by its length, in place, and leaves the length. `DUP DUP DOT FSQRT` is the length, √(v·v); the loop divides each element by it, with `FOVER` keeping the length for the next.

### Lines 76–80: azimuth, elevation and range

```forth
\ Range, elevation and azimuth from the site
: LOOK ( -- )
  3 0 DO SV I [] F@ OBS I [] F@ F- RU I [] F! LOOP
  RU NORM TO RNG  RU OU DOT FASIN DEG TO EL
  RU OE DOT RU ON DOT FATAN2 DEG 360 S>F FMOD TO AZ ;
```

- **Line 78.** `RU` = `SV` − `OBS`, element by element: the line from the site to the satellite.
- **Line 79.** `RU NORM` makes it a unit vector and leaves its length, the range, in `RNG`. Its component along up, `RU OU DOT`, is the sine of the elevation, so `FASIN DEG` gives `EL` in degrees, negative below the horizon.
- **Line 80.** Its components along east and north give the azimuth. `FATAN2` takes them as y and x and returns the angle from north towards east, in the right quadrant; `DEG 360 S>F FMOD` makes it 0–360°.

Up here is at right angles to the WGS-84 ellipsoid, not a line from the Earth's centre, so these are the angles an antenna on the ground uses.

### Line 81: `EL@`

```forth
: EL@ ( F: t -- t ) FDUP AT LOOK ;
```

The position and the look angles at time t, keeping t: the step the pass search repeats.

### Lines 82–84: range rate

```forth
\ Everything at t, and the range rate, km/s, from the range a second on
: RATE ( F: t -- )
  FDUP F1 DAY F/ F+ EL@ FDROP RNG FSWAP EL@ FDROP RNG F- TO RR ;
```

`RATE` works out the range one second after t (`F1 DAY F/`, 1/86400 of a day), then at t, and stores the difference as `RR`, in km/s. On the float stack: t, then t and t + 1 s; `EL@ FDROP RNG` leaves t and the later range; `FSWAP EL@ FDROP RNG` adds the range at t; `F-` subtracts.

Doing t second leaves `SV`, `AZ`, `EL` and `RNG` describing t itself. The difference over a second is really the rate half a second on, which matters only near the top of a high pass, where the rate changes fastest.

### Lines 85–89: sunlight

```forth
: LIT? ( -- f )  \ is the satellite in sunlight? (SUN first)
  SV HV DOT FDUP F0> IF FDROP TRUE EXIT THEN
  FDUP F* RS FDUP F* FSWAP F- RE FDUP F* F> ;
: VIS? ( -- f )  \ sunlit, and the Sun 6 degrees below the horizon
  LIT? HV OU DOT -0.1045E F< AND ;
```

`LIT?` treats the Earth's shadow as a cylinder of the Earth's radius, extending away from the Sun.

- **Line 86.** `SV HV DOT` is how far the satellite is towards the Sun from the Earth's centre. If that is positive, the satellite is on the day side, and lit.
- **Line 87.** Otherwise it is lit only if it is far enough from the shadow's axis: its distance from the axis squared, RS² − (SV·HV)², must be more than RE².
- **Line 89.** `VIS?` adds the observer's side: lit, and the Sun at least 6° below the site's horizon, so the sky is dark enough to see it. `HV OU DOT` is the sine of the Sun's elevation, and −0.1045 is sin(−6°).

Both need `SUN` for the same moment first, as the comment on line 85 says. The cylinder has no penumbra, so the change between light and shadow is instant rather than taking a few seconds.

### Lines 90–97: the site

```forth
\ The site's position, and its up, east and north vectors
: (SITE) ( -- )
  LAT RAD FSINCOS TO CQ TO SQ  LON RAD FSINCOS TO CG TO SG
  CQ CG F*  CQ SG F*  SQ  OU V!   SG FNEGATE  CG  0 S>F  OE V!
  SQ CG F* FNEGATE  SQ SG F* FNEGATE  CQ  ON V!
  F1 FL F- FDUP F*  FDUP SQ FDUP F* F* CQ FDUP F* F+ FSQRT RE FSWAP F/
  HT 1000 S>F F/  FOVER FOVER F+  FDUP OU F@ F* OBS F!
  OU FLOAT+ F@ F* OBS FLOAT+ F!  FROT FROT F* F+ OU 2 [] F@ F* OBS 2 [] F! ;
```

`(SITE)` fills `OBS` from `LAT`, `LON` and `HT`. With φ the latitude, λ the longitude, f the flattening and h the height in km:

```math
N = \frac{R_E}{\sqrt{\cos^2\varphi + (1-f)^2\sin^2\varphi}}
```

```math
x = (N+h)\cos\varphi\cos\lambda, \qquad y = (N+h)\cos\varphi\sin\lambda, \qquad z = \big((1-f)^2N + h\big)\sin\varphi
```

N is the ellipsoid's radius of curvature across the meridian: the distance from the surface to the polar axis, measured along the up direction.

- **Line 92.** The cosine and sine of the latitude go to `CQ` and `SQ`, of the longitude to `CG` and `SG`: working values borrowed until the next `AT`.
- **Line 93.** Up = (cos φ cos λ, cos φ sin λ, sin φ), at right angles to the ellipsoid. East = (−sin λ, cos λ, 0).
- **Line 94.** North = (−sin φ cos λ, −sin φ sin λ, cos φ).
- **Line 95.** (1 − f)² stays on the stack for line 97; then N.
- **Line 96.** The height in km, then N + h, and x = (N + h) times up's x.
- **Line 97.** y the same way, from up's y. Then `FROT FROT F* F+` makes (1 − f)²·N + h, and z is that times up's z, sin φ.

## Lines 98–119: dates, times and showing numbers

These words read dates and times, typed by the user or found in a record, and show times, angles and numbers in the 31 columns of the display.

### Lines 98–101: picking numbers out of text

```forth
\ ----------------------------------------------------------- the clock
: -NUM ( a u -- a' u' )  \ skip to the next digit
  BEGIN DUP WHILE OVER C@ [CHAR] 0 - 10 U< 0= WHILE 1 /STRING REPEAT THEN ;
: NUM ( a u -- a' u' n )  -NUM 0. 2SWAP >NUMBER 2SWAP D>S ;
```

- **Line 100.** `-NUM` steps through a string until it reaches a digit or runs out. The loop has two exits: `DUP WHILE` stops at the end of the string, the second `WHILE` at a digit. `[CHAR] 0 - 10 U<` checks for a digit in one comparison: taking away the code for 0 leaves 0–9 for a digit, and anything else is 10 or more as an unsigned number. `1 /STRING` moves on one character. `THEN` closes the first `WHILE`, as the standard allows for a loop with two exits.
- **Line 101.** `NUM` skips to the next digits and converts them. `0.` is a double zero to build the number in, `>NUMBER` reads digits until it meets something else, and `D>S` makes the result single. It leaves the rest of the string, then the number.

Since everything that is not a digit is skipped, separators do not matter: `2026-12-13 15:30`, `2026 12 13 15 30` and OMM's `2026-12-13T06:39:51.196` read alike.

### Lines 102–104: day numbers

```forth
: DAY# ( y m d -- F: day )  \ Plan13's day number
  >R DUP 3 < IF 12 + SWAP 1- SWAP THEN 1+ 306 10 */ R> + 428 - S>F
  S>D 1461 4 M*/ D>F F+ ;
```

`DAY#` is Plan13's day count. January and February count as months 13 and 14 of the year before, so that a leap day falls at the end of a year:

```math
\text{day} = \lfloor 365.25\,y \rfloor + \lfloor 30.6\,(m+1) \rfloor + d - 428
```

- **Line 103.** The day goes to the return stack. `DUP 3 < IF 12 + SWAP 1- SWAP THEN` moves January and February into the year before. `1+ 306 10 */` is ⌊30.6(m + 1)⌋ in integers; `*/` keeps the product in a double, so nothing overflows. The day comes back and is added, 428 is taken away, and `S>F` makes a float.
- **Line 104.** ⌊365.25y⌋ = ⌊1461y/4⌋ is about 740,000, too big for a cell, so `S>D 1461 4 M*/` works it out as a double, and `D>F F+` adds it.

`DAY#` of 2026 12 13 is 739978. Treating every fourth year as a leap year keeps the count right from March 1900 to February 2100.

### Lines 105–108: reading a time

```forth
: >TIME ( a u -- F: t )  \ "2026-12-13 15:21:07.5" and the like, UTC
  NUM >R NUM >R NUM R> R> -ROT SWAP DAY#
  NUM >R NUM >R -NUM >FLOAT 0= IF 0 S>F THEN
  R> R> 60 * + S>F 60 S>F F* F+ DAY F/ F+ ;
```

- **Line 106.** Year and month go to the return stack and the day stays; `R> R>` brings back the month and the year, and `-ROT SWAP` puts the three in the order y m d for `DAY#`.
- **Line 107.** Hours and minutes go to the return stack. `-NUM >FLOAT` reads the seconds as a float, so fractions are kept. With no seconds the rest of the string is empty, and `>FLOAT` reads an empty string as 0; if it fails for any other reason, `0 S>F` puts 0 in its place.
- **Line 108.** Hours × 60 + minutes, × 60 again, plus the seconds, is the seconds into the day. Divided by `DAY` it is a fraction of a day, added to the day number. `DAY` is a float because 86400 is too big for a cell.

`UTC` uses `>TIME` for what the user types, and `EL!` for a record's epoch. Given only a date, it takes midnight.

### Lines 109–112: showing a time

```forth
: RSEC ( F: t -- t' ) DAY F* FROUND DAY F/ ;
: SEXT ( ud -- ud' ) 6 BASE ! # DECIMAL [CHAR] : HOLD ;
: .TM ( F: t -- )  \ hh:mm:ss
  RSEC FDUP FLOOR F- DAY F* FROUND F>D <# # SEXT # SEXT # # #> TYPE ;
```

- **Line 109.** `RSEC` rounds a time to the whole second, keeping it in days: times to be shown are rounded once, here, before anything is taken from them.
- **Line 110.** `SEXT` makes one digit in base 6, then a colon. Pictured output builds a number from its last digit, each `#` dividing by `BASE`.
- **Line 112.** `.TM` rounds the time with `RSEC`, then takes the fraction of the day, makes it whole seconds, and builds hh:mm:ss in one picture of mixed bases. `#` divides by 10 for the seconds' units, `SEXT` by 6 for their tens and adds a colon, the same again for the minutes, and `# #` shows what is left, the hours. Rounding first is what makes 23:59:59.8 the next day's 00:00:00; an earlier version took the fraction first and rounded the seconds after, and showed 24:00:00. The `FROUND` after `DAY F*` only tidies the last digit of a time that is already whole.

For 45,296 seconds: ÷ 10 leaves 6; 4,529 ÷ 6 leaves 5; 754 ÷ 10 leaves 4; 75 ÷ 6 leaves 3; and 12 is left for the hours, `12:34:56`.

### Lines 113–114: which day

```forth
: .DAY ( F: t -- )  \ the day: +0 today, +1 tomorrow (UTC)
  RSEC FLOOR NOW RSEC FLOOR F- F>S [CHAR] + EMIT 0 .R ;
```

`.DAY` shows a time's UTC day counted from the clock's: `+0` for the same day, `+1` for the next. A date would not fit on a pass line beside everything else. Both times are rounded to the second first, as `.TM` rounds them, so that the day and the time agree: a pass rising at 23:59:59.8 shows as `+1 00:00:00`.

### Lines 115–119: showing numbers, and waiting for a key

```forth
\ ------------------------------------------------------------- showing
: .F ( F: r -- ) ( n -- )  \ r to n significant digits, and a space
  PRECISION >R SET-PRECISION F. R> SET-PRECISION ;
: .LL ( F: deg -- ) ( c+ c- -- ) FDUP F0< IF NIP FABS ELSE DROP THEN 3 .F EMIT ;
: WAIT ( -- c ) KEY DUP 231 = -28 AND THROW ;
```

- **Line 117.** `.F` shows a float to n significant digits: it saves `PRECISION` on the return stack, sets n, shows the number with `F.` (which adds a space), and puts `PRECISION` back.
- **Line 118.** `.LL` shows a latitude or longitude with a letter for its sign. Given the letters for positive and negative, N and S or E and W, it keeps the right one, takes the absolute value, and shows 3 significant digits and then the letter: −77.1 with E and W shows `77.1 W`.
- **Line 119.** `WAIT` waits for a key and returns its code, except for BREAK, code 231, which becomes `THROW -28`, the error a user interrupt raises. `-28 AND` turns a true flag (−1) into −28 and a false one into 0, which `THROW` ignores. Every command waits for keys through `WAIT`, so BREAK always gets back to the prompt.

## Lines 120–143: reading elements from the drive

`EL!` turns one record of the elements file into the values `AT` needs, working out Plan13's derived quantities on the way. The other words here split records into fields and read the file.

### Lines 120–123: buffers

```forth
\ ---------------------------------------------------- reading elements
CREATE LN 129 ALLOT                     \ the record buffer
CREATE NM 17 ALLOT  NM 17 ERASE         \ the satellite's name
CREATE SF 20 ALLOT  S" 100.SATS" SF 2DUP C! 1+ SWAP MOVE
```

- **Line 121.** `LN` holds one record as read. Forth74's files have records of up to 128 characters.
- **Line 122.** `NM` holds the loaded satellite's name as a counted string, a length byte and up to 16 characters. It starts empty.
- **Line 123.** `SF` holds the file spec as a counted string of up to 19 characters, starting as `100.SATS`: the file `SATS` on device 100, the drive. `2DUP C!` stores the length, and `1+ SWAP MOVE` copies the characters after it.

### Lines 124–129: fields

```forth
: FLD ( a u -- a' u' f n )  \ split off the field up to the next comma, in capitals
  2DUP BEGIN DUP WHILE OVER DUP C@ DUP 96 > BL AND - DUP ROT C! [CHAR] , <> WHILE 1 /STRING REPEAT THEN
  2SWAP 2 PICK -  2SWAP DUP IF 1 /STRING THEN 2SWAP ;
: F# ( a u -- a' u' F: r )  FLD >FLOAT 0= -24 AND THROW ;
: REC? ( a u -- f )  \ a satellite? (its epoch starts with a digit)
  FLD 2DROP FLD DROP C@ [CHAR] 0 - 10 U< NIP NIP ;
```

- **Line 125.** `FLD` copies the string and moves the copy on to the next comma or the end, with the same two-exit loop as `-NUM`. The stack is then a, u, a₂, u₂, with a₂ at the comma. On the way it puts each small letter into capitals where it lies, so a field comes back in capitals: `DUP 96 > BL AND -` takes 32, the distance from `a` to `A`, from any code above 96 (the four signs after `z` move too, but no name uses them), and `DUP ROT C!` stores the letter back before the comma test. So the names `LOAD` searches and shows are in capitals, `Taurus 1` becomes `TAURUS 1`, and the numbers are left as they were. Doing this here, in a loop that every field already goes through, costs 22 bytes, where a word of its own would cost more than SATTRACK has to spare.
- **Line 126.** `2SWAP 2 PICK -` gives the field's length, u − u₂, so the field is the address a and that length. If the scan stopped at a comma (u₂ is not 0), `1 /STRING` steps past it. The last `2SWAP` puts the rest of the record beneath the field, ready for the next `FLD`.
- **Line 127.** `F#` reads the next field as a float. A field that is not a number throws −24, the error for an invalid number. An empty field reads as 0, which is how the optional frequencies default to 0.
- **Line 129.** `REC?` tells a satellite's record from a header line. It skips the name, takes the first character of the epoch and checks for a digit; a CSV header has `EPOCH` there. `NIP NIP` drops the rest of the record from beneath the flag.

### Lines 130–141: `EL!`

```forth
\ OBJECT_NAME,EPOCH,MEAN_MOTION,ECCENTRICITY,INCLINATION,RA_OF_ASC_NODE,
\ ARG_OF_PERICENTER,MEAN_ANOMALY,REV_AT_EPOCH,MEAN_MOTION_DOT[,down,up]
\ (REV_AT_EPOCH is not used)
: EL! ( a u -- )
  FLD 16 MIN DUP NM C! NM 1+ SWAP MOVE  FLD >TIME TO EPO
  F# 2PI F* TO MM  F# TO EC  F# RAD FSINCOS TO CI TO SI
  F# RAD TO RA  F# RAD TO WP  F# RAD TO MA  FLD 2DROP
  F# 2PI F* MM F/ -3 S>F F/ TO DC  F# TO FDN  F# TO FUP  2DROP
  2.975536354E15 MM FDUP F* F/ FLN 3 S>F F/ FEXP TO A0
  A0 F1 EC FDUP F* F- FSQRT F* TO B0
  RE A0 F* B0 FDUP F* F/ FDUP F* 1.623945E-3 F* MM F*
  FDUP CI F* FNEGATE TO QD  CI FDUP F* 5 S>F F* F1 F- F* HALF F* TO WD ;
```

Lines 130–132 document the record: the OMM fields in order, the optional frequencies, and that the revolution number is skipped. `tools/omm2sat.py` writes such records from CelesTrak, Space-Track or AMSAT data.

- **Line 134.** The name, cut to 16 characters, goes to `NM`. The epoch goes through `>TIME`, which reads OMM's `2026-12-13T06:39:51.196` as it reads a typed time.
- **Line 135.** Mean motion in revolutions a day, × 2π, in radians a day; the eccentricity as it is; the inclination in radians, kept as its cosine (`CI`) and sine (`SI`).
- **Line 136.** The node's right ascension, the argument of perigee and the mean anomaly, in radians. `FLD 2DROP` skips the revolution number.
- **Line 137.** The drag term. OMM's `MEAN_MOTION_DOT` is half the rate the mean motion changes, ṅ/2, in revolutions a day per day, as in a TLE. Plan13 takes DC = −2(ṅ/2)/(3n), in radians, and uses DC·T/2. `AT` uses DC·T, so here the 2s cancel and DC = (ṅ/2)·2π/n/(−3). Then come the frequencies, 0 when absent, and `2DROP` drops whatever is left of the record.
- **Line 138.** The semi-major axis from Kepler's third law, a = (GM/n²)^⅓. GM is 398,600.44 km³/s², written as 2.975536354 × 10¹⁵ km³ per day² because n is per day. The cube root is exp(ln x / 3).
- **Line 139.** The semi-minor axis, b = a·√(1 − e²).
- **Lines 140–141.** The drift the Earth's equatorial bulge gives the node and the perigee, with J₂ = 1.08263 × 10⁻³; 1.623945 × 10⁻³ is 1.5·J₂. `HALF F*` halves for the perigee's ½: 4 bytes, where `2 S>F F/` took 8.

```math
k = \tfrac{3}{2}J_2\left(\frac{R_E\,a}{b^2}\right)^2 n, \qquad \dot\Omega = -k\cos i, \qquad \dot\omega = \tfrac{k}{2}\,(5\cos^2 i - 1)
```

The node moves west for an orbit inclined under 90° and east above it, which is how a sun-synchronous orbit near 98° keeps pace with the Sun. The perigee stands still at 63.4°, where 5cos²i = 1, the inclination Molniya orbits use.

### Lines 142–143: the file

```forth
: OPEN ( -- ) SF COUNT R/O OPEN-FILE THROW DROP ;
: READ ( -- a u f ) LN 129 1 READ-LINE THROW LN -ROT ;  : SHUT ( -- ) 1 CLOSE-FILE THROW ;
```

- **Line 142.** `OPEN` opens the file named in `SF` for reading; an error, such as no drive or no file, throws. The file's id is dropped: Forth74 keeps one file open at a time, and its id is always 1, so the code writes `1` where an id is needed.
- **Line 143.** `READ` reads the next record into `LN` and leaves its address, its length and a flag, false at the end of the file. `-ROT` tucks the address beneath the length and flag. `SHUT` closes the file; `LOAD` and `NEXT` close it four times between them, and a word for it saves 4 bytes.

If `LOAD` or `NEXT` is stopped part way, by BREAK or a bad field, Forth74's error handler closes the open file, so the next command can open it again.

## Lines 144–187: finding passes

`PASS` finds the next pass by stepping through time, coarsely while the satellite is below the horizon and more finely through the pass, then pins down the moments it rises and sets by interpolation. `PASS?` repeats it until a pass is high enough. One pass costs 25 to 35 position calculations, about a minute and a quarter under TI's ROMs in the emulator.

### Lines 144–147: pass values

```forth
\ -------------------------------------------------------------- passes
0E FVALUE T1  0E FVALUE E1  0E FVALUE AOS  0E FVALUE LOS  0E FVALUE EMAX
0E FVALUE TEND  0 VALUE AAZ  0 VALUE LAZ  0 VALUE FLG  7E-4 FCONSTANT GAP
: KEEP ( F: t -- t ) FDUP TO T1 EL TO E1 ;
```

- **Lines 145–146.** `T1` and `E1` remember the previous time and elevation, so that a horizon crossing can be caught between them and the next step. `AOS` and `LOS` are the times the satellite rises and sets (acquisition and loss of signal), `EMAX` its highest elevation, `TEND` the end of the search. `AAZ` and `LAZ`, the azimuths at AOS and LOS, are whole degrees; `FLG` holds the pass's flags. `GAP`, 7 × 10⁻⁴ days (about a minute), is the shortest step of the search and the time a new search starts after a pass has set; it is used three times, so as an `FCONSTANT` it costs 2 bytes each instead of 12.
- **Line 147.** `KEEP` copies the current time and elevation into `T1` and `E1`.

### Lines 148–152: the horizon crossing

```forth
: ZERO ( F: t -- t' )  \ where the elevation is 0, between T1 and t
  6 0 DO EL E1 F- FDUP F0= IF FDROP LEAVE THEN
    FOVER T1 F- EL F* FSWAP F/ FOVER FSWAP F-  EL FSWAP EL@
    EL F0< 1 FPICK F0< <> IF FROT TO T1 FSWAP TO E1 ELSE FROT FDROP FSWAP FDROP THEN
    EL FABS 0.03E F< IF LEAVE THEN LOOP ;
```

`ZERO` finds where the elevation crosses 0, given a time t on one side of the horizon and `T1` on the other. It uses regula falsi: draw a straight line between the two points, take where it crosses zero, then keep whichever half still holds the crossing.

```math
t_n = t - \mathrm{EL}(t)\,\frac{t - T_1}{\mathrm{EL}(t) - E_1}
```

- **Line 149.** At most six rounds. `EL E1 F-` is the change in elevation between the two points; if it is 0, there is no line to follow, and the loop stops.
- **Line 150.** `FOVER T1 F- EL F* FSWAP F/` is EL·(t − T₁)/(EL − E₁), and `FOVER FSWAP F-` takes it from t, leaving t and tₙ. `EL FSWAP` slips the elevation at t between them, and `EL@` works out everything at tₙ. The stack is t, EL(t), tₙ.
- **Line 151.** If the elevations at tₙ and t have opposite signs, the crossing is between them, so t and its elevation become `T1` and `E1`. Otherwise it is between `T1` and tₙ, and t and EL(t) are dropped. Either way tₙ is now t.
- **Line 152.** It stops once the elevation is within 0.03° of zero, about a second of the satellite's motion or less.

`ZERO` leaves the crossing time with everything at it already worked out, so the azimuth there can be read straight from `AZ`.

### Lines 153–157: sunlight and the highest point

```forth
\ FLG: 1 sunlit at some point, 2 sunlit throughout, 4 visible to the
\ eye, 8 still up at the end of the search, 16 up at the start
: FL! ( -- )  \ note the sunlight, and the highest point so far
  SUN LIT? IF FLG 1 OR ELSE FLG -3 AND THEN VIS? 4 AND OR TO FLG
  EL EMAX FMAX TO EMAX ;
```

`FLG` packs five yes-or-no facts into its bits:

| Value | Means |
| --- | --- |
| 1 | sunlit at some point |
| 2 | sunlit throughout |
| 4 | visible to the eye at some point |
| 8 | still up when the search ended |
| 16 | already up when the search began |

- **Line 156.** At each point the search checks: the Sun for this moment; then, if the satellite is lit, set 1, and if not, clear 2 (`-3 AND`, since −3 has every bit set but that one). `VIS? 4 AND` is 4 when visible, because true is −1 with every bit set, or else 0; `OR` adds it in.
- **Line 157.** `EMAX` keeps the highest elevation seen.

"Sunlit throughout" starts true and is cleared by any point in shadow; "sunlit at some point" starts false and is set by any point in light.

### Lines 158–169: one pass

```forth
: PASS ( F: t -- f )  \ the next pass from day number t, before TEND
  EL@ 18 TO FLG  MM 7 S>F F< IF  \ geostationary: always up, or never
    FDUP TO AOS TEND TO LOS AZ F>S DUP TO AAZ TO LAZ EL TO EMAX
    27 TO FLG FDROP EL MINEL S>F F< 0= EXIT THEN
  EL F0< IF  2 TO FLG
    BEGIN EL F0< WHILE KEEP EL FNEGATE RS RE F- 4.1666667E-8 F* 1.61E-4 F+ F*
      GAP F+ F+ FDUP TEND F> IF FDROP FALSE EXIT THEN EL@ REPEAT ZERO THEN
  FDUP TO AOS  AZ F>S TO AAZ  EL TO EMAX
  BEGIN FL! KEEP EL F1 F- RAD FCOS RS RE F- FSQRT F* 1E-4 F* F+
    FDUP TEND F< WHILE EL@ EL F0< 0= WHILE
  REPEAT ZERO ELSE FLG 8 OR TO FLG THEN  TO LOS  AZ F>S TO LAZ
  FL! AOS LOS F+ HALF F* AT LOOK FL! TRUE ;
```

- **Line 159.** Everything at the start time. `FLG` starts at 18, up at the start (16) and sunlit throughout (2), until shown otherwise. A mean motion under 7 radians a day, 1.11 revolutions, counts as geostationary.
- **Lines 160–161.** A geostationary satellite hardly moves in the sky, so its "pass" runs from the start to `TEND`, at the azimuth and elevation it has now. Its flags are 27 (16 + 8 + 2 + 1): up at both ends, and taken as sunlit throughout without a check. It is a pass only if its elevation reaches `MINEL`.
- **Line 162.** If the satellite is below the horizon, the up-at-the-start bit goes (`FLG` = 2) and the search for AOS begins.
- **Lines 163–164.** While it is below: `KEEP` the point, then step forward by the time in the formula below. The further below the horizon, and the higher the orbit, the longer the step, since the satellite cannot be about to rise. Every step is at least `GAP`, 7 × 10⁻⁴ days, about a minute. For the ISS it is 15 seconds per degree below the horizon plus that minute: 22 minutes from −80°. A step past `TEND` means no pass, so `FALSE`; otherwise `EL@` at the new time and round again. Once the satellite is up, `ZERO` finds the moment it rose, between the last point below and the first above.
- **Line 165.** That moment is AOS, and its azimuth and elevation are kept. If the satellite was up already, AOS is the start time.
- **Line 166.** Through the pass: note the flags and highest point (`FL!`), `KEEP` the point, and step by the second formula below. That is about 3 minutes near the horizon for the ISS and 5½ for AO-7, shrinking towards the top of a pass, where the elevation changes fastest and the highest value is decided. The 1° keeps the step from reaching 0 for a pass straight overhead.
- **Line 167.** Two exits: the step went past `TEND`, or the satellite has set (`EL F0< 0=` carries on while it is up).
- **Line 168.** If it has set, `ZERO` finds LOS between the last point up and the first below. If the search ran out instead, 8 is set, and LOS is just the last step. Then `TO LOS`, and the azimuth there goes to `LAZ`.
- **Line 169.** The flags at LOS, then at the pass's midpoint, (AOS + LOS)/2. A pass is nearly symmetric about its highest point, so the midpoint can catch a higher elevation than any step did, and it counts in the sunlight checks too. `TRUE`: a pass.

The step below the horizon (lines 163–164) and through the pass (line 166), with r − R\_E the satellite's height in km:

```math
\Delta t_{\text{below}} = (-\mathrm{EL})\left(4.17\times10^{-8}\,(r - R_E) + 1.61\times10^{-4}\right) + 7\times10^{-4}\ \text{days}
```

```math
\Delta t_{\text{up}} = 10^{-4}\,\sqrt{r - R_E}\,\cos(\mathrm{EL} - 1^\circ)\ \text{days}
```

Lines 166–168 are the standard's loop with two exits, `BEGIN … WHILE … WHILE … REPEAT … ELSE … THEN`. Leaving at the second `WHILE` goes on after `REPEAT`, to `ZERO`; leaving at the first goes to the code after `ELSE`.

### Lines 170–173: a pass high enough

```forth
: PASS? ( F: t -- f )  \ the next pass that reaches MINEL, within 2 days
  FDUP 2 S>F F+ TO TEND
  BEGIN PASS 0= IF FALSE EXIT THEN EMAX MINEL S>F F< WHILE
    LOS GAP F+ REPEAT TRUE ;
```

`PASS?` sets the end of the search two days after t, then calls `PASS` until a pass reaches `MINEL`, starting each new search `GAP`, a minute, after the last pass set. No pass before `TEND` gives `FALSE`.

### Lines 174–179: showing a pass

```forth
: .FLG ( -- ) S" EPPSVVVV" DROP FLG 7 AND + C@ EMIT
  FLG 16 AND IF [CHAR] * EMIT THEN ;
: .PASS ( -- )  \ day, AOS, its azimuth, max el, LOS azimuth, length
  AOS .DAY SPACE AOS .TM AAZ 4 .R EMAX F>S 3 .R LAZ 4 .R SPACE
  LOS AOS F- 1440 S>F F* FDUP F>S 0 .R [CHAR] : EMIT
  FDUP FLOOR F- 60 S>F F* F>S 0 <# # # #> TYPE SPACE .FLG ;
```

- **Lines 174–175.** `.FLG` picks a letter from `EPPSVVVV` by the low three bits of `FLG`: 0 is E, in shadow throughout; 1 is P, partly sunlit; 3 is S, sunlit throughout; 4 to 7, visible at some point, are V. Index 2 cannot happen once `FL!` has run, since a point in shadow clears 2 and a point in light sets 1, so its P is a filler. A `*` follows when the pass was under way at the start.
- **Lines 176–179.** `.PASS` shows a pass on one display line: the day, AOS, its azimuth, the highest elevation, the azimuth at LOS, the length in minutes and seconds, and the letter. The length is (LOS − AOS) × 1440 minutes; `F>S` gives the whole minutes, and the fraction × 60 the seconds, shown as two digits by `0 <# # # #> TYPE`.

```text
+1 00:12:46  28 27 162 20:15 V
```

Rising tomorrow (UTC) at 00:12:46, azimuth 28°, up to 27°, setting at 162° after 20 minutes 15 seconds, visible to the eye at some point. The line is 30 characters, 31 with a `*`: the width of the display.

### Lines 180–182: Doppler

```forth
299792.458E FCONSTANT CL
: RX ( -- F: f ) FDN FDUP RR F* CL F/ F- ;
: TX ( -- F: f ) FUP FDUP RR F* CL F/ F+ ;
```

- **Line 180.** `CL` is the speed of light in km/s.
- **Line 181.** `RX` is the downlink as heard, f·(1 − v/c), with v the range rate. A satellite coming closer, v negative, is heard high.
- **Line 182.** `TX` is the uplink to send so that it arrives on the satellite's frequency, f·(1 + v/c): the shift worked backwards.

### Lines 183–187: a pass table

```forth
60 VALUE TS                             \ seconds between table lines
: TABLE ( -- )  \ the pass found last, a line every TS seconds
  AOS BEGIN FDUP LOS F< WHILE FDUP RATE PAGE FDUP .TM AZ F>S 4 .R EL F>S 3 .R
    SPACE FDN F0= IF RNG F>D 0 D.R ." km" ELSE RX 9 .F THEN
    WAIT DROP TS S>F DAY F/ F+ REPEAT FDROP ;
```

`TABLE` steps from AOS to LOS, `TS` seconds at a time, 60 to start with. At each step it works out everything with `RATE`, clears the display and shows the time, azimuth and elevation, then the downlink as heard to 9 significant digits or, with no frequency set, the range in km. Each line waits for a key; BREAK leaves. The range goes through a double (`F>D 0 D.R`), since a geostationary satellite is 37,000 km away and a cell holds only up to 32,767; `F>S` would have shown `Out of range`.

```text
03:58:55   3  0 145.952134
```

## Lines 188–239: tracking, and the commands

The last part holds the four tracking pages and the words a user types. Each command reads its arguments from the rest of the line, sets the matching values, and calls the words above.

### Lines 188–197: the four tracking pages

```forth
\ ------------------------------------------------------------ tracking
: .P0 NM COUNT 8 MIN TYPE ."  A" AZ 4 .F ." E" EL 3 .F ." R" RNG F>D 0 D.R ;
: .P1 FDN F0= IF ." RR " RR 4 .F ." km/s" EXIT THEN
  ." RX" RX 9 .F ." TX" TX 9 .F ;
: .P2 ( -- )  \ the point below the satellite, and its height
  SV 2 [] F@ RS F/ FDUP FASIN DEG [CHAR] N [CHAR] S .LL SPACE
  SV FLOAT+ F@ SV F@ FATAN2 DEG [CHAR] E [CHAR] W .LL SPACE
  FDUP F* RE F* FL F* RS F+ RE F- F>D 0 D.R ." km" ;
: .P3 NOW .TM  SUN LIT? IF ."  Sunlit" ELSE ."  Eclipse" THEN
  VIS? EL F0> AND IF ."  Visible" THEN ;
```

Each page fills one display line:

```text
AO-7 A65.01 E22.3 R2735
RX145.951284 TX432.146198
44.3 N 52.8 W 1456km
00:20:00 Eclipse
```

- **Line 189.** `.P0`: the name, 8 characters at most; the azimuth to 4 significant digits and the elevation to 3; the range in whole km, through a double, as in `TABLE`: `R37207` for QO-100.
- **Lines 190–191.** `.P1`: the frequencies to set, with Doppler: `RX` to listen on and `TX` to send on. Without a downlink frequency it shows the range rate in km/s instead.
- **Lines 192–195.** `.P2`: the point below the satellite and its height. z/r is the sine of the latitude; its arcsine is shown with N or S, and a copy stays on the stack. The longitude is atan2(y, x), shown with E or W. The height is r − R\_E(1 − f·sin²φ): the distance from the centre less the ellipsoid's radius at that latitude, to first order in the flattening, shown through a double like the range (35,795 km for QO-100).
- **Lines 196–197.** `.P3`: the clock, then whether the satellite is sunlit or eclipsed, and whether it is visible. `VIS?` asks only about the light, a sunlit satellite and a dark sky, so `EL F0> AND` adds the third condition: above the horizon. Without it, the ISS 38° below the horizon at dusk showed as `Visible`.

The latitude in `.P2` is geocentric, measured at the Earth's centre, where a map's is geodetic; the two differ by up to about 0.2°, a digit or two in the last place shown.

### Lines 198–199: the page table and the tracking settings

```forth
CREATE PAGES ' .P0 , ' .P1 , ' .P2 , ' .P3 ,
0 VALUE PG  2 VALUE STEP  24200 VALUE CALC
```

- **Line 198.** `PAGES` is a table of the four pages' execution tokens: `'` finds a word's token, and `,` stores it.
- **Line 199.** `PG` is the page showing, 0 to 3. `STEP` is the seconds between updates. `CALC` is the milliseconds an update takes the TI-74 to work out and show, which the clock must allow for.

### Lines 200–207: `TRACK`

```forth
\ ------------------------------------------------------------ commands
: TRACK ( -- )  \ live; a key changes the page, + and - the clock
  BEGIN NOW RATE PAGE PAGES PG CELLS + @ EXECUTE
    0 BEGIN DUP STEP 10 * < KEY? 0= AND WHILE 100 MS 1+ REPEAT
    100 M* CALC M+ D>F 8.64E7 F/ NOW F+ TO NOW
    KEY? IF WAIT DUP 13 = IF DROP EXIT THEN DUP [CHAR] - = SWAP [CHAR] + = -
      ?DUP IF S>F DAY F/ NOW F+ TO NOW ELSE PG 1+ 3 AND TO PG THEN THEN
  AGAIN ;
```

The TI-74 has no clock a program can read, so `TRACK` keeps time itself: it counts the time it waits and adds an allowance for the time it spends computing.

- **Line 202.** Everything at `NOW`, with the range rate; clear the display; run the current page, whose token is at `PAGES PG CELLS +`, 2 bytes to a token.
- **Line 203.** Wait in steps of 100 ms, counting them, for `STEP` seconds (`STEP 10 *` steps) or until a key is pressed.
- **Line 204.** Move the clock on by the steps waited × 100 ms, plus `CALC` ms. 8.64 × 10⁷ is the milliseconds in a day. The sum is made in a double (`M*` multiplies into one, `M+` adds `CALC` to it, `D>F` makes a float), so `STEP` can be as long as wanted. In a cell it passed 32,767 above `STEP` 28 with the `CALC` of 4,600 there was then (290 steps × 100 + 4,600 = 33,600), came out negative, and moved the clock back; with today's 24,200 it would pass it above `STEP` 8.
- **Line 205.** If a key was pressed: ENTER, 13, leaves; BREAK throws, through `WAIT`. For anything else, `DUP [CHAR] - = SWAP [CHAR] + = -` works out (key is −) − (key is +).
- **Line 206.** A result that is not 0 moves the clock that many seconds (`S>F DAY F/`, seconds into days); any other key shows the next page, wrapping from 3 to 0 (`1+ 3 AND`).

A true flag is −1, which is why the tests come in that order: + gives 0 − (−1) = +1 and moves the clock a second forward, and − gives −1 − 0 = −1 and moves it back. An earlier version had the two tests the other way round, so the keys worked backwards; the `TRACK` test in `tests/t_apps.py` now checks both.

### Lines 208–211: `PASSES`

```forth
: PASSES ( -- )  \ the coming passes; T shows one line by line
  NOW BEGIN PAGE ." Looking..." PASS? WHILE PAGE .PASS
    WAIT BL OR [CHAR] t = IF TABLE THEN LOS GAP F+ REPEAT
  PAGE ." No pass in 2 days" WAIT DROP ;
```

From the clock's time: show `Looking...` while `PASS?` searches, show the pass found, and wait for a key. T shows the pass's table; any other key searches on from `GAP`, a minute, after LOS. It goes on until a two-day search finds nothing, or BREAK. `BL OR` turns a capital into a small letter (BL is 32), so T and t both show the table: the TI-74 types small letters unless SHIFT is held or UCL is on.

### Lines 212–214: `SITE`

```forth
: ARG ( "number" -- F: r ) PARSE-NAME >FLOAT 0= -24 AND THROW ;
: SITE ( "lat lon height" -- )  \ degrees north and east, metres
  ARG TO LAT  ARG TO LON  ARG TO HT  (SITE) ;
```

- **Line 212.** `ARG` reads the next word on the line as a float, throwing −24 if it is not a number. `>FLOAT` accepts `38.88` without the `E` the interpreter needs, so values can be typed naturally.
- **Lines 213–214.** `SITE` reads the latitude, longitude and height, then works out the site's vectors.

### Lines 215–221: `GRID`

```forth
: GL ( a -- n ) C@ 31 AND 1- ;         \ a letter, A or a = 0
: GRID ( "locator" -- )  \ the site from a 4- or 6-character locator
  PARSE-NAME 6 < IF S" LL" DROP F1 ELSE DUP 4 + HALF THEN
  OVER GL 20 * 2 PICK 2 + C@ 15 AND 2* + 180 - S>F
  DUP GL S>F 2 FPICK F+ 12 S>F F/ F+ TO LON
  OVER 1+ GL 10 * 2 PICK 3 + C@ 15 AND + 90 - S>F
  1+ GL S>F FROT F+ 24 S>F F/ F+ TO LAT DROP (SITE) ;
```

A Maidenhead locator such as FM18lv names a field (two letters, 20° of longitude by 10° of latitude), a square (two digits, 2° by 1°) and a subsquare (two letters, 5′ by 2.5′).

- **Line 215.** `GL` turns a letter into 0–25: `31 AND` keeps the low five bits, 1 for A or a, so capitals and small letters read alike.
- **Line 217.** `PARSE-NAME` takes the locator, and `6 <` uses up its length. A 4-character locator gets the subsquare LL and an offset of 1 on the float stack; otherwise the subsquare is the fifth and sixth characters, with an offset of ½. Either way the subsquare's address now sits above the locator's.
- **Line 218.** The square's west edge: the field letter × 20 + the square digit × 2 − 180. `15 AND` turns a digit character into its value.
- **Line 219.** Plus (letter + offset)/12°, to `LON`. `2 FPICK` copies the offset from under the edge: the middle of the subsquare, or with LL and 1, (11 + 1)/12 = 1°, the middle of the square.
- **Line 220.** The square's south edge: letter × 10 + digit − 90.
- **Line 221.** Plus (letter + offset)/24°, to `LAT`, `FROT` bringing the offset up from below (with LL, (11 + 1)/24 = ½°); then the site's vectors. The height stays as it was.

FM18lv gives 38.89583° N, 77.04167° W, and FM18 the centre of the square exactly, 38.5° N, 77° W. LL with ½ would be the subsquare just south-west of the centre, 2.5′ and 1.25′ from it, which is what an earlier version used; the libraries guide promised the centre, and now it is.

### Lines 222–225: `UTC`, `FREQ`, `FILE`

```forth
: UTC ( "date time" -- )  0 PARSE >TIME TO NOW NOW .TM ;
: FREQ ( "down up" -- )  \ MHz at the satellite
  ARG TO FDN  ARG TO FUP ;
: FILE ( "spec" -- )  PARSE-NAME 19 MIN DUP SF C! SF 1+ SWAP MOVE ;
```

- **Line 222.** `UTC` takes the rest of the line as a date and time (`0 PARSE` looks for a character 0, which is never there), sets the clock, and shows the time back as a check.
- **Lines 223–224.** `FREQ` sets the downlink and uplink frequencies, in MHz.
- **Line 225.** `FILE` names another elements file, up to 19 characters.

### Lines 226–231: `LOAD`

```forth
: LOAD ( "text" -- )  \ a satellite whose name holds the text: ENTER
  0 PARSE FLD 2SWAP 2DROP OPEN BEGIN READ WHILE 2SWAP 2OVER REC? IF 2OVER FLD 2SWAP 2DROP 2OVER
      SEARCH NIP NIP IF PAGE 2OVER FLD 2SWAP 2DROP TYPE ."  ?" WAIT 13 = IF
        2DROP EL! SHUT PAGE ." Age " NOW EPO F- 3 .F ." days"
        EXIT THEN THEN THEN 2SWAP 2DROP REPEAT
  2DROP 2DROP SHUT PAGE ." Not found" ;
```

The search text stays on the stack while records pass over it: beneath each record as it is read, and above it while the record is looked at.

- **Line 227.** Take the rest of the line as the text and put it into capitals with `FLD` (`2SWAP 2DROP` keeps the field, all the text unless it holds a comma), open the file, and read records. `2SWAP` brings the text above the record, and `2OVER` copies the record for `REC?`. For each satellite record, `2OVER FLD 2SWAP 2DROP` leaves the name field, in capitals, above the text, and `2OVER` brings up a copy of the text: 10 bytes fewer than the `5 PICK 5 PICK` it replaced, which pays for most of what the capitals cost.
- **Line 228.** `SEARCH` looks for the text in the name, and only its flag is kept. On a match, show the name with a question mark and wait for a key.
- **Line 229.** ENTER takes the satellite: the text goes, `EL!` reads the record, the file is closed, and the age of the elements, `NOW` − epoch, is shown in days.
- **Line 230.** Any other key, a name without the text, or a header line: `2SWAP 2DROP` drops the record, leaving the text, and the next is read.
- **Line 231.** At the end of the file: drop the last read and the text, close the file, and say `Not found`.

Both the text and the names are in capitals when `SEARCH` compares them, so `LOAD iss`, `LOAD Iss` and `LOAD ISS` all find `ISS`, and `LOAD taurus` finds `Taurus 1`, shown as `TAURUS 1`. An empty text is found in every name, so `LOAD` on its own offers each satellite in turn.

### Lines 232–237: `NEXT`

```forth
: NEXT ( -- )  \ the next pass of every satellite; ENTER keeps one
  OPEN BEGIN READ WHILE 2DUP REC? IF EL! PAGE NM COUNT TYPE ."  ..."
      NOW PASS? PAGE NM COUNT 8 MIN TYPE SPACE IF AOS .DAY SPACE AOS .TM
        EMAX F>S 3 .R SPACE .FLG ELSE ." none" THEN
      WAIT 13 = IF SHUT EXIT THEN ELSE 2DROP THEN
  REPEAT 2DROP SHUT ;
```

- **Line 233.** For each satellite in the file: load it with `EL!`, and show its name with `...` while searching.
- **Lines 234–235.** Its next pass from the clock's time, reaching `MINEL`, within two days: the name, the day, AOS, the highest elevation and the letter. Otherwise `none`.
- **Line 236.** ENTER stops with this satellite loaded and its pass still in `AOS` and `LOS`, so `TABLE` typed at the prompt shows it. Any other key goes on; header lines are dropped.
- **Line 237.** At the end of the file, close it.

```text
ISS +0 16:39:02 28 S
AO-7 +1 00:12:46 27 V
```

### Lines 238–239: the end

```forth
(SITE)
.( SATTRACK loaded )
```

- **Line 238.** Works out the vectors for the default site, so every command works before `SITE` or `GRID` is used.
- **Line 239.** `.(` shows a message while loading: the last thing the file does.

## Design notes and limits

SATTRACK fits a full tracker into 6,070 bytes by economising everywhere, and reproduces Plan13 within the TI-74's 16 digits. Reading it line by line turned up a few limits, and a bug in the + and − keys of TRACK; an engineering review of 2.2.1 found more. Those that could be put right are fixed in 2.3.0, and listed below with the limits that remain.

**How it saves memory**

- Floats used often are `FCONSTANT`s (`F1`, `HALF`, `DAY`, `GAP`, `2PI`): 2 bytes a use against 12 for a written float.
- Whole numbers are written as integers and converted when used, `7 S>F` and the like: 6 bytes where a float would take 12, 18 times over.
- Working values do two jobs where the jobs never overlap, and two vectors live in `PAD`, outside the dictionary.
- The file id is written as `1`, which Forth74 guarantees, rather than kept in a variable.
- A word used once is written out where it is used, as the two-digit seconds of `.PASS` are: that saves 12 bytes, its header, its return and the call to it.

**How good the numbers are**

- Day numbers near 740,000 keep ten decimal places in 16 digits, a resolution of well under a millisecond.
- Against `tests/plan13.py`, a Python transcription of Plan13, positions agree to a ten-millionth of a degree, and passes to the second.
- Against SGP4 on the same elements, the model differs by 13 km for the ISS over three days and 105 km for a Molniya orbit, mostly along the track, so passes start within a few seconds of SGP4's. The elements' age matters more.

**How long it takes**

- A position takes 2.4 to 2.9 seconds under TI's ROMs in the emulator, and a pass 25 to 35 of them. A real TI-74 may be up to four times slower, depending on how fast it reads the cartridge.
- `TRACK` allows 24.2 seconds for each update (`CALC`), the time a TI-74 takes, which can be tuned against a watch.

**Fixed in 2.3.0**

| Where | What happened |
| --- | --- |
| `TRACK`, line 204 | Steps waited × 100 + `CALC` had to stay under 32,768, the largest cell: `STEP` above 28 overflowed, and the clock jumped back. The sum is now a double. |
| `.P0`, `.P2`, `TABLE` | A range or height over 32,767 km, a geostationary satellite's, gave `Out of range`. They go through a double now. |
| `.P3`, line 197 | `Visible` asked only about the light, so a satellite below the horizon could be visible. It must be above the horizon too. |
| `GRID`, lines 217–221 | A 4-character locator was taken as its subsquare LL, 2.5′ and 1.25′ from the centre. It is the centre now. |
| `.TM`, `.DAY`, lines 112–114 | 23:59:59.8 showed as 24:00:00 of the same day; times are now rounded once, before the day is taken, and show as 00:00:00 the next. |

**Changed in 2.3.4b**

| Where | What happened |
| --- | --- |
| `LOAD`, lines 226–231 | The text had to match the name letter for letter, capitals and all, and the TI-74 types small letters unless SHIFT is held or UCL is on, so `LOAD iss` found nothing. `FLD`, line 125, now puts the text and the names into capitals, and names are shown in capitals. |
| `PASSES`, line 210 | Only a capital T showed the table; t does too now. |

The bytes these took came back from `SHUT`, `2 S>F` in place of `2E`, `HALF F*` in place of `2 S>F F/`, `.2` written out in `.PASS`, and `2OVER` in `LOAD`: SATTRACK still takes 6,070 bytes.

**Limits that remain**

| Where | What happens |
| --- | --- |
| `PASS`, line 163 | Below the horizon every step is at least a minute, so a grazing pass shorter than that can be stepped over. |
| `PASS`, lines 160–161 | A geostationary satellite is always flagged sunlit; eclipses near the equinoxes are not checked. |
| `LIT?`, line 87 | The shadow is a cylinder with no penumbra. |
| `.P2`, line 193 | The latitude shown is geocentric. |
| `DAY#`, line 103 | The count is right from March 1900 to February 2100 only. |
