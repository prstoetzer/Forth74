# Integer arithmetic

## Single numbers

`+ - *` work on cells, and the result wraps around if it does not fit:
there is no overflow error. Whether a cell is signed or unsigned depends
only on the words used to work with it: `.` shows it signed and `U.`
unsigned, `<` compares signed numbers and `U<` unsigned ones.

```session
32767 1 + .              → -32768
300 300 * .              → 24464
300 300 UM* D.           → 90000
-1 2 U< .                → 0
```

`UM*` and `M*` give the whole 32-bit product as a double, so they never
overflow.

## Division

`/` and `MOD` divide *symmetrically*: the quotient is rounded toward zero
and the remainder has the sign of the dividend, as in BASIC and C. `/MOD`
gives both. For floored division, where the quotient is rounded down and
the remainder takes the sign of the divisor, divide a double with
`FM/MOD`; `SM/REM` is its symmetric twin.

```session
-7 2 / .                 → -3
-7 2 MOD .               → -1
-7 2 /MOD . .            → -3 -1
-7. 2 FM/MOD . .         → -4 1
-7. 2 SM/REM . .         → -3 -1
7 0 /                    → Divide by zero
```

`UM/MOD` divides an unsigned double by a cell, and gives `Out of range` if
the quotient does not fit in a cell.

## Double numbers

Doubles are typed with a point at the end and shown with `D.`. The double
words add a `D` to the name: `D+ D- DNEGATE DABS D< D= D0=` and the rest.
`M+` adds a single number to a double, and `S>D` turns a single into a
double.

```session
1000000. 2345678. D+ D.  → 3345678
-5 S>D D.                → -5
100000. 7 M+ D.          → 100007
```

A double takes two cells on the stack, with the high cell on top, so the
two-cell stack words `2DUP 2DROP 2SWAP 2OVER` move doubles around, and
`2@ 2!` fetch and store them.

## Scaling and fixed-point arithmetic

`*/` multiplies two numbers and divides by a third, keeping the 32-bit
product in between, so nothing is lost even when the product is too big for
a cell. It is the usual Forth way to work with fractions without floating
point: multiply by the numerator and divide by the denominator.

```session
1000 355 113 */ .        → 3141
: PERCENT ( n % -- n' ) 100 */ ;
2500 15 PERCENT .        → 375
: C>F ( c -- f ) 9 5 */ 32 + ;
100 C>F .  -40 C>F .     → 212 -40
```

For results that need more than 16 bits, `M*/` does the same with a double:
it multiplies a double by a cell, divides by another, and keeps a 48-bit
product in between. `examples/DOPPLER` uses it to work out satellite
Doppler shifts in hertz at frequencies of hundreds of megahertz.

```session
14590. 7000 29979 M*/ D.              → 3406
```

That is the Doppler shift, in hertz, of a 145.9 MHz signal from a
satellite approaching at 7 km/s: the frequency in units of 10 kHz (14590.)
times the speed in metres per second, divided by the speed of light in
units of 10 km/s (29979). The divisor has to fit in a cell, which is why
the units are chosen this way.

Fixed-point arithmetic keeps numbers scaled by a power of ten: money in
cents, say, or a voltage in millivolts. Pictured number output
(section \ref{pictured-number-output}) puts the decimal point back when the
number is shown.

## Bits and logic

`AND OR XOR INVERT` work on all 16 bits. `LSHIFT` and `RSHIFT` shift by any
number of bits, bringing in zeros; `2*` and `2/` shift by one, and `2/`
keeps the sign so that it divides by two rounding down. `U2/` is the
unsigned shift.

```session
HEX
F0F0 0FF0 AND U.         → F0
F0F0 0FF0 XOR U.         → FF00
1 8 LSHIFT U.            → 100
8000 2/ .  8000 U2/ .    → -4000 4000
DECIMAL
```

## Comparisons and flags

Comparisons leave a *flag*: 0 for false and -1, all bits set, for true.
Because true has every bit set, flags combine with `AND`, `OR` and
`INVERT`, and `0=` turns a flag around. Any non-zero number counts as true
for `IF`, `WHILE` and `UNTIL`.

```session
3 4 < .                  → -1
3 4 > .                  → 0
5 0= .  0 0= .           → 0 -1
5 1 10 WITHIN .          → -1
10 1 10 WITHIN .         → 0
```

`WITHIN ( n lo hi -- flag )` is true when n is at least lo and less than
hi. It works the same for signed and unsigned numbers.
