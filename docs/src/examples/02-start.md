# Getting started {#getting-started}

Four short programs to begin with: a first set of definitions, a classic
benchmark, a game that reads numbers from the keyboard, and a program
that writes a file and reads it back.

## HELLO: first steps {#ex-hello}

`HELLO` is the program to try first, once Forth74 is running and a drive
is attached: three tiny definitions and a greeting. It takes 152 bytes.

### Words

| Word | Stack | Does |
|----------------|---------------|------------------------------------------|
| `HELLO` | -- | shows `Hello from Forth74!` |
| `SQUARE` | n -- n\*n | squares a number |
| `SQUARES` | n -- | shows 1 to n and their squares, a line each |
| `COUNTDOWN` | n -- | counts down from n to 1, then `Liftoff!` |

### Try it

Loading the file runs `HELLO`, `5 SQUARES` and `10 COUNTDOWN` at its end:

```session fresh
INCLUDE 100.HELLO  → Hello from Forth74!
                   → 1 1
                   → 2 4
                   → 3 9
                   → 4 16
                   → 5 25
                   → 10 9 8 7 6 5 4 3 2 1 Liftoff!
7 SQUARE .         → 49
3 SQUARES          → 1 1
                   → 2 4
                   → 3 9
```

### How it works

The TI-74 shows one line of 31 characters. `CR` ends a line: the line
stays up for a second or so (`DWELL`, which counts keyboard polls, sets
how long), or until a key is pressed, and then the display clears for the
next. That is why each square appears on its own line, and why a program
that shows a lot can be read at the TI-74's pace.

`SQUARES` counts with `DO ... LOOP`. `1+ 1 DO` turns n into the limit n+1
and starts the index at 1, so that `I` runs from 1 to n. `COUNTDOWN`
counts with `BEGIN ... UNTIL` instead: it shows the number, takes 1 away,
and stops when `DUP 0=` finds zero. `.` shows a number followed by a
space, so the numbers come out separated.

### Listing

<!--EXAMPLE:HELLO-->

## SIEVE: the BYTE benchmark {#ex-sieve}

The sieve of Eratosthenes, in the form BYTE magazine used in 1981 to
compare the speed of languages and computers. The original has 8190
flags; this one has 4096, to leave room in the TI-74's memory. It takes
4235 bytes, almost all of them the flags, and finds the 1027 primes from
3 to 8193 in about 13 seconds.

### Words

| Word | Stack | Does |
|----------------|---------------|------------------------------------------|
| `SIZE` | -- 4096 | the number of flags |
| `FLAGS` | -- addr | the flags, a byte each |
| `PRIMES` | -- n | runs the sieve and gives the number of primes found |

### Try it

```session fresh
INCLUDE 100.SIEVE  → 1027 primes
PRIMES .           → 1027
```

### How it works

Flag i stands for the odd number 2i+3, so the 4096 flags cover the odd
numbers from 3 to 8193; even numbers are never looked at. `PRIMES` sets
every flag to 1, then walks through them. When it finds a flag still set,
the number p = 2i+3 is prime: it adds one to the count and clears the
flags of p's odd multiples. The first of these worth clearing is 3p, whose
flag is i+p, and each next one is p flags further on, so the inner
`BEGIN ... WHILE ... REPEAT` loop starts at `I +` p and steps by p until it
passes the end of the array.

The program is written the way the benchmark was printed, with nothing
clever in it, so that its time can be compared with other Forths and
other machines.

### Listing

<!--EXAMPLE:SIEVE-->

## GUESS: guess the number {#ex-guess}

A guessing game: the TI-74 picks a number from 1 to 100 and says whether
each guess is too high or too low. It shows how to read a number typed at
the keyboard, and how to make random numbers. It takes 256 bytes.

### Words

| Word | Stack | Does |
|----------------|---------------|------------------------------------------|
| `SEED` | -- addr | the random number generator's state |
| `RANDOM` | n -- 0..n-1 | a random number below n |
| `INBUF` | -- addr | 16 bytes for the typed answer |
| `ASK` | -- n | asks for a guess and reads it |
| `GAME` | -- | plays one game |

### Try it

The seed always starts at 1234, so the first game after loading always
has the same secret number:

```session fresh
INCLUDE 100.GUESS
GAME  «50↵» «25↵» «33↵»  → Guess 1-100?
                         → Too high
                         → Guess 1-100?
                         → Too low
                         → Guess 1-100?
                         → Got it in 3 tries
```

### How it works

`RANDOM` is a linear congruential generator: each call multiplies the
seed by 31421, adds 6927 and keeps the low 16 bits, which is what 16-bit
arithmetic does by itself. `U2/` halves the result to a positive number
from 0 to 32767, and `MOD` brings that into range. (The low bits of such
a generator repeat with a short period; the other examples use `UM* NIP`,
which takes the high bits instead, and is better.)

`ASK` shows its prompt, reads a line into `INBUF` with `ACCEPT`, and turns
the text into a number with `>NUMBER`, which works on double numbers: `0 0`
is the double to start from, and `D>S` makes the result a single number.
Anything after the digits is ignored, and a line with no digits gives 0.

`GAME` keeps the secret number and the count of tries on the stack. Each
time round it adds one to the count, asks, copies the secret up with
`2 PICK`, and compares; the loop ends when the two are equal.

### Listing

<!--EXAMPLE:GUESS-->

## LOG: writing a file {#ex-log}

`LOG` writes a five-line file on the drive and reads it back, as a first
look at Forth's file words. It takes 245 bytes. The file it writes,
`100.LOGDEMO`, is an ordinary TI-74 display file, which BASIC can read
with `INPUT #`.

### Words

| Word | Stack | Does |
|----------------|---------------|------------------------------------------|
| `LINE` | -- addr | a 40-byte buffer for reading |
| `>LINE` | n -- c-addr u | the text `reading n` |
| `WRITE-LOG` | -- | writes `reading 1`, `reading 4` ... `reading 25` |
| `SHOW-LOG` | -- | reads the file back and shows each line |

### Try it

Loading the file runs `WRITE-LOG` and `SHOW-LOG`:

```session fresh
INCLUDE 100.LOG  → reading 1
                 → reading 4
                 → reading 9
                 → reading 16
                 → reading 25
                 → log done
SHOW-LOG         → reading 1
                 → reading 4
                 → reading 9
                 → reading 16
                 → reading 25
```

### How it works

`WRITE-LOG` opens the file with `CREATE-FILE` (`W/O`: write only), which
makes a new file or empties an old one, and writes a line with
`WRITE-LINE` for each square. `THROW` turns any error code into an error,
so a missing drive stops the program with a message instead of going on
regardless. The file's id is kept on the return stack with `>R`, and
`R@` fetches it inside the loop.

`>LINE` builds its text with pictured numeric output: `<# #S` converts
the number, `HOLDS` puts `reading ` in front of it, and `#>` gives the
address and length of the result.

`SHOW-LOG` opens the file for reading and calls `READ-LINE` until it
gives a false flag at the end of the file. `READ-LINE` leaves the length
of the line read, a flag and an error code; `THROW` takes the error code,
`WHILE` the flag, and `LINE SWAP TYPE` shows the line.

Forth74 has one file open at a time. `LOG` runs while `INCLUDE` is still
reading `100.LOG`, so `INCLUDE` steps aside: when a program opens a file,
the file being included is closed, and it is opened again where it left
off when the program's file is closed.

### Listing

<!--EXAMPLE:LOG-->
