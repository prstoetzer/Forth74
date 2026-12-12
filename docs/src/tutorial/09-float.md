# Floating point

## Numbers with decimals

A number written with an `E` is a *floating-point* number: `1.5E0`,
`2.54E0`, `6.02E23`, `1E-3`. The `E` and the power of ten after it are what
make it a float, even when the power is 0. Floats have a stack of their
own, and their own words, whose names begin with `F`: `F+ F- F* F/`, and
`F.` to show one.

```session fresh
1.5E0 2.5E0 F+ F.        → 4.
2E0 FSQRT F.             → 1.414213562
1E0 3E0 F/ F.            → 0.3333333333
```

The point after the 4 shows it is a float. Floats on the TI-74 are
decimal, like its BASIC, with 16 significant digits, so 0.1 and 0.2 add up
to exactly 0.3. `F.` shows 10 digits unless told otherwise.

Because the float stack is separate, integers and floats do not get in
each other's way. `F.S` shows the float stack, and `S>F` and `F>S` move
numbers between the two stacks:

```session
1E0 2E0 F.S              → <2> 1. 2.
F+ 3 S>F F* F.           → 9.
2.75E0 F>S .             → 2
```

`F>S` drops the fraction. `FROUND` rounds to the nearest whole number
first, if that is wanted.

## Float words

Defining words that work on floats is the same as for integers. The stack
comment says `F:` for the float stack:

```session
: AREA ( F: radius -- area )  FDUP F* PI F* ;
2E0 AREA F.              → 12.56637061
```

`PI` puts pi on the float stack, and `FDUP` is the float `DUP`. There are
float versions of the other stack words too: `FDROP FSWAP FOVER FROT`.

## Functions

All the usual functions are there: `FSIN FCOS FTAN FASIN FACOS FATAN`,
`FEXP FLN FLOG FALOG`, `FSQRT`, `F**` (a power) and more. Angles are in
radians, so a word to turn degrees into radians is handy:

```session
: DEG ( F: degrees -- radians )  PI F* 180E0 F/ ;
30E0 DEG FSIN F.         → 0.5
45E0 DEG FTAN F.         → 1.
2E0 10E0 F** F.          → 1024.
1000E0 FLOG F.           → 3.
```

## Float variables and values

`FVARIABLE` makes a float variable, used with `F@` and `F!`, and `FVALUE`
makes a float value, changed with `TO`.

Here is a word that solves a quadratic equation ax² + bx + c = 0, keeping
a, b and c in float values so that the formula reads clearly:

```session
0E0 FVALUE A  0E0 FVALUE B  0E0 FVALUE C
: ROOTS ( F: a b c -- )  TO C TO B TO A
  B FDUP F* 4E0 A F* C F* F- FSQRT
  FDUP B FNEGATE F+ 2E0 A F* F/ F.
  B FNEGATE FSWAP F- 2E0 A F* F/ F. ;
1E0 -3E0 2E0 ROOTS       → 2. 1.
2E0 -2E0 -12E0 ROOTS     → 3. -2.
```

`FNEGATE` changes the sign of a float.

## How many digits

`F.` shows up to 10 significant digits. `SET-PRECISION` changes this, up to
16, and the calculation always uses all 16 whatever is shown:

```session
4 SET-PRECISION  PI F.   → 3.142
16 SET-PRECISION PI F.   → 3.141592653589793
10 SET-PRECISION
```

`FS.` shows a float in scientific form, and `FE.` in engineering form,
with the power of ten a multiple of three:

```session
0.000047E0 FS.           → 4.7E-5
0.000047E0 FE.           → 47.E-6
```

```{=latex}
\begin{tipbox}
```
1. The volume of a sphere is 4/3 × pi × r³. Work it out for r = 3.
2. What does 1000 grow to in 10 years at 5% interest a year? (1000 ×
   1.05^10^; use `F**`.)
3. Define `HYPOT ( F: a b -- c )`, the hypotenuse of a right triangle with
   sides a and b, and try it on 3 and 4.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `F+ F- F* F/ FNEGATE FSQRT` | float arithmetic |
| `F. FS. FE. F.S SET-PRECISION` | show floats |
| `FDUP FDROP FSWAP FOVER FROT` | the float stack |
| `S>F F>S FROUND` | between integers and floats |
| `PI FSIN FCOS FTAN FLOG FLN FEXP F**` | functions |
| `FVARIABLE F@ F! FVALUE` | named floats |
