# Making decisions

## Comparisons and flags

A comparison takes two numbers and leaves a *flag*: -1 for true and 0 for
false.

```session fresh
5 3 > .                  → -1
5 3 < .                  → 0
5 5 = .                  → -1
5 0= .  0 0= .           → 0 -1
```

`0=` tests for zero, and also turns a flag around: true becomes false and
false true. `<>` means "not equal", `0<` "negative" and `0>` "positive".
Forth has no `<=` or `>=`; write `> 0=` for "not greater than", or use
`WITHIN`, which tests whether a number lies in a range (the low end
included, the high end not):

```session
15 13 20 WITHIN .        → -1
20 13 20 WITHIN .        → 0
```

## IF ... THEN

Inside a definition, `IF` takes a flag from the stack. If the flag is true,
the words between `IF` and `THEN` run; if it is false, they are skipped.

```session
: ?NEGATIVE ( n -- )  0< IF ." negative" THEN ;
-5 ?NEGATIVE             → negative
5 ?NEGATIVE
```

`THEN` may look odd to a BASIC programmer: in Forth it simply marks the
end of the `IF`. Read it as "and then carry on".

## IF ... ELSE ... THEN

`ELSE` gives the words to run when the flag is false:

```session
: .PARITY ( n -- )  2 MOD 0= IF ." even" ELSE ." odd" THEN ;
4 .PARITY                → even
7 .PARITY                → odd
```

An `IF` can do arithmetic as well as show things. This word makes a
number positive:

```session
: MYABS ( n -- u )  DUP 0< IF NEGATE THEN ;
-7 MYABS .  7 MYABS .    → 7 7
```

`NEGATE` changes the sign of a number. (Forth already has this word, as
`ABS`.)

`IF`, `ELSE` and `THEN` can only be used inside a definition. Typed on
their own they give `Compile only`.

## Combining conditions

Because true is -1, all bits set, flags can be combined with `AND` and
`OR`:

```session
: TEEN? ( age -- flag )  DUP 12 > SWAP 20 < AND ;
15 TEEN? .  25 TEEN? .   → -1 0
```

A word whose name ends in `?` usually leaves a flag, by custom.

## CASE

When there are several possibilities, `CASE` is clearer than a nest of
`IF`s. Each `OF` compares the number being tested with the one before it,
and if they are equal runs the words up to `ENDOF`. Words before
`ENDCASE` run when nothing matched.

```session
: BAND ( mhz -- )  CASE
    7 OF ." 40 m" ENDOF
   14 OF ." 20 m" ENDOF
   21 OF ." 15 m" ENDOF
   ." not a band I know"  ENDCASE ;
14 BAND                  → 20 m
10 BAND                  → not a band I know
```

```{=latex}
\begin{tipbox}
```
1. Define `MAX3 ( a b c -- largest )`. (Forth has `MAX ( a b -- larger )`.)
2. Define `.SIGN ( n -- )` to show `+`, `-` or `0`.
3. A year is a leap year if it divides by 4, except that years dividing by
   100 are not, except that years dividing by 400 are. Define
   `LEAP? ( year -- flag )` and try it on 2024, 1900 and 2000.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `= <> < > 0= 0< 0> WITHIN` | comparisons |
| `AND OR` | combine flags |
| `IF ELSE THEN` | choose |
| `CASE OF ENDOF ENDCASE` | choose among several |
| `NEGATE ABS MAX MIN` | sign, size |
