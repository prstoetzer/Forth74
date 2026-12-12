# Errors and exceptions

## What an error does

Every error in Forth74 is an *exception*: the word that finds the problem
calls `THROW` with a negative number that says what went wrong. If nothing
catches it, Forth shows the error's message, empties the stacks, closes any
open file, discards a half-finished definition and goes back to the command
line (section \ref{errors}). Appendix \ref{error-messages} lists the codes
and their messages.

## CATCH and THROW

`CATCH ( xt -- 0 | n )` runs the word whose execution token it is given.
If the word finishes normally, `CATCH` leaves 0. If the word, or anything
it calls, throws n, `CATCH` stops it, puts the data stack, the float stack,
the return stack and the locals back to the depths they had, and leaves n.
The items the word was given are still on the stack in that case, but their
values may have changed, so they should be dropped.

```session
: SAFE/ ( n1 n2 -- n3 )  ['] / CATCH IF 2DROP 0 THEN ;
10 2 SAFE/ .             → 5
10 0 SAFE/ .             → 0
```

`THROW ( n -- )` does nothing if n is 0, so a word can pass on the result
of an operation that leaves 0 for success, such as the file words' ior:
`OPEN-FILE THROW`. Codes from -1 to -255 belong to the standard, -256 to
-4095 to the system, and any others are free for programs.

```session
: IN-BAND? ( khz -- khz )  DUP 14000 14350 WITHIN 0= IF -1000 THROW THEN ;
14070 IN-BAND? .         → 14070
7040 IN-BAND? .          → Error -1000
```

A code with no message of its own shows as `Error n`.

## ABORT and ABORT"

`ABORT` throws -1, which returns to the command line without a message.
`ABORT" text"` in a definition takes a flag; if it is true, it shows the
text and aborts.

```session
: CHECK ( n -- n )  DUP 0< ABORT" negative!" ;
5 CHECK .                → 5
-5 CHECK .               → negative!
```

## Catching BREAK

BREAK is code -28, and it can be caught like any other. A program that has
something to tidy up when it is stopped, such as an open file or a changed
`DWELL`, can run its main word under `CATCH`, tidy up, and pass the code on
with `THROW`:

```forth
: RUN-LOGGER  ( -- )
   ['] LOGGER CATCH        \ run until BREAK or an error
   CLOSE-LOG               \ always close the file
   THROW ;                 \ then report what stopped it
```

## The return stack after an error

After an uncaught error the return stack is empty, so words that use `>R`
need not worry about leaving it unbalanced. Inside a `CATCH`, the return
stack is put back as it was when `CATCH` began.
