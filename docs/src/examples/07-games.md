# Games {#games}

Six games for the TI-74's one-line display: Nim against a machine that
cannot lose a winnable game, Mastermind, a Moon landing, Hangman with
words from radio and space, a puzzle of reversing digits, and a ring of
relay stations to bring back on the air. Those that
pick something at random ask for a key first and take their seed from
the time it takes to press it; each also has a way to set up a game by
hand, which is how the sessions here are played.

## NIM: three heaps {#ex-nim}

Nim with three heaps of 3, 4 and 5 stones. Each player in turn takes any
number of stones from one heap; whoever takes the last stone wins. You
move first, and the TI-74 plays perfectly, so a single slip loses. It
takes 625 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `HEAPS` | -- addr | the three heaps |
| `H@` `H!` | i -- n ; n i -- | a heap's size, and setting it |
| `.HEAPS` | -- | shows the heaps |
| `TOTAL` | -- n | the stones left |
| `NIMSUM` | -- x | the heaps XORed together |
| `TAKE` | i n -- | takes n stones from heap i |
| `BEST` | -- i n | the TI-74's move |
| `INBUF` `ASK` | -- addr ; -- n | reads a number |
| `VALID?` | i n -- flag | is taking n from heap i allowed? |
| `YOURS` | -- | asks for your move until it is a valid one |
| `NIM` | -- | plays a game |

### Try it

Each turn the display shows the heaps and asks which heap, then how many;
the answers are typed on the left, each ended with ENTER. This game is a
winning one: after each of your moves the nim-sum is left at zero.

```session fresh
INCLUDE 100.NIM
NIM              → 3 4 5 Heap?
1                → 3 4 5 Take?
2                → I take 1 from 3
                 → 1 4 4 Heap?
1                → 1 4 4 Take?
1                → I take 1 from 2
                 → 0 3 4 Heap?
3                → 0 3 4 Take?
1                → I take 1 from 2
                 → 0 2 3 Heap?
3                → 0 2 3 Take?
1                → I take 1 from 2
                 → 0 1 2 Heap?
2                → 0 1 2 Take?
9                → No
                 → 0 1 2 Heap?
3                → 0 1 2 Take?
1                → I take 1 from 2
                 → 0 0 1 Heap?
3                → 0 0 1 Take?
1                → You win!
```

The tenth answer, 9, asks for more stones than the heap holds, and is
refused with `No`.

### How it works

The theory of Nim is one of the neatest results in game theory: write
the heap sizes in binary and XOR them together. If the result, the
nim-sum, is zero, the player to move loses against perfect play; if it is
not, there is always a move that makes it zero. 3, 4 and 5 XOR to 2, so
the first player can win, by taking 2 from the heap of 3.

`BEST` finds that move: a heap h for which h XOR x is smaller than h,
where x is the nim-sum; taking h - (h XOR x) stones from it leaves the
nim-sum zero. When the nim-sum is already zero there is no good move, so
it takes one stone from the largest heap and hopes. `ASK` reads a number
as in `GUESS`, and `VALID?` checks the heap number and that the count is
between 1 and the heap's size.

### Listing

<!--EXAMPLE:NIM-->

## MASTER: Mastermind {#ex-master}

Mastermind: find the four-digit code, each digit 1 to 6, in ten tries.
After each try, B is the number of right digits in the right place, and W
the number of right digits in the wrong place. `MASTER` makes a random
code; `SECRET` and `GAME` let one player set a code for another. It
takes 743 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `SEED` `RANDOM` `RANDOMIZE` | | random numbers, as in `MORSE` |
| `CODE` `TRY` `INBUF` | -- addr | the code, the try, the typed line |
| `SECRET` | c-addr u -- | sets the code from a string such as `"1123"` |
| `BLACKS` | -- n | right digits in the right place |
| `MATCHES` | -- n | digits the try and the code have in common |
| `READ-TRY` | -- flag | reads a try; false if it is not four digits 1 to 6 |
| `.CODE` | -- | shows the code |
| `GAME` | -- | plays, with the code already set |
| `MASTER` | -- | plays, with a random code |

