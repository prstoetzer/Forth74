# The interpreter and the stacks

## How a line is read

Forth reads a command line from left to right, one word at a time. A word
is any run of characters without a space, so `2DUP`, `."` and `>R` are all
words, and `2 DUP` is two. For each word, Forth:

1. looks the name up in the dictionary, newest definitions first, without
   regard to case. If it is there, Forth runs it (or, inside a
   definition, compiles it);
2. otherwise tries to read it as a number, and pushes the number on the
   stack (or compiles it);
3. otherwise stops with an error: the word, then a question mark.

There is no other syntax. Even comments are words: `\` skips the rest of
the line and `(` skips up to the next `)`. Because `(` is a word, it must
be followed by a space.

## The data stack

The data stack is where words find their arguments and leave their
results. It holds 64 cells of 16 bits each. `.S` shows its depth and
contents, deepest first, and `DEPTH` counts the items.

```session
1 2 3 .S                 → <3> 1 2 3
DROP .S                  → <2> 1 2
SWAP .S                  → <2> 2 1
OVER .S                  → <3> 2 1 2
ROT .S                   → <3> 1 2 2
2DROP DROP DEPTH .       → 0
```

The words that rearrange the stack (`DUP DROP SWAP OVER ROT NIP TUCK PICK
ROLL` and their two-cell forms) are listed in section \ref{gl-stack}.
Keeping track of the stack is the main skill in Forth; it is easiest when
definitions are short and each has a stack comment.

Taking an item from an empty stack gives `Stack empty` and pushing a 65th
gives `Stack full`. Forth keeps the top of the stack in processor
registers for speed, and one consequence is that an empty stack is noticed
one word late: the word that took the missing item has already run.

```session
1 + .                    → 1 Stack empty
```

Here `+` added 1 to whatever was in the register, `.` displayed the result,
and only then was the stack found to be short.

## The return stack

The return stack holds the return addresses of the words being run, the
counts of `DO` loops and the locals of definitions that have them. It holds
128 cells. A definition may borrow it with `>R` (move an item from the data
stack), `R@` (copy it back) and `R>` (move it back), provided it returns
everything before it ends, and before the end of any `DO` loop it was
borrowed in.

```session
: 3DUP ( a b c -- a b c a b c )  >R 2DUP R@ -ROT R> ;
1 2 3 3DUP .S            → <6> 1 2 3 1 2 3
```

## The float stack

Floating-point numbers have a stack of their own, 16 entries deep, so they
never get in the way of integers. Float words take their arguments from it
and leave their results on it; words that mix the two, such as `F>S`, move
values between the stacks. `F.S` shows the float stack. Chapter
\ref{floating-point} has the details.

```session
1.5E0 2E0 F.S            → <2> 1.5 2.
F* F.                    → 3.
```

## Numbers

### Single and double numbers

A cell is 16 bits and holds a signed number from -32768 to 32767 or an
unsigned number from 0 to 65535; the same bits can be read either way. A
double number is 32 bits, two cells, and is typed with a point at the end.

```session
-1 .                     → -1
-1 U.                    → 65535
100000. D.               → 100000
70000 .                  → 4464
```

The last line shows that a number too big for a cell is not an error: the
interpreter keeps its low 16 bits. Use a double for numbers beyond the
range of a cell.

### Number bases

The number base, `BASE`, can be anything from 2 to 36. `DECIMAL` and `HEX`
set the two common ones; for others, store the base in `BASE`. A prefix
gives a number its base whatever `BASE` is: `$` for hexadecimal, `#` for
decimal and `%` for binary, with any minus sign after the prefix. A
character in single quotes is its character code.

```session
HEX FF . DECIMAL         → FF
$FF .                    → 255
%1010 .                  → 10
$-1F .                   → -31
'A' .                    → 65
2 BASE ! 1010 . DECIMAL  → 1010
```

`BASE` is kept with the dictionary. A program that changes it should put
it back, or the next numbers you type will be read in the wrong base.

### Floating-point numbers

When `BASE` is decimal, a number with an `E` is a floating-point number and
goes on the float stack: `1E0`, `1.5E3`, `-2.5e-3`, `6E`. A number with a
point but no `E` is not a float: a point at the end makes a double, and a
point anywhere else makes no number at all.

```session
1.5E3 F.                 → 1500.
6E F.                    → 6.
1.5 F.                   → 1.5 ?
```

### Summary

| Typed | Is |
|-------|----|
| `123` `-45` | a single number in the current base |
| `100000.` `-5.` | a double number |
| `$1F` `#99` `%101` `$-1F` | a number in base 16, 10, 2 |
| `'A'` | a character code (65) |
| `1E0` `2.5E-3` `6E` | a float (only when `BASE` is decimal) |

## Errors

When a word fails it *throws* an error code (chapter
\ref{errors-and-exceptions}). If nothing catches it, Forth:

1. shows a message on the display, such as `Stack empty`, `Divide by zero`
   or `FROB ?`;
2. empties the data stack, the float stack and the return stack, and closes
   any open file;
3. throws away a definition that was being compiled, giving its space back;
4. goes back to the command line.

An error in a file being loaded with `INCLUDE` is shown with the file's
line number first, as in `L12: FROB ?`. The messages are listed in appendix
\ref{error-messages}.

## Interpreting and compiling

Forth has two states. While *interpreting*, which is the normal state,
each word is run as it is read. `:` switches to *compiling*: from then on,
each word is added to the new definition instead of being run, and numbers
are compiled to be pushed when the definition runs. `;` ends the
definition and switches back. The variable `STATE` is true while
compiling.

A few words are *immediate*: they run even while compiling, because their
job is to compile something. `IF`, `DO`, `."` and `;` are immediate, and so
is `(`. Section \ref{immediate-and-compiling-words} shows how to write
words of this kind. Words that only make sense inside a definition, such as
`IF`, give `Compile only` when typed outside one.

```session
5 0 DO I . LOOP          → Compile only
: FIVE  5 0 DO I . LOOP ;
FIVE                     → 0 1 2 3 4
```
