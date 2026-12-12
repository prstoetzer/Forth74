# Text

## Strings

`S" text"` gives a string: two numbers on the stack, the address of its
first character and its length. `TYPE` shows a string given that way.

```session fresh
S" Hello" TYPE           → Hello
S" Hello" NIP .          → 5
: GREETING ( -- c-addr u )  S" Good morning" ;
GREETING TYPE            → Good morning
```

A character is a number, its ASCII code. `CHAR` gives the code of the
character after it, and `EMIT` shows a character given its code:

```session
CHAR A .                 → 65
72 EMIT 105 EMIT         → Hi
```

## Going through a string

A loop can look at each character of a string in turn. The idiom
`OVER + SWAP ?DO ... LOOP` runs `I` over the addresses of the characters,
and `I C@` fetches each one.

```session
: VOWEL? ( char -- flag )  32 OR  DUP [CHAR] a = OVER [CHAR] e = OR
  OVER [CHAR] i = OR OVER [CHAR] o = OR SWAP [CHAR] u = OR ;
: VOWELS ( c-addr u -- n )  0 -ROT OVER + SWAP ?DO I C@ VOWEL? IF 1+ THEN LOOP ;
S" Texas Instruments" VOWELS .   → 5
```

`32 OR` turns a capital letter into a small one, so `VOWEL?` counts both.

## Comparing strings

`COMPARE` compares two strings, and gives 0 if they are the same:

```session
: PASSWORD? ( c-addr u -- flag )  S" forth" COMPARE 0= ;
S" forth" PASSWORD? .    → -1
S" basic" PASSWORD? .    → 0
```

## Reading a line from the keyboard

`ACCEPT ( addr n -- len )` reads a line of up to n characters into memory,
with the TI-74's usual line editor, and gives its length. Here the line is
kept in a buffer of 20 bytes with its length in a variable:

```session
CREATE NAME 20 ALLOT
VARIABLE NAMELEN
: ASK  NAME 20 ACCEPT NAMELEN ! ;
: HELLO  ." Hello, " NAME NAMELEN @ TYPE ." !" ;
ASK  «Pat↵»
HELLO                    → Hello, Pat!
```

## Numbers from text

A number typed in answer to `ACCEPT` arrives as text. `NUMBER?` converts
text to a number the way Forth itself does: it gives the number and 1, or
just 0 if the text is not a number. `ABORT"` shows a message and stops the
program if the flag before it is true.

```session
: GETNUM ( -- n )  PAD 10 ACCEPT PAD SWAP NUMBER? 1 <> ABORT" not a number" ;
: DOUBLE-IT  GETNUM 2* . ;
DOUBLE-IT  «21↵»          → 42
DOUBLE-IT  «xyz↵»         → not a number
```

`PAD` is a scratch area of memory for short-lived text.

```{=latex}
\begin{tipbox}
```
1. Define `REVERSE ( c-addr u -- )` to show a string backwards.
2. Define `COUNT-CHAR ( c-addr u char -- n )` to count how many times a
   character appears in a string.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `S" TYPE` | strings |
| `CHAR [CHAR] EMIT` | characters |
| `C@` | fetch a character |
| `COMPARE` | compare strings |
| `ACCEPT PAD` | read a line |
| `NUMBER? ABORT"` | text to a number; stop with a message |
