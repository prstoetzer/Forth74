# A project: an antenna calculator

This lesson puts the earlier ones together in a small program of the kind
the TI-74 suits well: a calculator for wire antennas that a radio amateur
might take into the field. It is built the Forth way, a word at a time,
each word tried before the next is written.

## Step 1: the wavelength

A radio wave's length in metres is 299.792458 divided by its frequency in
megahertz. Frequencies have decimals, so the program uses floats:

```session fresh
: WAVE ( F: mhz -- metres )  299.792458E0 FSWAP F/ ;
145.9E0 WAVE F.          → 2.054780384
14.2E0 WAVE F.           → 21.11214493
```

`FSWAP` puts the frequency second, so that `F/` divides 299.79... by it.

## Step 2: showing a length

Ten digits are more than an antenna needs. This word shows a float with a
given number of decimals: it multiplies by a power of ten, rounds, and
puts the decimal point back with pictured number output.

```session
: F.N ( n -- ) ( F: r -- )  >R 10E0 R@ S>F F** F* FROUND F>D
  TUCK DABS <# R> 0 ?DO # LOOP [CHAR] . HOLD #S ROT SIGN #> TYPE SPACE ;
PI 2 F.N                 → 3.14
14.2E0 WAVE 1 F.N        → 21.1
```

A length is wanted in metres and in feet, so one more word shows both
(there are 3.28084 feet in a metre):

```session
: .M ( F: metres -- )  FDUP 2 F.N ." m "  3.28084E0 F* 1 F.N ." ft" ;
14.2E0 WAVE .M           → 21.11 m 69.3 ft
```

## Step 3: the antennas

A half-wave dipole is cut a little shorter than half a wavelength, about
0.475 of one, because of the effect of its ends; a quarter-wave vertical is
half that.

```session
: DIPOLE ( F: mhz -- )  WAVE 0.475E0 F* .M ;
: VERTICAL ( F: mhz -- )  WAVE 0.2375E0 F* .M ;
: LAMBDA ( F: mhz -- )  WAVE .M ;
14.2E0 DIPOLE            → 10.03 m 32.9 ft
7.1E0 VERTICAL           → 10.03 m 32.9 ft
```

These words already make a useful tool: type a frequency and the word.

## Step 4: a menu

To make the calculator easy to use, a menu asks which antenna is wanted
and then the frequency. `ASK` reads the frequency with `ACCEPT` and turns
it into a float with `>FLOAT`, which gives a true flag if the text was a
number. `MENU` goes round until Q is pressed.

```session
: ASK ( F: -- mhz )
  CR ." MHz? " PAD 20 ACCEPT PAD SWAP >FLOAT 0= ABORT" not a number" ;
: MENU  BEGIN  CR ." Dipole Vertical Lambda Quit?" KEY 32 OR CASE
  [CHAR] d OF ASK DIPOLE ENDOF  [CHAR] v OF ASK VERTICAL ENDOF
  [CHAR] l OF ASK LAMBDA ENDOF  [CHAR] q OF EXIT ENDOF
  ENDCASE AGAIN ;
MENU  «d» «14.2↵» «q»     → Dipole Vertical Lambda Quit?
                         → MHz?
                         → 10.03 m 32.9 ft
                         → Dipole Vertical Lambda Quit?
```

The prompt `MHz?` stays until the first key of the answer, which clears it
and starts the TI-74's line editor. `KEY 32 OR` makes a capital letter
small, so D and d both choose the dipole. `[CHAR] q OF EXIT ENDOF` leaves
`MENU`, and with it the loop.

## Step 5: into a file

Once the words work, they go into a file, written on a computer, so that
the calculator can be loaded in a moment whenever it is wanted. Here is the
whole program, as `ANTCALC` on the drive:

<!--FILE:100.ANTCALC-->

```session fresh
INCLUDE 100.ANTCALC
MENU  «v» «28.4↵» «q»     → Dipole Vertical Lambda Quit?
                         → MHz?
                         → 2.51 m 8.2 ft
                         → Dipole Vertical Lambda Quit?
```

```{=latex}
\begin{tipbox}
```
1. Add a choice to the menu for a full-wave loop: 1.02 wavelengths of
   wire.
2. Make `ASK` remember the last frequency, so that pressing ENTER alone
   uses it again.
```{=latex}
\end{tipbox}
```
