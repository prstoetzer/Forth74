# Mathematics {#mathematics}

Six programs that compute: number theory on 32-bit numbers, roots and
integrals of any function, the calendar, the digits of π and e, exact
fractions, and cellular automata.

## PRIMES: number theory {#ex-primes}

Primality, factoring, the greatest common divisor and the least common
multiple. `PRIME?` and `FACTOR` work on unsigned double numbers, up to
4 294 967 295, so they are typed with a period. It takes 577 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `NUM` | -- addr | the double number being worked on |
| `UD/MOD` | ud u -- urem udquot | divides a double by a single |
| `DIVIDES?` | u -- flag | does u divide `NUM`? |
| `/NUM` | u -- | divides `NUM` by u |
| `TRY` | u -- | divides out u as often as it goes, showing it each time |
| `DONE?` | u -- flag | is u squared past `NUM` (or u past 65531)? |
| `NEXT6` | u -- u' | u + 6, stopping at 65535 |
| `FACTOR` | ud -- | shows the prime factors of ud |
| `PRIME?` | ud -- flag | is ud prime? |
| `GCD` | u1 u2 -- u | greatest common divisor |
| `LCM` | u1 u2 -- ud | least common multiple, a double |
| `PRIMES` | u -- | shows the primes below u |

### Try it

```session fresh
INCLUDE 100.PRIMES
999983. PRIME? .    → -1
2147483646. FACTOR  → 2 3 3 7 11 31 151 331
4294967295. FACTOR  → 3 5 17 257 65537
1071 462 GCD .      → 21
1071 462 LCM UD.    → 23562
50 PRIMES           → 2 3 5 7 11 13 17 19 23 29 31
                    → 37 41 43 47
```

999983 is the largest prime below a million; 2 147 483 646 is 2^31^ - 2;
and 4 294 967 295, 2^32^ - 1, is the product of the five known Fermat
primes. `PRIME?` on a prime near 4 294 967 295 has to try every
candidate up to 65 535, and takes about two minutes.

### How it works

Trial division: a number is prime if nothing up to its square root
divides it. After 2 and 3, every prime is one more or one less than a
multiple of 6, so the candidates go 5, 7, 11, 13, 17, 19 ... in pairs
k and k + 2, stepping by 6. `DONE?` stops when the candidate's square
passes the number, using `UM*` for the 32-bit square and `DU<` to compare.

Dividing a double by a single takes two steps, as `UM/MOD` divides a
double by a single but leaves only a single quotient: `UD/MOD` divides
the high half first and then the remainder with the low half, the way
long division goes. `TRY` divides out each factor as many times as it
goes, showing it each time; whatever is left at the end, if more than 1,
is a prime factor too. The 65531 test in `DONE?` and `NEXT6` keep the
candidate from wrapping round past 65535.

`GCD` is Euclid's algorithm with `UM/MOD`, so that it works on unsigned
numbers, and `LCM` is u1 × u2 / GCD, kept as a double since it can pass
65535.

### Listing

<!--EXAMPLE:PRIMES-->

## NUMERIC: roots, integrals and derivatives {#ex-numeric}

Numerical methods for any function of one float: Newton's method and
bisection for roots, Simpson's rule for integrals, and the derivative.
The function is passed by its execution token, so `NUMERIC` works with
words of your own as well as with `FSIN` or `FEXP`. It takes 643 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `'F` | -- xt | the function being worked on (a value) |
| `FN` | F: x -- y | calls it |
| `H` | -- addr | the step for the derivative |
| `DERIV` | F: x -- dy/dx | the derivative of `'F` at x |
| `D/DX` | xt -- ; F: x -- dy/dx | the derivative of xt's function at x |
| `NEWTON` | xt -- ; F: x0 -- x | a root by Newton's method, from x0 |
| `BISECT` | xt -- ; F: a b -- x | a root between a and b |
| `SIMPSON` | xt n -- ; F: a b -- integral | the integral from a to b, n intervals |
| `DX` `BA` `BB` `SA` `SH` | -- addr | float variables used by the above |

### Try it

`WALLIS` is the cubic x^3^ - 2x - 5, whose root Wallis found in 1685 to
show off Newton's method:

```session fresh
INCLUDE 100.NUMERIC
: WALLIS ( F: x -- y )  FDUP FDUP FDUP F* F* FSWAP 2E F* F- 5E F- ;
' WALLIS 2E NEWTON F.             → 2.094551482
' WALLIS 2E 3E BISECT F.          → 2.094551482
' FSIN 0E PI 20 SIMPSON F.        → 2.000006784
' FEXP 1E D/DX F.                 → 2.718281828
```

The integral of sin x from 0 to π is exactly 2; Simpson's rule with 20
intervals is out by 7 parts in a million. The derivative of e^x^ at 1 is
e.

### How it works