### Try it

```session fresh
INCLUDE 100.MASTER
S" 1123" SECRET GAME  «1213↵» «12↵» «1123↵» → Try 1 ?
                                  → B2 W2
                                  → Try 2 ?
                                  → Four digits 1-6
                                  → Try 3 ?
                                  → Solved in 3
```

The second try is too short, and does not count against the ten.

### How it works

B is easy: compare the code and the try place by place. W is the hard
part, and `MATCHES` does it by counting rather than by matching: for each
digit 1 to 6, the number of times it can be matched is the smaller of
its count in the code and its count in the try. The sum over the six
digits is every digit in common, wherever it stands, and W is that less
B. In the session, 1213 against the code 1123 has the first 1 and the 3
in place, B2; the two share two 1s, a 2 and a 3, four in all, so W2.

The inner loops count with a trick: a comparison gives -1 for true, so
`= -` adds one each time it is true. `J` is the digit being counted, from
the outer loop.

### Listing

<!--EXAMPLE:MASTER-->

## LUNAR: landing on the Moon {#ex-lunar}

The classic lunar lander. You start 600 m up, falling at 40 m/s, with 150
units of fuel. Each turn lasts two seconds: give the fuel to burn, 0 to
20 units, and watch the height, the speed and the fuel. Touch down at
under 4 m/s. It takes 814 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `H` `V` | -- addr | height (m) and velocity (m/s, negative downward) |
| `FUEL` | -- addr | the fuel left |
| `FIX.` | n -- ; F: r -- | shows r with n decimals |
| `INBUF` `ASK` | -- addr ; -- n | reads a number |
| `STATUS` | -- | shows height, speed and fuel |
| `LANDED` | F: a -- | works out and judges the touchdown |
| `TURN` | n -- flag | burns n units for two seconds; true once down |
| `LUNAR` | -- | plays a game |

### Try it

A careful descent, then a careless one; each answer is typed on the
left and ended with ENTER:

```session fresh
INCLUDE 100.LUNAR
LUNAR              → H600 V-40.0 F150 Burn?
0                  → H517 V-43.2 F150 Burn?
0                  → H427 V-46.5 F150 Burn?
0                  → H331 V-49.7 F150 Burn?
15                 → H240 V-41.0 F135 Burn?
18                 → H169 V-29.8 F117 Burn?
15                 → H119 V-21.0 F102 Burn?
12                 → H83 V-14.7 F90 Burn?
9                  → H57 V-10.7 F81 Burn?
8                  → H39 V-7.6 F73 Burn?
7                  → H26 V-5.2 F66 Burn?
6                  → H18 V-3.6 F60 Burn?
6                  → H12 V-2.1 F54 Burn?
5                  → H8 V-1.3 F49 Burn?
4                  → H6 V-1.4 F45 Burn?
5                  → H4 V-0.6 F40 Burn?
4                  → H3 V-0.6 F36 Burn?
4                  → H1 V-0.7 F32 Burn?
4                  → Down at 0.7 m/s
                   → Perfect landing!
LUNAR              → H600 V-40.0 F150 Burn?
0                  → H517 V-43.2 F150 Burn?
0                  → H427 V-46.5 F150 Burn?
0                  → H331 V-49.7 F150 Burn?
0                  → H228 V-53.0 F150 Burn?
20                 → H135 V-40.2 F130 Burn?
20                 → H67 V-27.4 F110 Burn?
20                 → H25 V-14.7 F90 Burn?
15                 → H5 V-5.9 F75 Burn?
8                  → Down at 4.5 m/s
                   → Hard landing
```

### How it works

The Moon pulls at 1.62 m/s^2^, and each unit of fuel burned brakes at
0.4 m/s^2^, so a burn of b units gives an acceleration a = 0.4b - 1.62.
Over a turn of t = 2 seconds the height changes by vt + at^2^/2, which
is 2v + 2a, and the speed by 2a. If that would take the lander below the
ground, it touched down during the turn, and `LANDED` works out the
speed at the moment of contact from v^2^ - 2ah, which needs no time at
all: the speed at height zero. Under 1.5 m/s is perfect, under 4 good,
under 8 hard, and anything more leaves a crater.

