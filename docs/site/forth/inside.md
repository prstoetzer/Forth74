# Inside a Forth system

A Forth system is small enough to understand completely, and Forth
programmers usually do: knowing how the dictionary, the interpreter and
the compiler work explains why the language behaves as it does, and how
to extend it. This page describes the parts every Forth has, with
Forth74's way of doing each, and the examples show the machinery from the
keyboard.

```{=html}
<div class="diagram parts">
<div class="part"><strong>Text interpreter</strong><span>reads a line, finds each word, runs it or compiles it</span></div>
<div class="part"><strong>Dictionary</strong><span>the words, newest first: names, and code or lists of other words</span></div>
<div class="part"><strong>Inner interpreter</strong><span>runs a compiled word by walking its list of words</span></div>
<div class="part"><strong>Data stack</strong><span>numbers passed between words</span></div>
<div class="part"><strong>Return stack</strong><span>the way back from each word; loop indexes</span></div>
<div class="part"><strong>Float stack</strong><span>floating-point numbers, apart</span></div>
</div>
```

## The dictionary

The dictionary is a linked list of definitions laid end to end in
memory, growing upward from the bottom of the space it is given. Each
definition starts with a *header*: a link to the definition before it,
the length of the name with a few flag bits, and the name itself. After
the header comes the *code field*, which says what kind of word this is,
and after that the *parameter field* or *body*, which holds what the
word needs: the list of words a colon definition runs, the number a
constant gives, the space a variable or a `CREATE`d word has.

```{=html}
<div class="diagram entry">
<div class="cellrow">
<div class="cellbox"><b>link</b><span>2 bytes</span></div>
<div class="cellbox"><b>count</b><span>length and flags</span></div>
<div class="cellbox wide"><b>name</b><span>S Q U A R E</span></div>
<div class="cellbox"><b>code field</b><span>what kind of word</span></div>
<div class="cellbox wide"><b>body</b><span>DUP &middot; * &middot; EXIT</span></div>
</div>
<p class="diagram-note">A colon definition in Forth74's dictionary. The count byte holds the name's length in its low five bits, and the flags above them: immediate, hidden while being defined, and a marker for a loaded file.</p>
</div>
```

To find a word, the interpreter starts from the newest definition and
follows the links back until a name matches, which is why a definition
made again hides the older one, and why `MARKER` can take away a whole
group of definitions by cutting the list. Forth74 keeps its 372 built-in
words in the cartridge, where a lookup goes through a hash table of 64
buckets that the assembler builds, so only a handful of names are
compared; your words, in the TI-74's memory, are found by following the
links. `HERE` is the end of the dictionary, where the next definition
will go, and `>BODY` turns a word's execution token into the address of
its body:

```session fresh
HERE 10 ALLOT HERE SWAP - . → 10
CREATE SLOT 5 ,
' SLOT >BODY SLOT = .    → -1
SLOT @ .                 → 5
```

## The text interpreter

The *outer interpreter*, or text interpreter, is the loop you talk to.
It takes the next word from the input, separated by spaces, and looks it
up. If the word is found, the interpreter runs it, or, while compiling,
compiles it; if not, it tries to read it as a number, in the current
`BASE`, and puts it on the stack or compiles it as a literal; if that
fails too, it is an error. At the end of the line it asks for the next.
That is the whole of Forth's syntax: there is no grammar beyond words
and spaces, and every other rule, from comments to strings to control
structures, is made by words that read ahead in the input themselves.

```session
: .STATE ( -- ) STATE @ . ; IMMEDIATE
.STATE                   → 0
: TEST .STATE ;          → -1
SOURCE TYPE              → SOURCE TYPE
```

`STATE` is the variable that says whether the interpreter is compiling:
`.STATE` is immediate, so it runs even inside a definition, and there it
finds `STATE` true. The input is a buffer, `SOURCE`, with `>IN` the
offset of the next character to read: words that read ahead, as `."`,
`(` and `:` do, move `>IN` along. The input can be the keyboard, a line
of a file being loaded with `INCLUDE`, or a string given to `EVALUATE`,
and the interpreter does not mind which.

## Compiling

`:` reads a name, makes a header for it, hidden until the definition is
complete so that a word can be redefined in terms of its old self, and
sets `STATE` to compile. From then on each word found is compiled: its
execution token is added to the body of the word being made. A number is
compiled as a *literal*, a special word that pushes the number following
it in the body. `;` compiles `EXIT`, which returns to the word that
called this one, shows the new name, and sets `STATE` back to
interpreting.

Control structures are compiled by immediate words. `IF` compiles a
*conditional branch* with no destination yet, and leaves the address of
that destination on a stack at compile time; `ELSE` compiles an
unconditional branch, and fills in `IF`'s destination with the place
after it; `THEN` fills in the last one left open. Loops do the same
backwards: `BEGIN` remembers where the loop starts, and `UNTIL` compiles
a branch back to it. `SEE` shows a compiled body as the words in it, and
the branches as they were compiled:

