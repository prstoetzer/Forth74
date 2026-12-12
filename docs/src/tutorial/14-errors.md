# When things go wrong

## Reading the messages

Forth's error messages are short. The commonest:

| Message | Means |
|---------|-------|
| `FROB ?` | there is no word `FROB`: a typing mistake, or a word not yet defined |
| `Stack empty` | a word wanted more numbers than were on the stack |
| `Stack full` | more than 64 numbers on the stack: usually a loop that leaves one behind each time |
| `Compile only` | a word like `IF` or `."` used outside a definition |
| `Divide by zero` | what it says |
| `Control mismatch` | an `IF` without its `THEN`, a `DO` without its `LOOP`, and the like |
| `BREAK` | the BREAK key stopped the program |

After any error Forth empties the stacks, throws away a definition it was
in the middle of, and waits for the next line.

```session fresh
: BROKEN  IF ." yes" ;   → Control mismatch
BROKEN                   → BROKEN ?
```

The definition of `BROKEN` was thrown away, so there is no such word.

## Finding the trouble

When a word gives the wrong answer, try it on small numbers and look at the
stack with `.S` after each step. `.S` can also go inside a definition for a
while, to show the stack at that point:

```session
: AVERAGE ( a b -- avg )  + .S 2 / ;
10 20 AVERAGE .          → <1> 30 15
```

`SEE` shows what a definition was compiled into, which shows up a word
that means something other than you thought:

```session
SEE AVERAGE              → : AVERAGE + .S 2 / EXIT
```

One quirk to know: Forth keeps the top of the stack in the processor's
registers for speed, so an empty stack is only noticed after the word that
emptied it has run, and a wrong number may be shown first:

```session
1 + .                    → 1 Stack empty
```

## Catching errors

A program can deal with an error itself instead of stopping. `CATCH` runs
a word, given by its *execution token* (from `'` or `[']`), and leaves 0 if
all went well, or the error's number if not:

```session
: SAFE/ ( a b -- a/b )  ['] / CATCH IF 2DROP 0 THEN ;
10 2 SAFE/ .             → 5
10 0 SAFE/ .             → 0
```

`THROW` raises an error of your own: any number but 0 will do, and an
uncaught one shows as `Error` and the number. `ABORT"` is the simplest way
to stop with a message of your own:

```session
: CHECK ( n -- n )  DUP 0< ABORT" no negatives, please" ;
5 CHECK .                → 5
-5 CHECK .               → no negatives, please
```

```{=latex}
\begin{tipbox}
```
1. What is wrong with `: DOUBLE ( n -- 2n ) DUP + . ;`, if it is meant to
   leave its result on the stack?
2. Use `CATCH` to write `TRY ( xt -- )` that runs a word and shows `OK` or
   the error number.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `.S SEE` | look at the stack, look at a word |
| `CATCH THROW ['] '` | catch and raise errors; execution tokens |
| `ABORT"` | stop with a message |
