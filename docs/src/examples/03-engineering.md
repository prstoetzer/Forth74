# Engineering {#engineering}

Five libraries for the bench and the desk: electronics with metric
prefixes, complex numbers and AC impedances, simultaneous equations,
statistics with a least-squares line, and unit conversions. All of them
work on the float stack.

## ELEC: electronics {#ex-elec}

Everyday electronics in ohms, farads, henries, hertz and seconds:
resistors in parallel, dividers, reactance, resonance, LED resistors, the
nearest standard resistor value, and the colour code. `.SI` shows a value
with its metric prefix, as `5.033 M` for 5.033 MHz. It takes 885 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `PFX` | -- addr | the prefixes p n u m (none) k M G |
| `.4` | F: r -- | shows r to 4 significant digits |
| `.SI` | F: r -- | shows r with a metric prefix |
| `2PI*` | F: r -- 2πr | |
| `R||` | F: r1 r2 -- r | two resistors in parallel |
| `VDIV` | F: vin r1 r2 -- vout | the voltage across r2 in a divider |
| `XL` | F: hz henries -- ohms | inductive reactance |
| `XC` | F: hz farads -- ohms | capacitive reactance |
| `FRES` | F: henries farads -- hz | resonant frequency |
| `>L` | F: hz farads -- henries | the inductance to resonate |
| `>C` | F: hz henries -- farads | the capacitance to resonate |
| `PWR` | F: volts ohms -- watts | power in a resistor |
| `LED` | F: vsupply vled amps -- ohms | an LED's series resistor |
| `E12T` `E24T` | -- addr | the E12 and E24 series, 10 to 100 |
| `DEC` | -- addr | a float variable used by `NEAREST` |
| `NEAREST` | addr -- ; F: r -- r' | the nearest value in a series |
| `E12` `E24` | F: r -- r' | the nearest E12 or E24 value |
| `.COLOR` | n -- | the name of a colour band |
| `COLORS` | F: ohms -- | the three bands of a 4-band resistor |

### Try it

```session fresh
INCLUDE 100.ELEC
10E3 4.7E3 R|| .SI          → 3.197 k
12E 10E3 4.7E3 VDIV F.      → 3.836734694
10E3 100E-9 F* .SI          → 1. m
7.1E6 10E-6 XL .SI          → 446.1
7.1E6 100E-12 XC .SI        → 224.2
10E-6 100E-12 FRES .SI      → 5.033 M
7.1E6 100E-12 >L .SI        → 5.025 u
12E 2.1E 20E-3 LED E12 .SI  → 470.
5.1E3 E24 .SI               → 5.1 k
4.7E3 COLORS                → yellow violet red
1E COLORS                   → brown black gold
```

The lines, in order: 10 kΩ and 4.7 kΩ in parallel; the volts across the
4.7 kΩ of a divider from 12 V; the time constant of 10 kΩ and 100 nF (in
seconds); the reactance of 10 µH and of 100 pF at 7.1 MHz; the resonance
of 10 µH with 100 pF; the inductance that tunes 100 pF to 7.1 MHz; the
nearest E12 resistor for a red LED on 12 V at 20 mA; the nearest E24
value to 5.1 kΩ; and the colour bands of 4.7 kΩ and of 1 Ω.

### How it works

The formulas are the familiar ones: R = R1 R2/(R1 + R2) for two in
parallel; Vout = Vin R2/(R1 + R2) for a divider; X~L~ = 2πfL;
X~C~ = 1/(2πfC); f = 1/(2π√(LC)); and, turning the last round,
L = 1/((2πf)^2^ C), which serves for C as well. Each word is a few float
stack operations. `R||` keeps its two arguments with `FOVER FOVER`,
multiplies one pair, and brings the others up with `FROT FROT` to add.

`.SI` finds the power of a thousand, log~10~|r| divided by 3 and rounded
down, and keeps it between -4 (pico) and 3 (giga). It divides r by that power of 1000, shows the result
to four digits with `.4`, and adds the letter from `PFX`. `.4` changes
`PRECISION`, the number of digits `F.` shows, and puts it back after.