A hard burn can stop the fall part way through a turn and start a climb,
so that the turn ends above the ground although the lander met it on
the way: falling at the start, rising at the end, with v^2^ - 2ah not
negative. `TURN` looks for that first and lands it there, at the speed
it had when it met the ground, rather than letting it climb back out:

```session
LUNAR «0↵0↵0↵1↵20↵20↵19↵11↵20↵» → H600 V-40.0 F150 Burn?
                   → H517 V-43.2 F150 Burn?
                   → H427 V-46.5 F150 Burn?
                   → H331 V-49.7 F150 Burn?
                   → H229 V-52.2 F149 Burn?
                   → H137 V-39.4 F129 Burn?
                   → H71 V-26.6 F109 Burn?
                   → H30 V-14.7 F90 Burn?
                   → H6 V-9.1 F79 Burn?
                   → Down at 1.9 m/s
                   → Good landing
```

From 6.24 m at 9.12 m/s, a burn of 20 units would need 6.52 m to stop
the fall, so the lander meets the ground at 1.9 m/s; the turn would have
ended with it 0.76 m up and climbing at 3.64 m/s.

The burn asked for is held to 0 to 20 and to the fuel left, so the game
cannot be cheated.

### Listing

<!--EXAMPLE:LUNAR-->

## HANGMAN: guess the word {#ex-hangman}

Hangman with twenty words from radio and space. The word is shown with
a `_` for each letter not yet found; guess a letter at a time, with no
need for ENTER. Seven misses and you hang. `HANGMAN` picks a word at
random; `NEWGAME` and `HANG` play a word of your own. It takes 894
bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `SEED` `RANDOM` `RANDOMIZE` | | random numbers, as in `MORSE` |
| `,S` `NTH` | | counted-string lists, as in `MORSE` |
| `WLIST` | -- addr | the twenty words |
| `#WORDS` | -- 20 | how many |
| `SECRET` `SHOWN` | -- addr | the word, and what has been found of it |
| `LEN` `MISSES` | -- addr | its length, and the misses so far |
| `NEWGAME` | c-addr u -- | starts a game with a word |
| `UPC` | c -- C | a small letter to a capital |
| `.STATE` | -- | shows the word so far and the misses |
| `LETTER` | c -- | uncovers a letter everywhere, or counts a miss |
| `SOLVED?` | -- flag | is the whole word found? |
| `HANG` | -- | plays the game set up by `NEWGAME` |
| `HANGMAN` | -- | plays with a random word |

### Try it

```session fresh
INCLUDE 100.HANGMAN
S" DIPOLE" NEWGAME HANG  «E» «X» «I» «D» «P» «O» «L» → ______ miss 0 ? E
                                  → _____E miss 0 ? X
                                  → _____E miss 1 ? I
                                  → _I___E miss 1 ? D
                                  → DI___E miss 1 ? P
                                  → DIP__E miss 1 ? O
                                  → DIPO_E miss 1 ? L
                                  → Got it: DIPOLE
```

### How it works

`SHOWN` starts as a row of `_`, as long as the word. `LETTER` walks the
word and copies the letter into `SHOWN` wherever it is found, counting
how many times; none means a miss. The game is won when `SHOWN` and the
word are the same, which `COMPARE` tests, and lost at seven misses.
Letters are read with `KEY`, which waits for one key and does not show
it, so `HANG` shows it itself with `EMIT`. Guesses go into capitals with
`UPC`, and so does the word `NEWGAME` is given, so `S" radio" NEWGAME`
plays as well as `S" RADIO" NEWGAME`; an empty word is refused with
-24.

### Listing

<!--EXAMPLE:HANGMAN-->

## REVERSE: put the digits in order {#ex-reverse}

