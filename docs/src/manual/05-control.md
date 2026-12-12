# Definitions and control flow

## Colon definitions

A colon definition gives a name to a sequence of words:

```forth
: name ( stack comment )  words ... ;
```

The name can be up to 31 characters of anything but spaces. The stack
comment is optional but makes a definition much easier to use later. A
definition can use any word defined before it, and once defined it is used
exactly like the words in the ROM.

Defining a word again with the same name makes a new word; the old one
stays in the dictionary, and definitions compiled before still use it.
This makes it easy to correct a word, but remember to load again the words
that use it. While a word is being defined its own name cannot be found
yet, so a new definition can be written in terms of the old one; to call
the word itself, use `RECURSE`.

```session
: GREETING ." Hello" ;
: TWICE  GREETING SPACE GREETING ;
: GREETING ." Goodbye" ;
TWICE                    → Hello Hello
GREETING                 → Goodbye
```

## Choices

### IF ... ELSE ... THEN

`IF` takes a flag from the stack. If it is true (non-zero), the words up to
`ELSE` run; if it is false, the words after `ELSE` run. `THEN` ends the
choice, and `ELSE` and its part may be left out.

```session
: SIGN. ( n -- )  DUP 0< IF DROP ." negative" ELSE
  0= IF ." zero" ELSE ." positive" THEN THEN ;
-5 SIGN.                 → negative
0 SIGN.                  → zero
7 SIGN.                  → positive
```

A useful idiom is `?DUP IF`, which keeps a non-zero value for the `IF` part
and leaves nothing on the stack when it is zero.

### CASE

`CASE` chooses among several values. Each `OF` compares the value being
tested with the number before it; if they are equal, the words up to
`ENDOF` run and the rest is skipped. Words between the last `ENDOF` and
`ENDCASE` run when nothing matched, with the value still on the stack;
`ENDCASE` drops it.

```session
: DAY ( n -- )  CASE
  1 OF ." Monday" ENDOF  2 OF ." Tuesday" ENDOF
  3 OF ." Wednesday" ENDOF  ." Some other day" ENDCASE ;
2 DAY                    → Tuesday
9 DAY                    → Some other day
```

## Counted loops

`DO ... LOOP` repeats a part of a definition a set number of times. `DO`
takes the limit and the starting index, and `I` gives the current index. The
loop runs from the start up to the limit minus one.

```session
: COUNT5  5 0 DO I . LOOP ;
COUNT5                   → 0 1 2 3 4
: SQUARES  11 1 DO I DUP * . LOOP ;
SQUARES                  → 1 4 9 16 25 36 49 64 81 100
```

`+LOOP` adds a number of your choosing to the index instead of 1, and the
step may be negative; the loop ends when the index crosses the boundary
between the limit minus one and the limit. `?DO` is `DO` that skips the
loop altogether when the limit equals the start, which `DO` would instead
run 65536 times. `LEAVE` ends the loop at once, and `J` gives the index of
the next loop out.

```session
: EVENS  10 0 DO I . 2 +LOOP ;
EVENS                    → 0 2 4 6 8
: DOWN  0 10 DO I . -3 +LOOP ;
DOWN                     → 10 7 4 1
: STARS ( n -- ) 0 ?DO [CHAR] * EMIT LOOP ;
0 STARS 5 STARS          → *****
: TABLE  4 1 DO  4 1 DO I J * . LOOP  LOOP ;
TABLE                    → 1 2 3 2 4 6 3 6 9
: FIND7  100 0 DO I 7 = IF ." found" LEAVE THEN LOOP ;
FIND7                    → found
```

The loop's limit and index are kept on the return stack, so inside a loop,
anything put on the return stack must be taken off again before `LOOP`.
To leave the whole definition from inside a loop, use `UNLOOP` and then
`EXIT`.

## Indefinite loops

`BEGIN ... UNTIL` repeats until the flag before `UNTIL` is true.
`BEGIN ... WHILE ... REPEAT` tests in the middle: the loop goes on while the
flag before `WHILE` is true. `BEGIN ... AGAIN` repeats forever; it ends only
with `EXIT`, an error or BREAK.

```session
: HALVE ( n -- )  BEGIN DUP . 2/ DUP 0= UNTIL DROP ;
100 HALVE                → 100 50 25 12 6 3 1
: COLLATZ ( n -- steps )  0 SWAP BEGIN DUP 1 <> WHILE
  DUP 1 AND IF 3 * 1+ ELSE 2/ THEN SWAP 1+ SWAP REPEAT DROP ;
27 COLLATZ .             → 111
```

Every loop can be stopped with BREAK: Forth checks the keyboard every 256
times a loop goes round.

## Leaving a definition: EXIT

`EXIT` returns from the definition at once. Inside a `DO` loop it must come
after `UNLOOP`, which removes the loop's values from the return stack.

```session
: FIRST-DIV ( n -- d )  2 BEGIN 2DUP MOD 0= IF NIP EXIT THEN 1+ AGAIN ;
91 FIRST-DIV .           → 7
```

## Recursion

A word calls itself with `RECURSE`. The return stack's 128 cells limit how
deep the calls can go, to a few dozen levels for most words.

```session
: FACT ( n -- n! )  DUP 1 > IF DUP 1- RECURSE * THEN ;
7 FACT .                 → 5040
: FIB ( n -- f )  DUP 2 < IF EXIT THEN DUP 1- RECURSE SWAP 2 - RECURSE + ;
15 FIB .                 → 610
```