`NEAREST` finds the closest preferred value. It scales r into the range
10 to 100 by a power of ten, which it keeps in `DEC`, and walks the
series to the first value at or above it. Then it picks between that
value b and the one before it, a, by ratio rather than difference, as
the series are geometric: a if r^2^ < ab, b otherwise. The tables are
bytes laid down with `C,`.

`COLORS` gives the first two digits and the multiplier: it scales the
value to two significant digits, rounds, and splits the digits with
`10 /MOD`. A value that rounds up to 100 becomes 10 with the multiplier
one higher. `.COLOR` picks a name from a string of six-letter fields, and
multipliers of -1 and -2 are gold and silver.

### Listing

<!--EXAMPLE:ELEC-->

## COMPLEX: complex numbers and impedance {#ex-complex}

Complex numbers kept as two floats, the real part below the imaginary,
with arithmetic, polar form, and the impedances of resistors, inductors
and capacitors at a frequency kept in `HZ`. It takes 678 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `HZ` | -- addr | the frequency for `ZL` and `ZC` (1 MHz at first) |
| `AR` `AI` `BR` `BI` | -- addr | scratch float variables |
| `Z>V` | F: a b c d -- | puts two complex numbers in `AR AI BR BI` |
| `.4` | F: r -- | shows r to 4 significant digits |
| `Z+` `Z-` | F: z1 z2 -- z | sum and difference |
| `ZNEGATE` | F: z -- -z | |
| `Z*` `Z/` | F: z1 z2 -- z | product and quotient |
| `ZABS` | F: z -- r | the magnitude |
| `ZARG` | F: z -- degrees | the angle |
| `Z.` | F: z -- | shows a +jb |
| `Z.POLAR` | F: z -- | shows magnitude /angle |
| `ZR` | F: ohms -- z | a resistor |
| `ZL` | F: henries -- z | an inductor at `HZ` |
| `ZC` | F: farads -- z | a capacitor at `HZ` |
| `Z||` | F: z1 z2 -- z | two impedances in parallel |

### Try it

```session fresh
INCLUDE 100.COMPLEX
3E 4E ZABS F.                     → 5.
1E 1E 1E -1E Z* Z.                → 2. +j0.
50E 0E 25E 25E Z/ Z.              → 1. -j1.
14.2E6 HZ F!  50E ZR 1E-6 ZL Z+ 100E-12 ZC Z+  Z.POLAR → 54.98 /-24.57 deg
7.1E6 HZ F!  1E-6 ZL 330E-12 ZC Z||  Z. → 0. +j130.
```

The fourth line is a series circuit of 50 Ω, 1 µH and 100 pF at
14.2 MHz: 54.98 Ω at an angle of -24.57°, so the capacitor wins. The last
is 1 µH in parallel with 330 pF at 7.1 MHz, near resonance: almost pure
reactance, 130 Ω inductive.

### How it works

With two numbers of two parts each, four floats are on the stack at
once, more than the stack words handle comfortably, so `Z*`, `Z/` and
`Z||` first store them in four float variables with `Z>V` and then fetch
what each part of the formula needs. (a + jb)(c + jd) is (ac - bd) +
j(ad + bc); the quotient multiplies by the conjugate of the divisor and
divides by c^2^ + d^2^.

`ZARG` uses `FATAN2`, which takes the imaginary and the real part and
gives the angle in the right quadrant; `ZABS` is √(a^2^ + b^2^). `ZL` and
`ZC` turn a component into its impedance at `HZ`: j2πfL, and -j/(2πfC),
with a real part of zero. `Z||` is z1 z2/(z1 + z2).

### Listing

<!--EXAMPLE:COMPLEX-->

## MATRIX: simultaneous equations {#ex-matrix}

