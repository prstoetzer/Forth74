# Bigger numbers

## Double numbers

When 16 bits are not enough, Forth uses *double numbers*: two cells, 32
bits, holding numbers up to two thousand million. A double is typed with a
point at the end and shown with `D.`. The double words have a `D` in their
names.

```session fresh
100000. D.               → 100000
100000. 250000. D+ D.    → 350000
1000 1000 M* D.          → 1000000
```

`M*` multiplies two ordinary numbers and gives the whole product as a
double, so it never overflows.

## Fractions without decimals

Most Forth programs manage without decimals by scaling: working in cents
instead of dollars, or tenths of a degree instead of degrees. The key word
is `*/` ("star-slash"). It multiplies by one number and divides by
another, and in between it keeps the 32-bit product, so nothing is lost:

```session
: PERCENT ( n % -- part )  100 */ ;
250 8 PERCENT .          → 20
: KM ( miles -- km )  1609 1000 */ ;
26 KM .                  → 41
```

A fraction such as 355/113 makes a good approximation of pi, so `*/` can
even work out a circumference:

```session
: CIRCUMFERENCE ( diameter -- c )  355 113 */ ;
100 CIRCUMFERENCE .      → 314
```

With money in cents, pictured number output puts the decimal point back
when the amount is shown:

```session
: .$ ( cents -- )  0 <# # # [CHAR] . HOLD #S [CHAR] $ HOLD #> TYPE ;
1999 .$                  → $19.99
1999 3 * .$              → $59.97
```

## When even 32 bits overflow

`*/` keeps a 32-bit product, so its result must fit in 16 bits. For a
double number, `M*/` multiplies by one ordinary number and divides by
another, keeping a 48-bit product in between. The Doppler shift of a
satellite signal needs it: the frequency, in units of 10 kHz, times the
speed in metres per second, divided by the speed of light in units of 10
km/s.

```session
: DOPPLER ( d-f10khz m/s -- d-hz )  29979 M*/ ;
43215. 7000 DOPPLER D.   → 10090
```

That is about 10 kHz of shift on a 432.15 MHz signal from a satellite
approaching at 7 km/s.

```{=latex}
\begin{tipbox}
```
1. Define `MI>KM ( miles -- km )` to round to the nearest kilometre rather
   than down. (Hint: add half the divisor before dividing.)
2. 98.6 °F is held as 986, in tenths of a degree. Turn it into tenths of a
   degree Celsius with `*/`.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `D. D+ M*` | double numbers |
| `*/ M*/` | scaling |
