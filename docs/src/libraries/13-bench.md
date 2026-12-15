# Benchmarks {#benchmarks}

How much faster is Forth74 than the TI-74's BASIC? The `bench` folder
holds fourteen programs to answer that: each is a BASIC program in
`bench/basic` and a Forth74 word of the same name in `bench/FORTHBM`,
running the same algorithm, written as a programmer of each language
would write it. In Forth that means counters, flags and whole numbers in
cells, and floats wherever BASIC works with fractions; BASIC, which has
only floats, uses them for everything. Each program leaves its result,
and the results are compared, so that both are seen to do the same work.

| Benchmark | What it does |
|-----------|--------------|
| BM1--BM8 | the Rugg/Feldman benchmarks (*Kilobaud*, June 1977): BM1 an empty loop of 1000; BM2 a loop made with `IF`; BM3 and BM4 arithmetic in the loop; BM5 a subroutine call; BM6 an inner loop of five; BM7 storing into an array; BM8 powers, logarithms and sines, 100 times |
| SIEVE | the sieve of Eratosthenes to 500 (*BYTE*, September 1981, made smaller) |
| SAVAGE | Savage's benchmark: `A = TAN(ATN(EXP(LN(SQR(A*A))))) + 1`, 250 times, which tests the functions' accuracy too: A should be 251 |
| BUBBLE | a bubble sort of 100 numbers |
| QUEENS | all four solutions of six queens, by backtracking |
| PRIMES | the 168 primes below 1000, by trial division |
| STRS | builds a string of 50 letters one at a time, then reverses it (Forth74 with `STRINGS`) |

## The results in the emulator

`tools/bench.py` times both sides on the emulated TI-74 with TI's own
ROMs: it types each BASIC program and runs it, then starts Forth74,
loads `FORTHBM` and runs each word, counting the processor's cycles from
the ENTER that starts a program to the moment the TI-74 waits for a key
again. The emulator counts every cycle, but one thing about the TI-74's
speed is not known: how much slower the processor runs code from the
system ROM and the cartridge, which it reads through a clock divider,
than from its own internal ROM, which BASIC's arithmetic lives in. MAME
does not model the divider, and its author put the slowdown at about
four times. So the tool was run twice, at full speed and with slow
memory four times slower. A TI-74 has since been timed: a loop running
in the cartridge took 5.3 times as long as at full speed, so the figures
with slow memory are the nearer ones, and still on the short side.

At full speed:

| Benchmark | BASIC (s) | Forth74 (s) | Forth74 faster |
|-----------|----------:|------------:|---------------:|
| BM1 | 1.98 | 0.20 | 9.8 times |
| BM2 | 5.75 | 0.63 | 9.1 times |
| BM3 | 15.59 | 21.02 | 0.7 times |
| BM4 | 16.81 | 21.38 | 0.8 times |
| BM5 | 18.45 | 21.55 | 0.9 times |
| BM6 | 32.69 | 22.50 | 1.5 times |
| BM7 | 49.21 | 31.66 | 1.6 times |
| BM8 | 34.01 | 26.98 | 1.3 times |
| SIEVE | 8.96 | 1.42 | 6.3 times |
| SAVAGE | 184.54 | 130.54 | 1.4 times |
| BUBBLE | 80.64 | 9.33 | 8.6 times |
| QUEENS | 52.84 | 7.48 | 7.1 times |
| PRIMES | 184.15 | 25.59 | 7.2 times |
| STRS | 1.82 | 2.17 | 0.8 times |

With slow memory four times slower:

| Benchmark | BASIC (s) | Forth74 (s) | Forth74 faster |
|-----------|----------:|------------:|---------------:|
| BM1 | 4.31 | 0.79 | 5.4 times |
| BM2 | 12.19 | 2.50 | 4.9 times |
| BM3 | 30.06 | 84.03 | 0.4 times |
| BM4 | 29.56 | 85.48 | 0.3 times |
| BM5 | 33.27 | 86.16 | 0.4 times |
| BM6 | 62.92 | 89.97 | 0.7 times |
| BM7 | 99.39 | 126.47 | 0.8 times |
| BM8 | 36.19 | 107.85 | 0.3 times |
| SIEVE | 19.29 | 5.61 | 3.4 times |
| SAVAGE | 190.00 | 521.22 | 0.4 times |
| BUBBLE | 169.56 | 37.15 | 4.6 times |
| QUEENS | 109.92 | 29.63 | 3.7 times |
| PRIMES | 250.18 | 102.18 | 2.4 times |
| STRS | 3.39 | 8.62 | 0.4 times |