Up to six linear equations in as many unknowns, solved by Gaussian
elimination with partial pivoting, and the determinant on the way. It
takes 1217 bytes, of which 420 are the matrix.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `NMAX` | -- 6 | the most equations |
| `MAT` | -- addr | the augmented matrix, 6 rows of 7 floats |
| `N` `ROWS` `SGN` | -- n | values: equations, rows given, the determinant's sign |
| `M[]` | i j -- addr | the address of element i,j (from 0) |
| `EQUATIONS` | n -- | starts a system of n equations |
| `ROW` | F: a1 ... an b -- | gives the next row: coefficients, then the right side |
| `XCHG` | addr1 addr2 -- | swaps two floats in memory |
| `SWAPROWS` | i k -- | swaps two rows |
| `PIVOT` | k -- | brings the largest element of column k up to row k |
| `ELIM` | k -- | clears column k below row k |
| `BACK` | -- | back substitution: the unknowns into the last column |
| `SOLVE` | -- | solves, and shows the unknowns and the determinant |

### Try it

The system 2x~1~ + x~2~ - x~3~ = 8, -3x~1~ - x~2~ + 2x~3~ = -11,
-2x~1~ + x~2~ + 2x~3~ = -3, and then one with no single solution:

```session fresh
INCLUDE 100.MATRIX
3 EQUATIONS
2E 1E -1E 8E ROW  -3E -1E 2E -11E ROW  -2E 1E 2E -3E ROW
SOLVE                             → x1 = 2.
                                  → x2 = 3.
                                  → x3 = -1.
                                  → det = -1.
2 EQUATIONS  1E 2E 3E ROW  2E 4E 6E ROW  SOLVE → Singular
```

### How it works

The matrix holds each equation as a row: n coefficients and then the
right-hand side. `ROW` takes them from the float stack, where the last
one given is on top, so it stores them from the right-hand end back to
the first column with a `-1 +LOOP`.

Elimination works down the diagonal. For each column k, `PIVOT` looks
below the diagonal for the element of largest magnitude and swaps its
row up; dividing by the largest available number keeps the rounding
errors small, and a zero there means the system is singular. Every row
swap changes the sign of the determinant, which `SGN` keeps. `ELIM` then
subtracts the right multiple of row k from each row below it, so that
column k becomes zero under the diagonal. The determinant is the product
of the pivots, times `SGN`.

`BACK` solves from the last row up: each unknown is the row's right-hand
side, less the unknowns already found times their coefficients, divided
by the diagonal element. The results overwrite the right-hand column,
where `SOLVE` finds them to show.

`PIVOT` and `ELIM` use locals, declared with `{: ... :}`: `k` is the
column, and `best` (after the bar) a local with no initial value. Inside
the nested loops of `ELIM`, `J` is the row and `I` the column.

### Listing

<!--EXAMPLE:MATRIX-->

## STATS: statistics and a straight line {#ex-stats}

Statistics on pairs of numbers, entered the way a calculator takes them:
`S+` adds a point and `S-` takes one back. From the sums come the means,
the standard deviations, a least-squares line, its correlation, and
estimates from the line. It takes 714 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `SN` `SX` `SY` `SXX` `SYY` `SXY` | -- addr | n and the sums of x, y, x^2^, y^2^, xy |
| `CLSTAT` | -- | clears the sums |
| `F+!` | addr -- ; F: r -- | adds r to a float variable |
| `S+` | F: x y -- | adds a point |
| `S-` | F: x y -- | takes a point back |
| `N` | F: -- n | the number of points |
| `MEANS` | F: -- xmean ymean | the means |
| `VAR` | F: sumsq sum -- variance | a sample variance from two sums |
| `SDEV` | F: -- sx sy | the sample standard deviations |
| `SLOPE` | F: -- b | the slope of the line y = a + bx |
| `LINE` | F: -- a b | the intercept and the slope |
| `CORR` | F: -- r | the correlation coefficient |
| `YEST` | F: x -- y | y on the line at x |
| `XEST` | F: y -- x | x on the line at y |

