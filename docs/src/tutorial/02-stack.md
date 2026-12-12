# Working the stack

Arithmetic words take their numbers from the top of the stack, so a lot of
Forth is about getting the right numbers to the top in the right order. A
handful of words do this. Each picture below shows the stack before and
after the word, with the top of the stack at the top.

```{=latex}
\begin{center}
\stackop{5}{DUP}{5,5}\hspace{1.2cm}
\stackop{1,2}{DROP}{1}\hspace{1.2cm}
\stackop{1,2}{SWAP}{2,1}

\vspace{10pt}
\stackop{1,2}{OVER}{1,2,1}\hspace{1.2cm}
\stackop{1,2,3}{ROT}{2,3,1}
\end{center}
```

- `DUP` copies the top item.
- `DROP` throws the top item away.
- `SWAP` exchanges the top two items.
- `OVER` copies the second item to the top.
- `ROT` brings the third item to the top.

## DUP

`DUP` is the word to use when a number is needed twice. Squaring a number
means multiplying it by itself:

```session fresh
5 DUP * .                → 25
4 DUP DUP * + .          → 20
```

The second line works out 4 × 4 + 4: `DUP DUP` makes three copies of the 4,
`*` multiplies two of them, and `+` adds the third.

## SWAP, OVER and ROT

`SWAP` matters for the words where order counts, such as `-` and `/`:

```session
3 10 SWAP - .            → 7
1 2 SWAP .S              → <2> 2 1
2DROP
1 2 OVER .S              → <3> 1 2 1
DROP 2DROP
1 2 3 ROT .S             → <3> 2 3 1
DROP 2DROP
```

`2DROP` drops two items at once. There are other pair words, `2DUP` and
`2SWAP` among them, which treat the top two items as one.

Here is (a + b) × (a − b) for a = 7 and b = 3, which needs each number
twice:

```session
7 3 OVER OVER + ROT ROT - * .    → 40
```

`OVER OVER` copies both numbers, `+` adds the copies, and `ROT ROT` brings
the original 7 and 3 back to the top, above the sum, for the `-`.

## More stack words

| Word | Before | After |
|------|--------|-------|
| `NIP` | 1 2 | 2 |
| `TUCK` | 1 2 | 2 1 2 |
| `2DUP` | 1 2 | 1 2 1 2 |
| `-ROT` | 1 2 3 | 3 1 2 |
| `DEPTH` | 7 8 9 | 7 8 9 3 |

`DEPTH` counts the items on the stack. `OVER OVER` is the same as `2DUP`,
and `ROT ROT` the same as `-ROT`.

## Keep it simple

Juggling more than three items on the stack is hard to follow. When a
calculation needs many values at once, Forth programmers split it into
small words (the next lesson) or give the values names (lessons
\ref{variables-constants-and-values} and \ref{locals}).

```{=latex}
\begin{tipbox}
```
1. Using only `DUP SWAP OVER ROT DROP`, turn `1 2` into `1 2 1 2`.
2. Turn `1 2 3` into `3 2 1`.
3. Work out a² + b² for a = 3 and b = 4.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `DUP DROP SWAP OVER ROT` | the basic stack words |
| `NIP TUCK -ROT` | more stack words |
| `2DUP 2DROP 2SWAP` | the same for pairs of items |
| `DEPTH` | how many items are on the stack |
