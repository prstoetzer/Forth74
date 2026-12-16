# Forth and other languages

Forth is easier to place beside the languages it resembles, and those it
does not. This page compares it with the TI-74's own BASIC, with C and
assembly language, with the stack-based calculators many people met
first, and with the languages that have Forth's ideas in them.

## Forth and BASIC on the TI-74

The TI-74's BASIC is a good one: structured enough, with fast decimal
arithmetic and string handling built into the TI-74's own ROMs. It keeps
a program as numbered lines, and interprets each line again every time
it runs. Forth74 compiles each
word once into threaded code and runs that, so on whole numbers, loops,
tests and arrays it runs five to ten times faster than BASIC on the same
TI-74. On floating point the two come out close, since BASIC's arithmetic
runs from the processor's fast internal ROM while Forth74's runs from the
cartridge, and Forth74 carries 16 digits to BASIC's 13 or 14. [The
benchmarks](/libraries/benchmarks.html) time fourteen programs written
both ways.

The same small job in both, the sum of the squares from 1 to 100:

```text
100 S=0
110 FOR I=1 TO 100
120 S=S+I*I
130 NEXT I
140 PRINT S
```

```session fresh
: SUM-SQUARES ( -- d ) 0. 101 1 DO I DUP M* D+ LOOP ;
SUM-SQUARES D.           → 338350
```

The answer is larger than a 16-bit cell holds, so the Forth word keeps
it as a double: Forth makes the programmer choose the size of each
number, where BASIC's numbers are all floating point. BASIC names its
variables and Forth passes numbers on the stack; BASIC's `GOTO` and line
numbers give way to Forth's words and structured loops; and BASIC's
program is fixed when it runs, where a Forth program adds to the
language it runs in. BASIC is the easier to read at first sight, and
Forth the easier to grow.

## Forth and C

C and Forth were both made for programming close to the machine, and
share a view of memory as addresses and bytes with little to protect
them. The difference is in how the program is made. A C program is
written, compiled on a computer with a compiler and libraries, and the
result loaded onto the machine; a Forth program is typed to the machine
itself, compiled there as each word is defined, and tried at once. C
checks types when it compiles and Forth checks nothing, so Forth catches
fewer mistakes before a program runs, and more of them by being tried
as it is written. C is portable by its compilers, Forth by its standard
and by being small enough to move. On a desktop computer C and its
descendants win on libraries and on programmers; on a small processor
with a terminal attached, Forth gives a complete environment where C
gives only its output.

## Forth and assembly language

Forth is often described as a high-level assembly language, and on a
small machine it plays that part. Its words are close to the
processor's operations, it reads and writes any address, and the step
from a Forth word to a machine-code word is short: Forth74's `CODE`
builds a word from machine code, and its assembler, `ASM`, turns
TMS7000 assembly language into such words on the TI-74 itself. A program
can be written in Forth, measured, and have only its innermost words
rewritten in machine code; [the assembly language guide](/asm/index.html)
shows the method. Where assembly language gives every instruction its
line, Forth gives structured control, named words and interaction. The
price is speed: on the TI-74, machine code does the same work 9 to 40
times faster than Forth74, which is why the innermost words are the ones
worth rewriting.

## Forth and calculators

Anyone who has used one of Hewlett-Packard's calculators knows postfix
already: `2 ENTER 3 +`. HP's calculators keep a stack of four registers,
named X, Y, Z and T, and their keystroke programs are sequences of the
same operations. Forth's stack is the same idea without the limit of
four, and its words are the keystrokes, named and extended. HP's later
calculators went further: RPL, the language of the HP-28C of 1986 and of
the HP-48 and its successors, joins Forth's threaded interpretation to
ideas from Lisp, and its name stands for Reverse Polish Lisp. The TI-74,
for its part, is an algebraic machine, with BASIC; Forth74 brings postfix
to it.

```session
2 3 + 4 * .              → 20
3 DUP * 4 DUP * + .      → 25
```

## The family of stack languages

Forth is the best-known member of a family of languages in which a
program is a sequence of words passing values on a stack, the
*concatenative* languages, so called because joining two programs end to
end composes them. PostScript, the language of laser printers and the
ancestor of PDF, is a stack language of the same postfix style, with
dictionaries of its own. Joy and Factor are concatenative languages that
take the idea toward functional programming, with quotations, blocks of
code passed on the stack as values. Bitcoin's transaction scripts are a
small Forth-like language, deliberately without loops. And stack
machines sit inside many other systems: the Java virtual machine and
WebAssembly are both defined as stack machines, though their code is
written by compilers rather than by people.

## Forth, Lisp and Smalltalk

In spirit Forth's nearest relations are Lisp and Smalltalk, which also
grow a running system interactively rather than build a program apart
from it. Like Lisp's macros, Forth's immediate words let a program
extend the language's syntax, and like a Smalltalk image, a Forth
dictionary can be saved and brought back whole, as Forth74's `SAVE` and
`OLD` do. Where Lisp and Smalltalk give the programmer a rich and safe
world of objects, collected when no longer used, Forth gives a small,
bare one: the machine itself, and the words to talk to it.
