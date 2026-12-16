# Programs for the display {#programs-for-the-display}

The TI-74's display has seven characters that a program can draw, codes
0 to 6, and these eight programs are built on them, with `LCD` and
`CANVAS` (chapter \ref{the-display-and-games}). Three are tools: `GRAPH`
draws a formula or a column of numbers as a graph 35 dots wide that can
be read back point by point, `GLYPH` designs characters and keeps them
as Forth source, and `ORBVIEW` draws a satellite's orbit and moves the
satellite along it. Five are games: `METEOR`, `POKER`, `BLACKJACK`,
`SLOTS` and `YACHT`. `TICHAR` (chapter \ref{for-the-ti-994a}) also draws
its own characters, without `LCD`.

The pictures in this chapter are the display as the emulated TI-74
showed it when the book was made, with the characters each program drew
(`ORBVIEW`'s, which move, are described in words).
A program draws its characters when it starts, so they replace those of
the program before; the characters are lost when the TI-74 is switched
off. Each program is loaded with `INCLUDE` after the libraries it names
and started by its own name; BREAK leaves it.

## GRAPH: formulas and numbers as graphs {#app-graph}

`GRAPH` draws a formula in X over a range, or the numbers in a field of
a file, across the 35 dots of `CANVAS`'s picture, and then steps along
the graph showing each point's value.

```forth
INCLUDE 100.FORMULA
INCLUDE 100.LCD
INCLUDE 100.CANVAS
INCLUDE 100.GRAPH
GRAPH
```

Its menu, `Graph: F R G D Q`, takes one key. F shows the formula and
asks for a new one, written as `FORMULA` writes it: `SIN(X)` to begin
with, or `X^3-2*X`, `EXP(-X/4)*COS(3*X)`; ENTER alone keeps it. R asks for the range of X,
from −π to π to begin with; each end may be a number or a formula
(`2*PI`). G draws the formula at 35 values of X spread evenly over the
range, from the left end to the right, after a count of the points
worked out:

```screen
INCLUDE 100.FORMULA
INCLUDE 100.LCD
INCLUDE 100.CANVAS
INCLUDE 100.GRAPH
GRAPH
G
```

The picture's height fits the values drawn: the lowest is the bottom
row, the highest the top, and the text says what they are. The points
are joined column by column. The right and left arrows then step along
the graph, the point shown by a column turned over, with its x and y:

```screen
INCLUDE 100.FORMULA
INCLUDE 100.LCD
INCLUDE 100.CANVAS
INCLUDE 100.GRAPH
GRAPH
G{RIGHT}{RIGHT}{RIGHT}{RIGHT}{RIGHT}{RIGHT}{RIGHT}{RIGHT}{RIGHT}
```

Any other key goes back to the menu. A point where the formula has no
value, `1/X` at 0 or the logarithm of a negative number, is left out
and shows as `none`, and the graph has a gap there; any other mistake,
such as a formula that cannot be read, is shown as an error number
(−2 for a bad formula) and the menu comes back. For the drawing, the
formula is compiled once into a word without a name, which goes again
afterwards, rather than read 35 times: under TI's ROMs in the emulator,
`SIN(X)` takes 6 seconds to draw where it would take 13. A formula with
too many numbers in it to compile in the room left is read each time
instead.

D draws a file of numbers instead, such as a log written by another
program or a `CSV` file: field 2 of each line, say, fields being
separated by commas, for up to 35 lines. ENTER keeps the file and field
shown. `100.HIGHS` holds a month of daily temperatures, a date and a
reading on each line:

```text
2026-12-01,9.5
2026-12-02,11.0
2026-12-03,12.5
```

```screen
INCLUDE 100.FORMULA
INCLUDE 100.LCD
INCLUDE 100.CANVAS
INCLUDE 100.GRAPH
GRAPH
Dx100.HIGHS
2
{LEFT}{LEFT}{LEFT}{LEFT}{LEFT}{LEFT}
```

The left arrow, pressed first, goes to the last point, and five more
presses come back to the coldest day, the 26th; a point of a file is
numbered by its line. A line whose field is not a number counts as a
point with no value. With the
three libraries it needs, `GRAPH` leaves less than a hundred bytes of
the dictionary free, enough for the drawing.

| Key | Does |
|-----|------|
| F | a new formula in X |
| R | the range of X |
| G | draws the formula |
| D | draws a field of a file |
| ← → | step along the graph, showing x and y |
| Q, BREAK | leave |

## GLYPH: characters of your own {#app-glyph}

`GLYPH` draws a character dot by dot on the TI-74 itself, tries it on
the display, and keeps it in a file as Forth source that `DEFCHAR` can
use; it also shows the TI-74's own characters with their codes.

```forth
INCLUDE 100.LCD
INCLUDE 100.GLYPH
GLYPH
```

The menu, `Glyph: E U S T Q`, shows the character as it stands at its
left. E edits it a row at a time. The line shows the character, the row
(1 to 7), the row's five dots, with the chosen one in a box, and all
seven rows as numbers, as `DEFCHAR` takes them:

```screen
INCLUDE 100.LCD
INCLUDE 100.GLYPH
4 G C! 14 G 1+ C! 21 G 2 + C! 4 G 3 + C! 4 G 4 + C! 4 G 5 + C! 14 G 6 + C!
GLYPH
E{RIGHT}{RIGHT}{DOWN}{DOWN}
```

The character here is a small aerial; row 3 is being edited, and its
middle dot, which is on, is the one chosen. The left and right arrows
choose a dot,
SPACE turns it on or off, and the up and down arrows go to another row;
C clears the character and I turns every dot over. ENTER goes back to
the menu. U puts the character into one of 0 to 6 to be used at once
(`3 EMIT` shows it). S adds it to a file, `100.GLYPHS` unless another
is named, under a name asked for:

```text
CREATE AERIAL 4 C, 14 C, 21 C, 4 C, 4 C, 4 C, 14 C, 0 C,
```

`INCLUDE 100.GLYPHS` later makes every character kept there, and
`AERIAL 3 DEFCHAR` makes this one character 3. T shows the TI-74's own
characters, six at a time with their codes, from 32 up: ` 65A  66B`
and so on, the arrows going through them, any other key back. The codes
above 127 hold the display controller's other characters, Greek letters
and signs among them.

## METEOR: through the meteor shower {#app-meteor}

`METEOR` is a game of reactions: a satellite at the left of the display
has to get through a meteor shower that comes from the right, faster
and faster.

```forth
INCLUDE 100.LCD
INCLUDE 100.RANDOM
INCLUDE 100.METEOR
METEOR
```

The display is a strip of sky two lanes high, each character half
high and half low. Meteors come in at the right, in the high lane or
the low one, and move left a step at a time; the up and down arrows put
the satellite in the high or low lane, and any other key changes it
over. Each meteor that passes it scores a point:

```screen
INCLUDE 100.LCD
INCLUDE 100.RANDOM
INCLUDE 100.METEOR
: AHEAD SKY SAT + 1+ C@ ?DUP IF 1 = IF 233 ELSE 232 THEN ELSE 0 THEN ;
: AUTO 0 DO AHEAD TICK DROP LOOP ;
1234 SEED ! SHOWN NEW 40 AUTO .LINE

```

The satellite, at the second character, is in the low lane; the next
meteor to reach it is in the high one, and the one after that is low,
so it can stay where it is for now. The steps come faster as the score
goes up, and meteors more often: at the start a step takes 0.39 seconds
under TI's ROMs in the emulator, and from a score of 48 on, 0.15. A
meteor is always followed by a gap, so the satellite can always get
through: the tests steer it through 400 steps without a hit. A hit ends
the game, with the score and the best so far, which stays with the
dictionary; Y plays again.

## POKER: video poker {#app-poker}

`POKER` is the video poker of the casinos, jacks or better: five cards
dealt, any of them held, the rest drawn again, and the hand paid by what
it makes. The suits are `LCD`'s, and a ten is one character.

```forth
INCLUDE 100.LCD
INCLUDE 100.RANDOM
INCLUDE 100.GAMES
INCLUDE 100.POKER
POKER
```

The game starts with 100 credits. ENTER deals five cards for the bet
shown, 1 to 5 credits; B changes the bet. Keys 1 to 5 hold cards and
let them go again, an arrow marking those held, and ENTER draws new
cards for the rest from the same deck:

```screen
INCLUDE 100.LCD
INCLUDE 100.RANDOM
INCLUDE 100.GAMES
INCLUDE 100.POKER
312 SEED ! (POKER)

12345
```

All five are held here, a flush as dealt; ENTER draws none and pays it.
The hand is paid by the bet times:

| Hand | Pays | Hand | Pays |
|------|-----:|------|-----:|
| Royal flush | 250 (800 for a bet of 5) | Straight | 4 |
| Straight flush | 50 | Three of a kind | 3 |
| Four of a kind | 25 | Two pair | 2 |
| Full house | 9 | A pair of jacks or better | 1 |
| Flush | 6 | | |

An ace counts high or low in a straight, but a straight does not go
round from king to two. When the credits run out, there are 100 more. Q
leaves.

## BLACKJACK: twenty-one {#app-blackjack}

`BLACKJACK` is the casino's twenty-one against the dealer, drawn as
`POKER` draws its cards, with the dealer's hidden card face down.

```forth
INCLUDE 100.LCD
INCLUDE 100.RANDOM
INCLUDE 100.GAMES
INCLUDE 100.BLACKJACK
BLACKJACK
```

The game starts with 100 credits and a bet of 10; B changes the bet, 2
to 10, and ENTER deals from a fresh deck. The line shows the dealer's
first card and one face down, then your cards, their count, and the
keys that can be pressed: H takes another card, S stands, and D doubles
the bet for exactly one card more, which only the first two cards allow:

```screen
INCLUDE 100.LCD
INCLUDE 100.RANDOM
INCLUDE 100.GAMES
INCLUDE 100.BLACKJACK
1234 SEED ! (BLACKJACK)

x

```

An ace counts 11 when that does not take the count past 21, and 1
otherwise; a jack, queen or king counts 10. When you stand, the dealer
turns the hidden card over and draws, a card every 0.7 seconds, until
the count is 17 or more, and the line shows both counts and what the
hand made:

```screen
INCLUDE 100.LCD
INCLUDE 100.RANDOM
INCLUDE 100.GAMES
INCLUDE 100.BLACKJACK
1234 SEED ! (BLACKJACK)

x
s
```

| The hand | Pays |
|----------|------|
| A blackjack: an ace and a ten-card, dealt | 3 to 2, unless the dealer has one too |
| A higher count than the dealer's, or the dealer over 21 | the bet |
| The same count | the bet back |
| A lower count, or over 21 (bust) | nothing |

The dealer stands on any 17, soft or hard, and a dealt blackjack ends
the hand at once, for either side. Pairs cannot be split. Q leaves.

## SLOTS: a slot machine {#app-slots}

`SLOTS` is a fruit machine of three reels, with its seven symbols drawn
on the display: cherries, a lemon, an orange, grapes, a bell, a bar and
a seven.

```forth
INCLUDE 100.LCD
INCLUDE 100.RANDOM
INCLUDE 100.SLOTS
SLOTS
```

ENTER spins the reels for the bet shown, 1 to 5 credits; B changes the
bet. The reels turn for 1.3 seconds under TI's ROMs and stop one at a time,
left to right, and a win shows after a plus:

```screen
INCLUDE 100.LCD
INCLUDE 100.RANDOM
INCLUDE 100.SLOTS
209 SEED ! (SLOTS)


```

Three sevens, the jackpot. What a line of three pays, times the bet:

| Line | Pays | Line | Pays |
|------|-----:|------|-----:|
| Three sevens | 100 | Three oranges or grapes | 15 |
| Three bars | 50 | Three lemons | 10 |
| Three bells | 30 | Cherries on the first two reels | 5 |
| Three cherries | 20 | A cherry on the first reel | 2 |

Each reel is a strip of 16 symbols, the same for all three, with three
each of cherries, lemons, oranges and grapes, two bells, a bar and a
seven, and each stop is as likely as any other. Over all 4096 ways the
reels can stop, the machine pays back 3843 credits for the 4096 bet, 94
per cent, and a fifth of spins win something; the tests check both
figures by trying every one. Q leaves.

## YACHT: the dice game {#app-yacht}

`YACHT` is the dice game of twelve rounds that Yahtzee grew out of,
with the dice drawn on the display.

```forth
INCLUDE 100.LCD
INCLUDE 100.RANDOM
INCLUDE 100.YACHT
YACHT
```

Each round, ENTER rolls five dice; keys 1 to 5 then hold dice, an arrow
marking them, and ENTER rolls the others again, up to three rolls in
all. S, or the third roll, goes on to scoring: the arrows go through the
categories not yet used, each with what the dice would score in it,
and ENTER takes one:

```screen
INCLUDE 100.LCD
INCLUDE 100.RANDOM
INCLUDE 100.YACHT
1 SEED ! (YACHT)

S{UP}{UP}{UP}
```

These dice, 2 to 6, are a straight. Every category is used once, a
round each, a category that the dice do not fit scoring nothing:

| Category | Scores |
|----------|--------|
| Ones to Sixes | the dice showing that number |
| Full house: three alike and two alike | all five dice |
| Four of a kind | the four dice alike |
| Straight 1-5, Straight 2-6 | 30 |
| Choice: any dice | all five dice |
| Yacht: five alike | 50 |

Five alike are not a full house, but count as four of a kind. After
twelve rounds the game shows the total and the best so far, and Y plays
again.

## ORBVIEW: an orbit drawn {#app-orbview}

`ORBVIEW` draws a satellite's orbit on `CANVAS`'s 35 dots by 7, in two
ways, and moves the satellite along it: `MAP`, its ground track on a
map of the world, and `SHAPE`, the orbit seen from above, in its own
plane. It reads `SATTRACK`'s element file (section \ref{elements}) and
works the orbit out by `SATTRACK`'s Plan13 method; `UTC`, `LOAD` and
`FILE` work as they do in `EQX`.

```forth
INCLUDE 100.LCD
INCLUDE 100.CANVAS
INCLUDE 100.ORBVIEW
UTC 2026-12-13 15:30
LOAD ISS
MAP
```

`MAP` works out one orbit's ground track from the clock on, 35 points a
nodal period apart, and draws them: longitude from 180 W at the left to
180 E at the right, a column every 10 degrees or so, and latitude in
seven rows from the North Pole to the South, the middle row from 15 N
to 15 S and the rows beside it 30 degrees each. Then it moves the
satellite along the track, a dot that blinks, with its time and place
beside the map:

```text
15:30:00 46.5S 3.3E
```

At the end of the orbit it works out the next, and goes on so until
ENTER or BREAK. + makes it go faster, halving `STEP`, the milliseconds
between steps (500 to begin with), and - slower. An orbit that is
nearly round, with an eccentricity under 0.002 as most low orbits have,
takes about 80 seconds to work out on a TI-74: the argument of latitude
goes round evenly, so one sine and cosine turn into the next by a
rotation, and only the latitude and the longitude take a function each.
Any other orbit is worked out point by point, which takes about 150.

`SHAPE` draws the orbit in its own plane: the ellipse, 48 points of it,
as large as the display allows, the Earth a disc at its focus, to scale,
and the perigee to the right. The satellite then goes round from where
it is, a step of the eccentric anomaly at a time, the wait between steps
being the mean anomaly they take, so that it moves slowly at apogee and
fast at perigee, as a satellite does; beside it, its height and speed:

```text
35498 km 2.01 km/s
```

That is the Molniya orbit of the tests, high on its way to apogee. A low orbit is nearly a circle,
around an Earth that nearly fills it; a Molniya orbit, at an
eccentricity of 0.72, is a long ellipse with the Earth near one end.
The same keys change the pace and leave. `ORBVIEW` needs `LCD` and
`CANVAS`, and with them leaves about 200 bytes free; the tests check
both kinds of track, point by point, against Plan13 in Python to 0.2
degrees, the map each draws, and the height, the speed and the dots of
the ellipse and the Earth.
