# Mathematics {#mathematics}

## FORMULA: algebraic notation {#lib-formula}

Forth writes arithmetic backwards, operands first, which suits the
machine and the stack but not a formula copied from a book. `FORMULA`
takes formulas in the notation BASIC uses and turns them into the float
stack operations they stand for. `F( ... )` works at the keyboard, where
it works the formula out, and inside a definition, where it compiles the
formula into the word, so that it runs as fast as if written in Forth.
`CALC` works out the rest of the line and shows the result, which makes
the TI-74 a formula calculator; `EVAL` works out a formula held in a
string.

```session fresh
INCLUDE 100.FORMULA
0E FVALUE X  0E FVALUE Y  2E TO X
F( 3*X^2 - 2*X + 1 ) F.  → 9.
F( Y = SQR(X^2+1) ) Y F. → 2.236067977
: HYP ( F: a b -- c )  TO Y TO X  F( SQR(X*X+Y*Y) ) ;
3E 4E HYP F.             → 5.
CALC 1/(2*PI*SQR(10E-6*100E-12)) → 5032921.21
S" X^2-1" EVAL F.        → 8.
CALC ATAN2(1,1)*4        → 3.141592654
```

The pieces of a formula:

- **Numbers** as Forth74 takes floats, with or without a point or an
  exponent: `2`, `0.5`, `10E-6`.
- **Names** of FVALUEs, FCONSTANTs, locals, and any word that leaves a
  float, such as `PI`. `#name` runs a word that leaves an integer, such
  as `I` in a loop or a `VALUE`, and makes it a float.
- **Functions**, written `f(...)`, with the arguments separated by
  commas. The word `Ff` runs if there is one, so `SIN`, `COS`, `TAN`,
  `ASIN`, `ACOS`, `ATAN`, `ATAN2`, `LN`, `LOG`, `EXP`, `ABS`, `MAX`,
  `MIN`, `SINH`, `COSH` and the rest of Forth74's float functions work
  as BASIC spells them; `SQR`, `ATN`, `INT` and `SGN` are defined here.
  Otherwise the word `f` itself runs, with the arguments on the float
  stack, so a word of your own, such as `HYP` above, can be used as
  `HYP(3,4)`.
- **Operators**: `^` first, left to right, then `*` and `/`, then `+`
  and `-`, then the comparisons `=`, `<>`, `<`, `>`, `<=` and `>=`,
  which give -1 or 0, as BASIC's do. A minus sign in front applies to
  what follows, after `^`: `-2^2` is -4. Parentheses group as usual.
- **Assignment**: `NAME = formula` works the formula out and stores it
  into the FVALUE or local NAME.