### Try it

Five points, roughly on y = 2x:

```session fresh
INCLUDE 100.STATS
1E 2.1E S+  2E 3.9E S+  3E 6.2E S+  4E 7.8E S+  5E 10.1E S+
MEANS F. F.                       → 6.02 3.
SDEV F. F.                        → 3.150714205 1.58113883
LINE F. F.                        → 1.99 0.05
CORR F.                           → 0.9986517556
6E YEST F.                        → 11.99
11.99E XEST F.                    → 6.
```

Two values come back from `MEANS`, `SDEV` and `LINE`, and `F. F.` shows
the top one first: the y mean before the x mean, and the slope b = 1.99
before the intercept a = 0.05.

### How it works

Nothing but the six sums is kept, which is why a point can be taken out
again with `S-`, and why the memory used does not grow with the number
of points. Everything else comes from the sums:

- the sample variance is (Σx^2^ - (Σx)^2^/n)/(n - 1);
- the slope is b = (nΣxy - ΣxΣy)/(nΣx^2^ - (Σx)^2^), and the intercept
  a = (Σy - bΣx)/n;
- the correlation is (nΣxy - ΣxΣy)/√((nΣx^2^ - (Σx)^2^)(nΣy^2^ - (Σy)^2^)).

`S+` adds to all six sums from one point on the float stack, using
`FDUP` and `FOVER` to keep x and y while the squares and the product are
formed. Note that `N` is a float here, the number of points as kept in
`SN`, and that `F+!` is the float version of `+!`.

### Listing

<!--EXAMPLE:STATS-->

## UNITS: conversions {#ex-units}

Conversions between metric and customary units, each a word that takes
one float and leaves another, and the diameter and resistance of American
wire gauges. It takes 748 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `C>F` `F>C` | F: r -- r' | Celsius and Fahrenheit |
| `C>K` `K>C` | F: r -- r' | Celsius and kelvin |
| `IN>MM` `MM>IN` | F: r -- r' | inches and millimetres |
| `FT>M` `M>FT` | F: r -- r' | feet and metres |
| `MI>KM` `KM>MI` | F: r -- r' | miles and kilometres |
| `NMI>KM` `KM>NMI` | F: r -- r' | nautical miles and kilometres |
| `LB>KG` `KG>LB` | F: r -- r' | pounds and kilograms |
| `OZ>G` `G>OZ` | F: r -- r' | ounces and grams |
| `GAL>L` `L>GAL` | F: r -- r' | US gallons and litres |
| `PSI>KPA` `KPA>PSI` | F: r -- r' | pounds per square inch and kilopascals |
| `HP>KW` `KW>HP` | F: r -- r' | horsepower and kilowatts |
| `AWG` | n -- ; F: -- mm | the diameter of gauge n (0 is 1/0, -1 is 2/0) |
| `AWG-OHM` | n -- ; F: -- ohms/km | the resistance of copper wire of gauge n |

### Try it

```session fresh
INCLUDE 100.UNITS
100E C>F F.  -40E F>C F.  20E C>K F. → 212. -40. 293.15
1E MI>KM F.  10E FT>M F.  14.7E PSI>KPA F. → 1.609344 3.048 101.3529322
12 AWG F.  12 AWG-OHM F.          → 2.052525388 5.210693102
```

### How it works

Most conversions are a multiplication or a division by an exact factor:
the inch is 25.4 mm by definition, the pound 0.45359237 kg, the US gallon
3.785411784 litres. Temperatures need an offset as well.

The wire gauge is a geometric series: gauge 36 is 0.005 inch
(0.127 mm), and the diameter grows by a factor of 92 every 39 gauges, so
d = 0.127 × 92^(36-n)/39^ mm. The resistance per kilometre is the
resistivity of annealed copper, 17.241 Ω mm^2^/km, divided by the cross
section πd^2^/4.

### Listing

<!--EXAMPLE:UNITS-->