A function's execution token goes into the value `'F` with `TO`, and
`FN` runs it with `EXECUTE`. Each method then calls `FN` as often as it
needs.

`DERIV` takes the central difference (f(x + h) - f(x - h))/2h, with h a
millionth of x (or of 1, when x is small), which balances the error of
the formula against the rounding of the floats. `NEWTON` repeats
x := x - f(x)/f'(x) up to 30 times, and stops when the step is less than
10^-13^ of x. `BISECT` halves the interval 60 times, keeping the half in
which f changes sign; it needs an a and b on either side of the root, and
gets there more slowly but surely. `SIMPSON` adds up the function at the
ends, 4 times at the odd points and 2 times at the even ones inside, and
multiplies by h/3; it makes n even first, as the rule needs.

### Listing

<!--EXAMPLE:NUMERIC-->

## CALENDAR: dates {#ex-calendar}

Dates in the Gregorian calendar, given as year, month and day: the day of
the week, the Julian day number, the days between two dates, the day of
the year, adding days to a date, leap years and Easter. It takes 1039
bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `UD/MOD` | ud u -- urem udquot | divides a double by a single |
| `JDN` | y m d -- d | the Julian day number, a double |
| `>DATE` | d -- y m d | a Julian day number back to a date |
| `DOW` | y m d -- 0..6 | the day of the week, 0 for Sunday |
| `.DAY` | n -- | the name of day n |
| `DAYS` | y1 m1 d1 y2 m2 d2 -- n | days from the second date to the first |
| `DOY` | y m d -- n | the day of the year, 1 for 1 January |
| `DATE+` | y m d n -- y m d | the date n days on |
| `LEAP?` | y -- flag | is y a leap year? |
| `.2` | n -- | shows n with two digits |
| `.DATE` | y m d -- | shows a date as yyyy-mm-dd |
| `EASTER` | y -- y m d | the date of Easter Sunday |

### Try it

```session fresh
INCLUDE 100.CALENDAR
2026 12 12 DOW .DAY         → Saturday
2026 12 12 JDN D.           → 2461387
2027 1 1 2026 12 12 DAYS .  → 20
2026 12 12 DOY .            → 346
2026 12 12 100 DATE+ .DATE  → 2027-03-22
2024 12 31 1 DATE+ .DATE    → 2025-01-01
2027 EASTER .DATE           → 2027-03-28
2028 LEAP? .  1900 LEAP? .  → -1 0
```

### How it works

Everything goes through the Julian day number, the count of days since
1 January 4713 BC that astronomers use: two dates are subtracted by
subtracting their numbers, and a date is moved on by adding days and
converting back. `JDN` is the integer formula of Fliegel and Van
Flandern. It counts the year from March, so that February, with its leap
day, comes last: with a = (14 - m)/12, y' = y + 4800 - a and
m' = m + 12a - 3, the number is

d + (153m' + 2)/5 + 365y' + y'/4 - y'/100 + y'/400 - 32045,

all divisions dropping the remainder. The number passes 65535, so `JDN`
builds it as a double with `UM*` and `M+`. The locals `y m d` take the
three arguments, and `a yy mm` (after the bar) hold the steps.

`>DATE` goes back the other way with the algorithm of Richards, which
needs numbers too big for a single cell in its middle steps, so it uses
floats and `FLOOR` there. `DOW` is (JDN + 1) mod 7. `EASTER` is the
"anonymous Gregorian" algorithm, made of nothing but integer divisions:
the golden number, the century corrections, the epact, and the Sunday
after.

### Listing

<!--EXAMPLE:CALENDAR-->

## SPIGOT: the digits of π and e {#ex-spigot}

The digits of π and of e, one at a time, from the spigot algorithm of
Rabinowitz and Wagon. It uses nothing but small whole numbers, so the
digits are exact however many are wanted, up to 100 of π and 300 of e.
It takes 1291 bytes, most of them the array. 20 digits of π take about 5
seconds, 50 about half a minute.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `A` | -- addr | the digit array, 340 cells |
| `A[]` | i -- addr | element i |
| `LEN` | -- n | the array's length for this run (a value) |
| `NINES` `PRED` `FIRST` | -- addr | the digits held back |
| `DIGIT` | n -- | shows a digit |
| `RELEASE` | q -- | takes a new digit, holding back 9s until a carry is known |
| `PI-DIGITS` | n -- | shows n digits of π |
| `E-DIGITS` | n -- | shows n digits of e |

### Try it

```session fresh
INCLUDE 100.SPIGOT
20 PI-DIGITS        → 31415926535897932384
20 E-DIGITS         → 27182818284590452353
```

### How it works

π can be written in a mixed radix in which every digit is 2:

π = 2 + 1/3 (2 + 2/5 (2 + 3/7 (2 + ...))).

Multiplying such a number by 10 and normalising it, carrying from right
to left, pushes the next decimal digit out at the left. `PI-DIGITS` keeps
the mixed-radix digits in `A`, about 10n/3 of them for n decimal digits.
For each output digit it works from the right: it multiplies each element
by 10 and adds the carry, divides by the position's base 2i - 1, keeps
the remainder in place, and carries the quotient, times the next
position's numerator, on to the left. What comes out at the left is
the next digit, 0 to 10.

The catch is that a digit can still change, by a later carry, when it is
a 9: 0.199 + 0.001 is 0.200. `RELEASE` therefore holds back the last
digit and any run of 9s after it. A new digit below 9 releases them as
they are; a 10 means a carry, so the held digit goes out one higher and
the 9s as 0s.

e is simpler: e = 2 + 1/2 (1 + 1/3 (1 + 1/4 (1 + ...))), all ones in
the radix 2, 3, 4 .... Here every digit stays below its base, so what
follows the point is always less than one, and a digit once shown is
never changed by a later carry.

### Listing

<!--EXAMPLE:SPIGOT-->

## FRACTION: exact fractions {#ex-fraction}

Arithmetic on fractions kept as two numbers, numerator and denominator,
always in lowest terms; and the best fraction for a float, by continued
fractions, which finds 355/113 for π. Numerators and denominators must
stay within -32768 to 32767. It takes 500 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `GCD` | a b -- g | greatest common divisor, of the magnitudes |
| `QNORM` | n d -- n' d' | lowest terms, the sign on the numerator |
| `Q+` `Q-` | a b c d -- n d | sum and difference of a/b and c/d |
| `Q*` `Q/` | a b c d -- n d | product and quotient |
| `Q.` | n d -- | shows n/d, or n if d is 1 |
| `Q>F` | n d -- ; F: -- r | the fraction as a float |
| `>Q` | max -- n d ; F: x -- | the closest fraction to x with denominator up to max |

### Try it

```session fresh
INCLUDE 100.FRACTION
1 3 1 6 Q+ Q.         → 1/2
2 3 3 4 Q* Q.         → 1/2
3 4 5 6 Q- Q.         → -1/12
6 3 Q.                → 2
PI 1000 >Q Q.         → 355/113
2E FSQRT 100 >Q Q.    → 99/70
-0.75E 100 >Q Q.      → -3/4
7 16 Q>F F.           → 0.4375
```

### How it works

Each operation works out the result directly and calls `QNORM`, which
moves a minus sign from the denominator to the numerator and divides both
by their greatest common divisor. `Q+` uses locals, as a/b + c/d =
(ad + cb)/bd needs each of the four several times; `Q*` manages with the
stack, and `Q/` is `Q*` with the second fraction turned over by `SWAP`.

`>Q` expands x as a continued fraction, x = a~0~ + 1/(a~1~ + 1/(a~2~ +
...)): it takes the whole part, subtracts it, and turns the rest over,
again and again. The convergents h/k, the fractions the expansion gives
when cut short, are the best approximations there are for their size,
and follow h~n~ = a~n~ h~n-1~ + h~n-2~ (and the same for k). `>Q` works
them out as doubles with `M*` and `M+`, and stops just before a
denominator would pass max, a numerator would pass 32767, or when the
rest becomes too small to matter. π's convergents are 3, 22/7, 333/106
and 355/113; the next, 103993/33102, is past the limit.

### Listing

<!--EXAMPLE:FRACTION-->

## AUTOMATA: cellular automata {#ex-automata}

One-dimensional cellular automata, a row of 31 cells across the display,
each generation a new line. Each cell's next state depends on itself and
its two neighbours, by one of Wolfram's 256 rules; the row wraps round at
the ends. Rule 90 grows Sierpinski's triangle from a single cell; rule
30 is chaotic, rule 110 grows structures, and rule 184 is a model of
traffic. It takes 457 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `W` | -- 31 | the number of cells |
| `ROW1` `ROW2` | -- addr | this generation and the next |
| `RULE` | -- addr | the rule number |
| `SHOW` | -- | shows a generation, `*` for a live cell |
| `CELL@` | i -- 0or1 | cell i, wrapping round |
| `STEP` | -- | works out the next generation |
| `GENERATIONS` | n -- | shows and steps n times |
| `RUN` | rule n -- | n generations from a single live cell |
| `SEED` `RANDOM` | -- addr ; n -- 0..n-1 | a random number generator |
| `RANDOM-RUN` | rule n -- | n generations from a random row |

### Try it

```session fresh
INCLUDE 100.AUTOMATA
90 6 RUN              →                *
                      →               * *
                      →              *   *
                      →             * * * *
                      →            *       *
                      →           * *     * *
30 4 RUN              →                *
                      →               ***
                      →              **  *
                      →             ** ****
```

### How it works

The three cells left, centre and right make a number from 0 to 7,
4 × left + 2 × centre + right, and the next state is that bit of the rule
number: `RULE @ SWAP RSHIFT 1 AND`. Rule 90 is 01011010 in binary, so a
cell is alive next time when exactly one of its neighbours is alive now.
`CELL@` wraps round by adding `W` before taking the remainder, so that
cell -1 is cell 30. `STEP` builds the new row in `ROW2` and copies it
back with `MOVE`.

### Listing

<!--EXAMPLE:AUTOMATA-->