Angles are in radians, as everywhere in Forth74. A formula it cannot
read stops with `Bad formula`, and `F(` without its `)` with `Missing )`.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `F(` | "formula )" -- ( F: -- r \| ) | works out the formula up to the `)` that closes it, or compiles it |
| `CALC` | "formula" -- | works out the rest of the line and shows the result |
| `EVAL` | c-addr u -- ( F: -- r \| ) | works out the formula in the string |
| `FSQR` `FATN` `FINT` `FSGN` | ( F: r -- r' ) | square root, arctangent, the integer below, the sign: BASIC's `SQR`, `ATN`, `INT` and `SGN` |

## POLY: polynomials {#lib-poly}

A polynomial of degree n is kept as n + 1 floats in memory, the highest
power first. `POLY` gives its value and `SLOPE` its derivative at x, by
Horner's rule; `QUADRATIC` and `CUBIC` give the roots of quadratics and
cubics from their coefficients, complex ones included.

```session fresh
INCLUDE 100.POLY
CREATE P 1E0 F, -6E0 F, 11E0 F, -6E0 F,
2.5E0 P 3 POLY F.  2.5E0 P 3 SLOPE F. → -0.375 -0.25
1E0 -3E0 2E0 QUADRATIC . F. F.       → -1 1. 2.
1E0 2E0 5E0 QUADRATIC . F. F.        → 0 2. -1.
1E0 -6E0 11E0 -6E0 CUBIC . F. F. F.  → 3 1. 2. 3.
1E0 0E0 0E0 -8E0 CUBIC . F. F. F.    → 1 1.732050808 -1. 2.
```

P is x³ - 6x² + 11x - 6. The second quadratic, x² + 2x + 5, has the
roots -1 ± 2i; the last cubic, x³ - 8, has the root 2 and the pair
-1 ± 1.732i.

A repeated root is given as often as it occurs, so that a cubic always
has three roots counted with their repeats: (x - 1)³ gives 3 and
1 1 1, and (x - 1)²(x - 2) gives 3 and 1 1 2. Floating point cannot
always tell a repeated root from two very close ones, or from a complex
pair very close to the real axis, so `CUBIC` takes roots closer than
about a millionth of their size as one repeated root. Roots further
apart are kept apart, and a pair is still a pair:

```session
1E0 -3E0 3E0 -1E0 CUBIC . F. F. F.               → 3 1. 1. 1.
1E0 -4E0 5E0 -2E0 CUBIC . F. F. F.               → 3 1. 1. 2.
1E0 -4.000001E0 5.000003E0 -2.000002E0 CUBIC . F. F. F. → 3 1. 1.000001 2.
1E0 -4E0 5.000001E0 -2.000002E0 CUBIC . F. F. F. → 1 0.001 1. 2.
```

The last is (x - 2)(x² - 2x + 1.000001), with the pair 1 ± 0.001i.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `POLY` | f-addr n -- ( F: x -- y ) | the value at x of the polynomial of degree n at f-addr |
| `SLOPE` | f-addr n -- ( F: x -- y' ) | its derivative at x |
| `QUADRATIC` | -- flag ( F: a b c -- x1 x2 \| re im ) | the roots of ax² + bx + c: two real roots and true, or the real and imaginary parts of a complex pair and false |
| `CUBIC` | -- n ( F: a b c d -- x1 x2 x3 \| x1 re im ) | the roots of ax³ + bx² + cx + d: three real roots and 3, or one real root and a complex pair and 1 |
| `F,` | ( F: r -- ) | lays a float into the dictionary, for coefficients |

## VECTOR: vectors in space {#lib-vector}

A vector here is three floats, x y z, on the float stack. `VECTOR` adds,
subtracts and scales them, and gives dot and cross products, lengths,
unit vectors and the angle between two, for mechanics, electromagnetism
and orbits.

```session fresh
INCLUDE 100.VECTOR
1E 0E 0E  0E 1E 0E  CROSS V.  → 0. 0. 1.
3E 4E 0E UNIT V.              → 0.6 0.8 0.
1E 2E 3E  4E 5E 6E  DOT F.    → 32.
1E 0E 0E 1E 1E 0E VANGLE F.   → 0.7853981634
```

| Word | Stack | Does |
|----------|----------------|--------------------|
| `V+` `V-` | ( F: a b -- a+b ), ( F: a b -- a-b ) | sum and difference |
| `V*` | ( F: a r -- ra ) | a scaled by r |
| `DOT` | ( F: a b -- r ) | the dot product |
| `CROSS` | ( F: a b -- a×b ) | the cross product |
| `VLEN` | ( F: a -- r ) | the length |
| `UNIT` | ( F: a -- u ) | the vector of length 1 in the same direction |
| `VANGLE` | ( F: a b -- radians ) | the angle between the two |
| `V.` | ( F: a -- ) | shows the three components |

## ODE: differential equations {#lib-ode}

`ODE` solves up to four differential equations at once by the classical
fourth-order Runge-Kutta method. Write a word ( F: x -- ) that reads the
present values with `i Y F@` and sets the derivatives with `i Y' F!`,
give it to `EQUATIONS` with the number of equations, set the starting
values, and `STEPS` goes on from x in steps of h. Exponential decay,
y' = -y/2 from y = 1, for one unit of x:

```session fresh
INCLUDE 100.ODE
: DECAY ( F: x -- ) FDROP 0 Y F@ -0.5E0 F* 0 Y' F! ;
' DECAY 1 EQUATIONS  1E0 0 Y F!  0E0 0.1E0 10 STEPS F.  0 Y F@ F. → 1. 0.6065306762
```

The exact answer is e^-0.5^ = 0.6065306597: ten steps already give seven
digits. A second-order equation becomes two of the first order. A
spring, y'' = -y, from y = 1 at rest, for half a cycle:

```session
: SPRING ( F: x -- ) FDROP 1 Y F@ 0 Y' F!  0 Y F@ FNEGATE 1 Y' F! ;
' SPRING 2 EQUATIONS 1E0 0 Y F! 0E0 1 Y F!
0E0 PI 100E0 F/ 100 STEPS F. 0 Y F@ F. 1 Y F@ F. → 3.141592654 -0.9999999993
                                                  → -2.549265204E-8
```

| Word | Stack | Does |
|----------|----------------|--------------------|
| `EQUATIONS` | xt n -- | the word that gives the derivatives, and how many equations (1--4) |
| `Y` | i -- f-addr | where the value of equation i is (0--3) |
| `Y'` | i -- f-addr | where its derivative goes |
| `STEPS` | n -- ( F: x h -- x' ) | n steps of h from x; leaves the x reached |
| `RK4` | ( F: x h -- x+h ) | one step |

## FIT: curves through points {#lib-fit}

`FIT` fits curves to measured points by least squares, as a calculator's
statistics mode does. Clear the sums with `FIT0`, give each point with
`FIT+`, and ask for a curve: each leaves its coefficients a and b and
the correlation coefficient r, nearer 1 the better the fit.

```session fresh
INCLUDE 100.FIT
FIT0  1E 3E FIT+  2E 5E FIT+  3E 7.1E FIT+  LINEAR F. F. F.
                         → 0.9999008674 2.05 0.9333333333
FIT0  1E 3E FIT+  2E 12E FIT+  3E 27E FIT+  POWER F. F. F.
                         → 1. 2. 3.
```

The first line is y = 0.933 + 2.05x, with r = 0.9999; the second finds
y = 3x² exactly.

The sums are kept relative to the first point (its logarithms, for the
curves that use them), so that points far from zero keep their small
differences: three readings a second apart at a time of 100000000
seconds still give the line exactly.

```session
FIT0 100000000E 1E FIT+ 100000001E 3E FIT+ 100000002E 5E FIT+ LINEAR F. F. F.
                         → 1. 2. -199999999.
```

| Word | Stack | Does |
|----------|----------------|--------------------|
| `FIT0` | -- | clears the sums |
| `FIT+` | ( F: x y -- ) | adds a point |
| `LINEAR` | ( F: -- a b r ) | y = a + bx |
| `EXPONENTIAL` | ( F: -- a b r ) | y = a e^bx^ (needs y > 0) |
| `POWER` | ( F: -- a b r ) | y = a x^b^ (needs x, y > 0) |
| `LOGARITHMIC` | ( F: -- a b r ) | y = a + b ln x (needs x > 0) |

## PROB: counting and chance {#lib-prob}

`PROB` has factorials, permutations and combinations, the gamma and
error functions, and the normal, binomial and Poisson distributions, to
about 15 digits.

```session fresh
INCLUDE 100.PROB
10 FACT F.   52 5 NCR F.   0.5E0 GAMMA F. → 3628800. 2598960. 1.772453851
1E0 ERF F.   1.96E0 NORMAL F. → 0.8427007929 0.9750021049
10 3 0.5E0 BINOMIAL F.    2 3E0 POISSON F. → 0.1171875 0.2240418077
```

| Word | Stack | Does |
|----------|----------------|--------------------|
| `FACT` | n -- ( F: -- n! ) | the factorial |
| `NPR` | n r -- ( F: -- p ) | permutations of r out of n |
| `NCR` | n r -- ( F: -- c ) | combinations of r out of n |
| `GAMMA` | ( F: x -- r ) | the gamma function, exact for whole numbers up to 85 |
| `ERF` `ERFC` | ( F: x -- r ) | the error function and its complement |
| `NORMAL` | ( F: x -- p ) | the standard normal distribution: the chance of a value below x |
| `NPDF` | ( F: x -- r ) | its density |
| `BINOMIAL` | n k -- ( F: p -- r ) | the chance of k successes in n tries of chance p |
| `POISSON` | k -- ( F: mean -- r ) | the chance of k events when mean are expected |

## CONST: physical constants {#lib-const}

`CONST` defines physical constants in SI units, from CODATA 2018, as
FCONSTANTs. The defining constants of the SI (the speed of light,
Planck's and Boltzmann's constants, the elementary charge and
Avogadro's number) are exact.

```session fresh
INCLUDE 100.CONST
C-LIGHT F.                    → 299792458.
H-PLANCK C-LIGHT F* Q-E F/ F. → 1.239841984E-6
R-EARTH F. GM-EARTH F.        → 6378137. 3.986004418E14
```

The second line is the wavelength, in metres, of a photon of one
electronvolt.

| Constant | Value of | Unit |
|----------|----------|------|
| `C-LIGHT` | the speed of light | m/s |
| `H-PLANCK`, `HBAR` | Planck's constant, h/2π | J s |
| `Q-E` | the elementary charge | C |
| `K-B` | Boltzmann's constant | J/K |
| `N-A` | Avogadro's constant | 1/mol |
| `R-GAS` | the molar gas constant | J/(mol K) |
| `G-GRAV` | the gravitational constant | m³/(kg s²) |
| `G-N` | standard gravity | m/s² |
| `EPS0`, `MU0` | the electric and magnetic constants | F/m, H/m |
| `Z0` | the impedance of free space | Ω |
| `M-E`, `M-P` | the masses of the electron and the proton | kg |
| `SIGMA-SB` | the Stefan-Boltzmann constant | W/(m² K^4^) |
| `ATM` | the standard atmosphere | Pa |
| `ZERO-C` | 0 °C | K |
| `AU`, `LY` | the astronomical unit, the light year | m |
| `R-EARTH`, `GM-EARTH` | the Earth's equatorial radius and gravitational parameter | m, m³/s² |
