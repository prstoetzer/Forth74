# Your own words

## Defining a word

A Forth program is made of new words, each defined in terms of words that
already exist. A definition starts with `:` (colon) and the new word's
name, and ends with `;` (semicolon). The words in between are not run but
*compiled*: they become the new word's meaning.

```session fresh
: SQUARE  DUP * ;
7 SQUARE .               → 49
12 SQUARE .              → 144
```

From now on `SQUARE` is a word like any other, and other definitions can
use it:

```session
: CUBE  DUP SQUARE * ;
3 CUBE .                 → 27
: SUM-OF-SQUARES ( a b -- a*a+b*b )  SQUARE SWAP SQUARE + ;
3 4 SUM-OF-SQUARES .     → 25
```

## Comments

A `(` starts a comment that runs to the next `)`, and a `\` makes the
rest of the line a comment. Both are words, so they need a space after
them. By custom, a definition begins with a *stack comment* that shows
what it takes and what it leaves, separated by `--`. `( a b -- a*a+b*b )`
says that `SUM-OF-SQUARES` takes two numbers and leaves one. Stack
comments make words much easier to use correctly, and they are worth
writing every time.

```forth
: AREA ( width height -- area )  * ;      \ of a rectangle
```

## Small words

The secret of good Forth is to keep definitions short: a line or two,
doing one thing, with a name that says what it does. Short words are easy
to test one at a time, and a long job then reads almost like English:

```session
: INCHES ( inches -- tenth-mm )  254 * ;
: FEET ( feet -- inches )  12 * ;
3 FEET INCHES .          → 9144
```

That is 3 feet in tenths of a millimetre.

## Changing your mind

If you define a word again, the new definition is used from then on, but
words already compiled keep using the old one:

```session
: GREET  ." Hello" ;
: TWICE  GREET SPACE GREET ;
: GREET  ." Goodbye" ;
TWICE                    → Hello Hello
GREET                    → Goodbye
```

`."` shows the text after it, up to the next `"`, when the word runs.
Lesson \ref{the-display} has more about it.

To see what a word is made of, use `SEE`. To see all the words in the
dictionary, newest first, use `WORDS` (BREAK stops the list, and
`-1 DWELL !` beforehand makes each display line wait for a key).

```session
SEE CUBE                 → : CUBE DUP SQUARE * EXIT
WORDS                    → GREET TWICE GREET FEET INCHES
                         → ...
```

## Removing words

`FORGET name` removes a word and every word defined after it. A neater way
is `MARKER`: `MARKER -WORK` makes a word `-WORK` that, when run, removes
itself and everything defined after it.

```session
MARKER -TEST
: JUNK  ." junk" ;
JUNK                     → junk
-TEST
JUNK                     → JUNK ?
```

`COLD` empties the dictionary altogether.

## Words stay put

The words you define stay in the TI-74's memory when you leave Forth with
`BYE` or switch off, and are there again next time, unless BASIC has been
used in between. Switch the TI-74 off in Forth and it comes back on in
Forth; leave with `BYE` first and it comes back on in BASIC. Lesson \ref{programs-in-files} shows how to keep them
safe on a drive.

```{=latex}
\begin{tipbox}
```
1. Define `TRIPLE ( n -- 3n )`.
2. Define `AVERAGE ( a b -- avg )`, the average of two numbers.
3. Define `C>F ( celsius -- fahrenheit )`, using `9 * 5 / 32 +`, and try
   it on 100 and on -40.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `: ;` | start and end a definition |
| `( \` | comments |
| `."` | show text (in a definition) |
| `SEE WORDS` | look at a word, list the dictionary |
| `FORGET MARKER COLD` | remove words |
