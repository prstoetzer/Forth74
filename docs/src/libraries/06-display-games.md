# The display and games {#the-display-and-games}

## LCD: more than plain text {#lib-lcd}

The TI-74's display controller has characters of its own beyond ASCII,
such as Ω and µ, and keeps seven characters that a program can draw,
codes 0 to 6 (7 shows the indicators). `LCD` names the useful built-in
signs, draws characters, and uses them for bar graphs, card suits,
centred text and scrolling messages. Characters drawn are lost when the
TI-74 is switched off.

```forth
INCLUDE 100.LCD
PAGE .( 4.7k) OHM EMIT
CREATE SHIP 4 C, 14 C, 31 C, 14 C, 4 C, 0 C, 0 C, 0 C,  SHIP 0 DEFCHAR 0 EMIT
BAR-CHARS PAGE 60 100 30 METER
S" A message too long to show at once" SCROLL
```

The second line shows `4.7kΩ`. A character is eight rows of five dots,
top first, each row a number from 0 to 31 whose bits 16, 8, 4, 2 and 1
are the dots from left to right: `SHIP` is a small diamond. `METER`
draws a bar to a fifth of a column, here 60% of 30 columns.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `OHM` `MU` `DEGREE` `PI-SIGN` `SQRT` `SIGMA` | -- c | the codes of Ω, µ, °, π, √ and Σ, for `EMIT` |
| `DEFCHAR` | addr n -- | character n (0--6) from the eight bytes at addr |
| `BAR-CHARS` | -- | makes characters 0--3 the parts of a bar, one to four columns of five |
| `BAR` | n -- | a bar n fifths of a column long, from where the next character goes |
| `METER` | n max width -- | a bar width columns long when n is max, shorter in proportion |
| `SUITS` | -- | makes characters 3--6 the card suits, for `GAMES` |
| `CENTER` | c-addr u -- | clears the display and shows the text in the middle |
| `SCROLL` | c-addr u -- | moves the text across the display; a key stops it |
| `SPEED` | -- ms | a `VALUE`: milliseconds a step for `SCROLL`, 200 to begin with |

## RANDOM: random numbers {#lib-random}

`RANDOM` gives random numbers as BASIC's `RND` and `RANDOMIZE` do, from a
16-bit xorshift generator, which goes through every number from 1 to
65 535 before it repeats. `RANDOMIZE` starts it from the TI-74's timer;
storing a number in `SEED` starts it at the same place every time, for
testing.

```session fresh
INCLUDE 100.RANDOM
1234 SEED !  6 RND . 6 RND . 6 RND . → 3 3 5
1234 SEED !  6 RND .     → 3
```

| Word | Stack | Does |
|----------|----------------|--------------------|
| `RANDOM` | -- u | the next number, 1--65535 |
| `RND` | n -- u | a whole number from 0 to n - 1 |
| `FRND` | ( F: -- r ) | a float from 0 up to 1 |
| `RANDOMIZE` | -- | starts somewhere new, from the timer |
| `BETWEEN` | lo hi -- n | a number from lo to hi, both included |
| `DICE` | n sides -- total | the total of n dice |
| `COIN` | -- flag | true or false, evenly |
| `SHUFFLE` | addr n -- | puts n cells in a random order |
| `SEED` | -- addr | the generator's state |

## GAMES: pieces for games {#lib-games}

`GAMES` has what card and reaction games need: a deck of cards shuffled
and dealt, a key with a time limit, and a high score that stays with the
dictionary, so that it is still there the next day. Load `RANDOM` first,
and `LCD` before it (calling `SUITS`) for card suits drawn on the
display; without them the suits show as S, H, D and C.

```session fresh
INCLUDE 100.RANDOM
INCLUDE 100.GAMES
1234 SEED ! SHUFFLED DEAL .CARD DEAL .CARD CARDS-LEFT . → KH 7H 50
0 HIGH-SCORE !  42 HIGH? . 41 HIGH? . → -1 0
```

| Word | Stack | Does |
|----------|----------------|--------------------|
| `SHUFFLED` | -- | a full deck, shuffled |
| `DEAL` | -- card | the next card, 0--51; a new shuffled deck when it runs out |
| `CARDS-LEFT` | -- n | cards not yet dealt |
| `RANK` | card -- n | 1 for an ace, 2--10, 11 jack, 12 queen, 13 king |
| `SUIT` | card -- n | 0 spades, 1 hearts, 2 diamonds, 3 clubs |
| `.CARD` | card -- | shows it, as `KH` or `10S` |
| `TIMED-KEY` | ms -- c \| 0 | a key, or 0 if none comes in about ms milliseconds |
| `HIGH-SCORE` | -- addr | the best score so far |
| `HIGH?` | n -- flag | true, and n kept, if n beats it |

`TIMED-KEY` counts with `MS`, so its times are as good as `MS` on the
TI-74 at hand (the reference manual explains).