```session fresh
: CLAMP ( n -- n' ) DUP 0< IF DROP 0 THEN 100 MIN ;
-5 CLAMP . 50 CLAMP . 500 CLAMP . → 0 50 100
SEE CLAMP                → : CLAMP DUP 0< ?BRANCH $222B
                         → DROP 0 100 MIN ;
```

`IF` compiled `?BRANCH`, which takes a flag and, if it is false, jumps to
the address after it: the place where `THEN` left the code, before
`100`. `THEN` itself compiled nothing.

Since the compiler is nothing but the text interpreter in its other
state, together with these immediate words, a program can extend it with
words of its own: [extending the language](/forth/extending.html) shows
how.

## Threaded code and the inner interpreter

A compiled colon definition is a list of the words it calls. Running it
means running each word in turn, and the small piece of code that steps
along the list is the *inner interpreter*, traditionally called `NEXT`.
It keeps an *instruction pointer*, the place in the list it has reached,
and each `NEXT` takes the next entry, moves the pointer on, and jumps to
the code of the word the entry names. A colon definition's own code,
`DOCOL` or *enter*, pushes the instruction pointer on the return stack
and starts on the new list; `EXIT` pops it back. This is *threaded
code*: the program is threaded together from its words, and there are
several ways to do it.

| Threading | What a list holds | How NEXT reaches the code |
|-----------|-------------------|---------------------------|
| Indirect | addresses of words' code fields | reads the code field, which holds the address of the code, and jumps there |
| Direct | addresses of code fields | jumps to the code field itself, which is machine code: the code of a code word, or a jump to `DOCOL` |
| Subroutine | calls in machine code | there is no `NEXT`: each entry is a machine call |
| Token | small numbers | looks each number up in a table of addresses |

Indirect threading, the classic arrangement of the 1970s and of
fig-Forth, is the simplest to move to a new processor. Direct threading
saves a memory access per word. Subroutine threading lets the processor
do the work, and opens the way to *native code* compilers, which inline
short words and keep the top of the stack in registers; the commercial
Forths for desktop computers work that way, and come close to the speed
of compiled languages. Token threading packs code tightest, much as Open
Firmware's FCode packs words into single bytes. Forth74 is direct-threaded, with the top of the data stack
kept in registers of the TMS7000: its `NEXT` is nine instructions,
77 cycles of the processor.

## Words that make words

`CREATE` makes a header whose code field pushes the address of the body.
`DOES>`, compiled into a defining word, marks where the defining word's
own part ends and the made words' part begins. When the defining word
runs, `DOES>` changes the code field of the word just created, so that
the word, when it runs, pushes its body's address and then runs the code
that followed `DOES>`. Every word made by the same defining word shares
that code, and has a body of its own: a constant is a body holding a
number, with `@` as its code.

```session
: CONSTANT2 ( n "name" -- ) CREATE , DOES> @ ;
7 CONSTANT2 SEVEN
SEVEN .  ' SEVEN >BODY @ . → 7 7
```

## The stacks

The data stack and the return stack are areas of memory with a pointer
to the top of each, usually kept in registers; many Forths keep the top
item of the data stack itself in a register, which saves memory
accesses on almost every word. The return stack holds each word's way
back while it calls another, a `DO` loop's index and limit, and the
values a program parks there with `>R`, which is why a program must take
off whatever it put on before the word ends or the loop goes round. A
third stack holds floating-point numbers in most Forths with floating
point, and the standard has required it to be separate since 2012.

On a small machine the stacks are small. The TI-74 has 8 KB of memory in
all, and Forth74's stacks have room for the nesting of ordinary programs,
but a deeply recursive word will reach the end of the return stack.

## How a Forth is built

A Forth is mostly written in Forth. A core of a few dozen words, `+`,
`@`, `!`, `DUP`, the branches, `NEXT` and the like, is written in the
processor's machine code; everything else, including the interpreter
and the compiler, is colon definitions built on that core. Moving a
Forth to a new processor means rewriting the core, and Moore did it in
about two weeks a processor.

Building a Forth that is itself written in Forth is done by
*metacompilation*: a Forth, or another program, compiles the new
system's source into an image of its dictionary, laid out for the
target machine, ready to be put into its memory. Forth74 is built that
way: its core is TMS7000 assembly language, assembled by the project's
own cross-assembler, and its high-level words are Forth source,
metacompiled into the cartridge image with the code words, the
dictionary's hash table and the floating-point tables, all in 32 KB. [The
manual's appendix on how Forth74 works](/manual/how-forth74-works.html)
gives the details: its registers, its floating-point engine and its
locals.