Both runs give every result right: BASIC's Savage ends at 250.9999999
and Forth74's at 251. Forth74's 16-digit floats against BASIC's
radix-100 arithmetic of 13 to 14 digits show there.

What the two tables agree on is the shape. Wherever the work is whole
numbers, loops, tests, arrays, sorting and searching, Forth74 is several
times faster than BASIC: five to ten times at full speed, two and a half
to five with slow memory. Where the work is floating point, the two are
close at full speed and BASIC is faster with slow memory, because
BASIC's arithmetic runs from the processor's own fast ROM while
Forth74's runs from the cartridge; Forth74 carries more digits, too.
The same goes for strings, which BASIC handles in its own machine code
and Forth74 here through a library written in Forth. So a program for
the TI-74 gains most from Forth74 when it can keep its numbers whole:
counting, scaling to integers, and leaving floats for where fractions
are needed.

## On a real TI-74

The columns for a real TI-74 are left to be filled in, with a stopwatch.
Type each BASIC program from `bench/basic` (they are short), `RUN` it,
and time it from ENTER to the return of the prompt; then check the
result with `PRINT` and the variable the table below names. For Forth74,
copy `lib/STRINGS` and `bench/FORTHBM` to the drive, `INCLUDE 100.STRINGS`
and `INCLUDE 100.FORTHBM`, and time each word from ENTER until its
result shows, with the word that shows it after it, as `BM1 .`. The
short ones are best timed a few times over and averaged.

| Benchmark | BASIC check | Forth74 | Result |
|-----------|-------------|---------|--------|
| BM1 | `PRINT K` | `BM1 .` | 1001 |
| BM2 | `PRINT K` | `BM2 .` | 1000 |
| BM3 | `PRINT K;A` | `BM3 . A F@ F.` | 1000 1000 |
| BM4 | `PRINT K;A` | `BM4 . A F@ F.` | 1000 1499 |
| BM5 | `PRINT K;A` | `BM5 . A F@ F.` | 1000 1499 |
| BM6 | `PRINT K;A` | `BM6 . A F@ F.` | 1000 1499 |
| BM7 | `PRINT K;M(5)` | `BM7 . M 5 FLOATS + F@ F.` | 1000 1499 |
| BM8 | `PRINT K;C` | `BM8 . C F@ F.` | 100 -.5063656411 |
| SIEVE | `PRINT N` | `SIEVE .` | 95 |
| SAVAGE | `PRINT A` | `SAVAGE F.` | 251 |
| BUBBLE | `PRINT A(1);A(100)` | `BUBBLE SWAP . .` | 2 984 |
| QUEENS | `PRINT S` | `QUEENS .` | 4 |
| PRIMES | `PRINT C` | `PRIMES .` | 168 |
| STRS | `PRINT C$` | `STRS TYPE` | YXWVUTSRQP |

and the times, to fill in:

| Benchmark | BASIC on a TI-74 (s) | Forth74 on a TI-74 (s) | Forth74 faster |
|-----------|---:|---:|---:|
| BM1 | | | |
| BM2 | | | |
| BM3 | | | |
| BM4 | | | |
| BM5 | | | |
| BM6 | | | |
| BM7 | | | |
| BM8 | | | |
| SIEVE | | | |
| SAVAGE | | | |
| BUBBLE | | | |
| QUEENS | | | |
| PRIMES | | | |
| STRS | | | |

The last column is the answer the emulator cannot give; the
seconds themselves also settle the speed of the TI-74's slow memory,
which the reference manual and the developer's guide still list as
unknown. `python3 tools/bench.py --roms DIR --markdown table.md` repeats
the emulator's side, with `--slow 4` for the second table.
