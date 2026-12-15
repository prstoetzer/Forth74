# First steps

## Entering Forth

With the cartridge in place and the TI-74 switched on, type this at the
BASIC prompt and press ENTER:

```text
RUN "FORTH"
```

The display shows

```text
Forth74 2.3.3 cold 6110 free
```

which says that Forth has made a fresh, empty *dictionary* for the words
you will define, with 6110 bytes free for them. (Next time it will
probably say `warm`, because the TI-74 keeps its memory when switched
off.) There is no prompt: just start typing, and the banner gives way to
what you type.

Before going further, one warning. Forth and BASIC share the TI-74's
memory, so **save any BASIC program before entering Forth**: Forth keeps
its words where BASIC keeps its program, and BASIC finds an empty program
when you leave Forth with `BYE`.

## Numbers and the stack

Type a number and press ENTER:

```session fresh
5
```

Nothing seems to happen, but Forth has put the 5 on its *stack*, a pile of
numbers that every Forth word works with. The word `.` (a full stop,
pronounced "dot") takes the top number off the stack and shows it:

```session
.                        → 5
```

Now arithmetic. In Forth the numbers come first and the operation after
them:

```session
2 3 + .                  → 5
10 4 - .                 → 6
6 7 * .                  → 42
20 4 / .                 → 5
```

Read `2 3 + .` from left to right: 2 goes on the stack, then 3 on top of
it; `+` takes the two top numbers and puts back their sum, 5; and `.`
takes the 5 and shows it. Every word works this way, taking what it needs
from the top of the stack and leaving its result there.

## No brackets needed

In BASIC you write `PRINT (2+3)*4` and the brackets decide the order. In
Forth the order of the words *is* the order of the work, so brackets are
never needed:

```session
2 3 + 4 * .              → 20
2 3 4 * + .              → 14
```

The first line adds 2 and 3, then multiplies by 4: (2 + 3) × 4. The second
puts 2, 3 and 4 on the stack, multiplies the top two (3 × 4 = 12) and adds
the 2 that was waiting underneath: 2 + 3 × 4. This way of writing
arithmetic is called *postfix* or *Reverse Polish* notation, and anyone
who has used an HP calculator will know it.

## Whole numbers

Forth's basic numbers are whole numbers from -32768 to 32767. Division
gives a whole number too, and `MOD` gives the remainder:

```session
7 2 / .                  → 3
7 2 MOD .                → 1
-5 3 + .                 → -2
```

A result outside that range wraps around without any warning, because the
numbers are kept in 16 bits:

```session
30000 30000 + .          → -5536
```

Lesson \ref{bigger-numbers} shows how to work with bigger numbers, and
lesson \ref{floating-point} with decimals.

## Looking at the stack

The word `.S` shows what is on the stack, without changing it: first the
number of items in angle brackets, then the items, the top one last.

```session
1 2 3 .S                 → <3> 1 2 3
. . .                    → 3 2 1
```

The last number put on the stack is the first one taken off, which is why
`. . .` shows 3 2 1.

## When something goes wrong

If Forth meets a word it does not know, it shows the word with a question
mark, and forgets the rest of the line:

```session
2 3 PLUS .               → PLUS ?
```

After an error the stack is emptied, so you can simply type the line
again, correctly.

Names in Forth can be typed in upper or lower case: `mod` and `MOD` are the
same word. This tutorial uses capitals, as most Forth books do.

```{=latex}
\begin{tipbox}
```
1. Work out 12 × (7 − 3) in Forth.
2. What does `1 2 3 4 + * -` leave on the stack? Work it out, then try it
   with `.`.
3. Turn the BASIC line `PRINT (10+20)/(4-1)` into Forth.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `+ - * /` | add, subtract, multiply, divide |
| `MOD` | the remainder of a division |
| `.` | take the top number and show it |
| `.S` | show the stack |