The digits 1 to 9 in a shuffled row: put them in order by reversing the
first n of them, choosing n each move. Seven moves or so is good: the
plain method of bringing the largest digit out of place to the front and
then flipping it home never needs more than 2 × 9 - 3 = 15, and no row of
nine needs more than 10. `REVERSE` shuffles; `START` and `PLAY` play a
row of your own. It takes 629 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `SEED` `RANDOM` `RANDOMIZE` | | random numbers, as in `MORSE` |
| `D` `INBUF` | -- addr | the digits, and the typed line |
| `ASK` | -- n | reads a number |
| `.D` | -- | shows the row |
| `SORTED?` | -- flag | are the digits in order? |
| `CSWAP` | addr1 addr2 -- | swaps two bytes |
| `FLIP` | n -- | reverses the first n digits |
| `SHUFFLE` | -- | a random row |
| `START` | c-addr u -- | sets the row from a string |
| `PLAY` | moves -- | plays from the row as it is |
| `REVERSE` | -- | plays from a random row |

### Try it

```session fresh
INCLUDE 100.REVERSE
S" 231456789" START 0 PLAY  «2↵» «3↵» → 231456789 Reverse?
                                  → 321456789 Reverse?
                                  → 123456789 in 2 moves
S" 987654321" START 0 PLAY  «9↵»  → 987654321 Reverse?
                                  → 123456789 in 1 moves
```

### How it works

`FLIP` swaps the first and the n-th digit, the second and the
(n-1)-th, and so on to the middle. `SHUFFLE` is the Fisher–Yates
shuffle, which makes every order equally likely: for each place from
the last down to the second, it swaps the digit there with one chosen at
random from the places up to it. `REVERSE` shuffles again if the row
happens to come out sorted. A move outside 2 to 9 is ignored and does not
count.

### Listing

<!--EXAMPLE:REVERSE-->

## RELAY: back on the air {#ex-relay}

Seven relay stations stand in a ring, and some are off the air. Pressing
a station's key, 1 to 7, switches it and both its neighbours: on if
they were off, off if they were on. Bring all seven on. The display
shows a station on the air as `*` and one off as its number. R starts
the same puzzle again, Q or BREAK stops, and after 99 moves the game
gives up. It takes 461 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `LINKS` | -- addr | for each key, the stations it switches, as bits |
| `LIGHTS` `TURNS` | -- x ; -- n | the stations on the air, a bit each, and the moves so far |
| `PULSE` | k -- | switches the stations of key k, 0 to 6 |
| `PANEL` | -- | shows the ring and the moves |
| `RESET-R` | start -- | sets the stations and starts counting again |
| `RELAY` | start -- | plays, from the stations on the air in start, 0 to 126 |

### Try it

Start 60 has stations 3, 4, 5 and 6 on the air; key 1 switches 7, 1 and
2, the three that were off. Start 0 has them all off, and wants every
key once:

```session fresh
INCLUDE 100.RELAY
60 RELAY «1»                     → 12****7 Moves 0 R/Q
                                 → Linked in 1 move
0 RELAY «1» «R» «1» «2» «3» «4» «5» «6» «7» → 1234567 Moves 0 R/Q
                                 → **3456* Moves 1 R/Q
                                 → 1234567 Moves 0 R/Q
                                 → **3456* Moves 1 R/Q
                                 → 12*456* Moves 2 R/Q
                                 → 1*3*56* Moves 3 R/Q
                                 → 1**4*6* Moves 4 R/Q
                                 → 1***5** Moves 5 R/Q
                                 → 1****67 Moves 6 R/Q
                                 → Linked in 7 moves
```

### How it works

Each key's stations are a byte in `LINKS`, the bits of the station and
its two neighbours round the ring: key 1 switches 7, 1 and 2, which is
1000011 in binary, 67. `PULSE` XORs that byte into `LIGHTS`, and the
puzzle is solved when `LIGHTS` is 127, all seven bits.

Pressing a key twice undoes it, and the order of the keys makes no
difference, so a solution presses each key once or not at all. The
seven keys' bytes are independent in this sense (none is the XOR of
others), so their 128 combinations give 128 different rings: every
start can be solved, in seven moves at most. The test in
`tests/t_examples.py` checks that every state can be reached.

### Listing

<!--EXAMPLE:RELAY-->
