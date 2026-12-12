# Variables, constants and values

The stack is for numbers on their way from one word to the next. A number
that has to be kept, such as a score or a setting, needs a name.

## Variables

`VARIABLE name` makes a variable. Using its name leaves its *address*, the
place in memory where its value is kept. `!` (store) puts a number there,
`@` (fetch) gets it back, and `?` shows it.

```session fresh
VARIABLE SCORE
10 SCORE !
SCORE @ .                → 10
5 SCORE +!
SCORE ?                  → 15
```

`+!` adds a number to a variable. A new variable starts at 0.

Here is a counter, with words to work it:

```session
VARIABLE COUNTER
: RESET  0 COUNTER ! ;
: TICK  1 COUNTER +! ;
RESET TICK TICK TICK
COUNTER ?                → 3
```

## Constants

A number that never changes is better as a `CONSTANT`, which gives the
number itself rather than an address:

```session
1760 CONSTANT YARDS/MILE
3 YARDS/MILE * .         → 5280
```

Constants make programs easier to read, and a value used in many places
can be changed in one.

## Values

A `VALUE` is a constant that can be changed, with `TO`. It is used without
`@`, which makes many programs tidier than with variables.

```session
20 VALUE TEMPERATURE
TEMPERATURE .            → 20
25 TO TEMPERATURE
TEMPERATURE .            → 25
```

## Where they live

Variables, constants and values are kept in the dictionary along with your
words, so they keep their values when you leave Forth, and `MARKER`,
`FORGET` and `COLD` remove them with the words defined after them.

```{=latex}
\begin{tipbox}
```
1. Make a variable `TOTAL` and a word `ADD ( n -- )` that adds n to it.
2. Make a value `BIGGEST`, starting at 0, and a word `NOTE ( n -- )` that
   remembers n in `BIGGEST` if it is bigger than the number there.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `VARIABLE @ ! +! ?` | variables |
| `CONSTANT` | a named number |
| `VALUE TO` | a named number that can change |
