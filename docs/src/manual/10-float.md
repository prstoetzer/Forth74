# Floating point

## Decimal floats

Forth74's floating-point numbers are decimal, like the TI-74's BASIC. Each
has 16 significant digits and an exponent, and they run from 1E-128 to
9.999999999999999E126. A result smaller than 1E-128 becomes 0, and a larger
one than the range gives `Float out of range`. There is no -0, infinity or
NaN.

Because the digits are decimal, numbers such as 0.1 are held exactly and
show as they were typed. Binary floating point, as in most computers,
cannot hold 0.1, and there 0.1 + 0.2 is not quite 0.3. In Forth74 it is:

```session
0.1E0 0.2E0 F+ F.             → 0.3
0.1E0 0.2E0 F+ 0.3E0 F= .     → -1
```

## Entering floats and the float stack

With `BASE` decimal, a number containing an `E` is a float: `1E0`, `1.5E3`,
`-2.5e-3`, `6E` (the exponent's digits may be left out). Floats go on the
float stack, which holds 16 of them, and the float words, whose names mostly
begin with `F`, work on it: `FDUP FDROP FSWAP FOVER FROT FPICK FDEPTH`.
`F.S` shows it.

```session
1E0 2E0 3E0 F.S          → <3> 1. 2. 3.
FSWAP F.S                → <3> 1. 3. 2.
FDROP FDROP FDROP FDEPTH .   → 0
```

## Arithmetic

`F+ F- F* F/` and `FSQRT` are *correctly rounded*: the result is the
16-digit number nearest the exact answer, with ties going to the even
digit. `FNEGATE FABS FMAX FMIN` do what their names say. Dividing by zero
gives `Float divide by 0`.

```session
1E0 3E0 F/ F.            → 0.3333333333
2E0 FSQRT F.             → 1.414213562
1.5E0 FNEGATE FABS F.    → 1.5
1E0 0E0 F/               → Float divide by 0
```

## Showing floats

`F.` shows a float in plain form; `FS.` in scientific form, with one digit
before the point; and `FE.` in engineering form, with an exponent that is a
multiple of three. Trailing zeros are left off. `F.` shows numbers from
0.0001 up to `PRECISION` digits before the point in plain form, and
switches to the scientific form outside that range.

```session
1.5E3 F.                 → 1500.
PI FS.                   → 3.141592654E0
6.6743E-11 FE.           → 66.743E-12
123456789012E0 F.        → 1.23456789E11
0.00001234E0 F.          → 1.234E-5
```

`PRECISION` is the number of significant digits shown, 10 at first and 16
at most; `SET-PRECISION` changes it, and the setting is kept with the
dictionary. Calculations always use all 16 digits, whatever `PRECISION` is.

```session
16 SET-PRECISION
1E0 3E0 F/ F.            → 0.3333333333333333
2E0 0.5E0 F** F.         → 1.414213562373095
10 SET-PRECISION
```

To show a fixed number of decimals, scale, round and use pictured number
output:

```session
: F.N ( n -- ) ( F: r -- )  >R 10E0 R@ S>F F** F* FROUND F>D
  TUCK DABS <# R> 0 ?DO # LOOP [CHAR] . HOLD #S ROT SIGN #> TYPE SPACE ;
PI 2 F.N  -2.5E0 3 F.N        → 3.14 -2.500
```

`REPRESENT` gives the digits of a float and its exponent, for output in
other forms.

## Conversions

`S>F` and `D>F` turn integers into floats, and `F>S` and `F>D` turn floats
into integers, rounding toward zero (`Out of range` if the number does not
fit). `FLOOR` rounds down, `FROUND` to the nearest whole number (halves to
the even one) and `FTRUNC` toward zero; all three leave a float. `>FLOAT`
converts a string, which is how a program reads a float typed by the user.

```session
7 S>F 2E0 F/ F.          → 3.5
3.7E0 F>S .  -3.7E0 F>S .    → 3 -3
-3.7E0 FLOOR F.          → -4.
2.5E0 FROUND F.  3.5E0 FROUND F.   → 2. 4.
S" 2.5" >FLOAT . F.      → -1 2.5
S" 1.5e3" >FLOAT . F.    → -1 1500.
```

`>FLOAT` follows the standard's rules, which are looser than the
interpreter's: it accepts `2.5` with no exponent, a `D` instead of `E`, and
a string of spaces as zero.

## Comparisons

`F0= F0< F0>` test a float against zero and `F= F< F>` compare two, leaving
a flag on the data stack. Results of calculations are often a unit or so
away in the 16th digit from the exact value, so comparing them for exact
equality can mislead; `F~` compares with a tolerance. With a positive third
number it tests the difference, with a negative one the relative
difference, and with zero exact equality.

```session
1E0 3E0 F/ 3E0 F*  1E0 F= .            → 0
1E0 3E0 F/ 3E0 F*  1E0 -1E-15 F~ .     → -1
```

## Functions

All the functions of the Forth-2012 Floating-Point word set are here:
`FSIN FCOS FTAN FSINCOS FASIN FACOS FATAN FATAN2`, `FSINH FCOSH FTANH
FASINH FACOSH FATANH`, `FEXP FEXPM1 FALOG FLN FLOG FLNP1` and `F**`. Angles
are in radians; `PI 180E0 F/ F*` turns degrees into radians. An argument
outside a function's domain, such as the square root or logarithm of a
negative number, gives `Bad float argument`.

```session
: DEG ( F: degrees -- radians )  PI F* 180E0 F/ ;
30E0 DEG FSIN F.         → 0.5
45E0 DEG FTAN F.         → 1.
2E0 FLN F.               → 0.6931471806
1000E0 FLOG F.           → 3.
1E0 FEXP F.              → 2.718281828
1E0 1E0 FATAN2 F.        → 0.7853981634
-1E0 FSQRT               → Bad float argument
```

The functions are accurate to a few units in the 16th digit, so at the
default `PRECISION` of 10 digits the results are exact as shown. Large
arguments to the trigonometric functions are reduced exactly, so
`1E100 FSIN` is as accurate as `1E0 FSIN`. Appendix
\ref{performance-and-accuracy} gives measured errors and timings: `F+`
takes about 1.3 ms, `F*` 8 ms, `F/` 13.5 ms and a sine about 0.11 s.

`F** ( F: x y -- x^y )` raises x to the power y. A whole power up to 1024
is worked out by multiplying, and a negative x is allowed only with a whole
y.

```session
2E0 10E0 F** F.          → 1024.
-2E0 3E0 F** F.          → -8.
2E0 0.5E0 F** F.         → 1.414213562
```

## Floats in memory

A float takes 10 bytes in memory: `FLOATS` gives the size of a number of
floats, and `FLOAT+` steps to the next. `F@` and `F!` fetch and store.
`FVARIABLE`, `FCONSTANT` and `FVALUE` make named floats, and `FFIELD:` a
float field in a structure.

```session
FVARIABLE TOTAL  0E0 TOTAL F!
2.5E0 TOTAL F@ F+ TOTAL F!
TOTAL F@ F.              → 2.5
9.80665E0 FCONSTANT G0
G0 2E0 F* F.             → 19.6133
1E0 FVALUE GAIN  3E0 TO GAIN  GAIN F.   → 3.
CREATE READINGS 5 FLOATS ALLOT
1.25E0 READINGS 2 FLOATS + F!
READINGS 2 FLOATS + F@ F.  → 1.25
```

`FLITERAL` compiles a float from the float stack into a definition, which
works a constant out once, while compiling:

```session
: >RAD ( F: deg -- rad )  [ PI 180E0 F/ ] FLITERAL F* ;
90E0 >RAD F.             → 1.570796327
```
