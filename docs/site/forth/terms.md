# Forth's terms

Forth has a vocabulary of its own for talking about itself, some of it
older than the terms other languages settled on. These are the terms the
standard, the books and these pages use, in alphabetical order.

Address unit
:   The unit memory is addressed in: a byte on almost every system,
    Forth74 included. `CELLS` and `CHARS` turn counts of cells and
    characters into address units.

ANS Forth, Forth 94
:   The American national standard for Forth, ANSI X3.215-1994, adopted
    by ISO in 1997. Forth-2012 replaced it. See [the
    standards](/forth/standards.html).

Body, parameter field
:   The part of a definition after its code field: a colon definition's
    list of words, a variable's cell, the space after a `CREATE`d word.
    `>BODY` turns an execution token into its address.

Branch
:   An entry in compiled code that sends the inner interpreter elsewhere
    in the list, unconditionally or if a flag is false. `IF`, `ELSE`,
    `UNTIL` and the other control words compile branches.

Block, screen
:   A unit of 1024 characters of storage, numbered, the way Forth kept
    source and data on disk before files; a block of source was shown as
    a *screen* of 16 lines of 64 characters. Forth74 uses files instead.

Cell
:   The size of a number on the data stack, and of the address of
    anything: 16 bits on the TI-74, 32 or 64 on desktop systems.

Code field
:   The part of a definition that says what kind of word it is: the
    address of, or a jump to, the code that runs it.

Code word, primitive
:   A word written in machine code rather than as a list of other words.
    Forth74's `+`, `DUP` and `@` are code words; `CODE` makes new ones.

Colon definition
:   A word defined with `:` and `;`, compiled as the list of the words it
    is made of.

Compile-only word
:   A word that makes sense only inside a definition, such as `IF` or
    `DO`; used at the prompt, it gives `Compile only` on Forth74.

Compiling state, interpreting state
:   The two states of the text interpreter: compiling, between `:` and
    `;`, it compiles the words it reads; interpreting, it runs them.
    `STATE` holds which; `[` and `]` switch between them.

Control-flow stack
:   Where the control words leave, while compiling, the addresses still
    to be filled in: `IF` leaves the place for `THEN` to fill.

Counted string
:   A string kept as a byte holding its length followed by its
    characters, as names are kept in the dictionary. `COUNT` turns its
    address into the address and length of the characters.

Data space
:   The memory a program can reserve and use, which in most Forths grows
    with the dictionary: `HERE`, `ALLOT` and `,` work on it.

Data stack, parameter stack
:   *The* stack: where words take their arguments and leave their
    results.

Defining word
:   A word that makes new words: `:`, `VARIABLE`, `CONSTANT`, `CREATE`,
    and any word made with `CREATE` and `DOES>`.

Deferred word
:   A word made with `DEFER` whose action is set, and can be changed, by
    `IS`.

Dictionary
:   The collection of all the words a system knows, with their names and
    definitions, searched by the text interpreter. See [inside a Forth
    system](/forth/inside.html).

Double, double-cell number
:   A number in two cells, 32 bits on the TI-74; the words for them start
    with `D`, `2` or `M`. Typed with a point at its end, as `100000.`.

`DOES>`
:   The word that ends the part of a defining word that makes a word and
    begins the part that the made word runs.

Execution token, xt
:   A single-cell value that stands for a word, as `'` and `[']` give
    and `EXECUTE` runs.

Factoring
:   Splitting a job into short words, each doing one thing. See [writing
    good Forth](/forth/style.html).

fig-Forth
:   The Forth Interest Group's model Forth of 1978, published as listings
    and carried to nearly every microprocessor of its day.

Flag
:   A number standing for true or false: 0 is false, and any other value
    is true, the comparisons giving -1, all bits set.

Float stack
:   The stack that holds floating-point numbers, separate from the data
    stack. Stack comments for it begin `F:`.

Header
:   The part of a definition that gives its name and links it to the
    definition before it.

`HERE`
:   The address of the next free place in data space, where the next
    definition or the next `,` will go.

Immediate word
:   A word that runs even while the interpreter is compiling. The control
    words are immediate; `IMMEDIATE` makes the latest word so.

Inner interpreter, `NEXT`
:   The few machine instructions that run threaded code, stepping from
    each word in a list to the next. Forth74's is nine instructions.

Input buffer, parse area, `>IN`
:   The line the text interpreter is working through, as `SOURCE` gives
    it, and the offset in it of the next character to read.

ior
:   An I/O result: what a file word returns, 0 for success or an error
    code to `THROW`.

Literal
:   A number compiled into a definition, pushed when the definition runs.
    `LITERAL` compiles the number on the stack.

Locals
:   Named values local to one run of a definition, made with `{:`.

Marker
:   A word made with `MARKER` that, run, removes itself and every word
    defined after it.

Metacompiler
:   A program that compiles a Forth system's own source into an image of
    a new system, often for another processor. Forth74 is metacompiled.

Name token, nt
:   A value that stands for a word's name in the dictionary, as
    `TRAVERSE-WORDLIST` passes them; `NAME>STRING` gives the name.

Native code
:   Machine code compiled from Forth definitions directly, rather than
    threaded code, as the larger commercial Forths make.

Outer interpreter, text interpreter
:   The loop that reads words, finds them in the dictionary, and runs or
    compiles them, or reads them as numbers.

Parsing word
:   A word that reads the input after it for itself, as `:`, `CREATE`,
    `'`, `."` and `(` do.

Pictured numeric output
:   Making a string from a number digit by digit, right to left, with
    `<#`, `#`, `#S`, `HOLD`, `SIGN` and `#>`.

Postfix, reverse Polish notation
:   Writing an operation after its operands, as `2 3 +`: Forth's
    notation, and that of HP's calculators.

Recognizer
:   A word that teaches the text interpreter a new kind of literal or
    name; proposed for the standard, and in Gforth 1.0.

Return stack
:   The stack that holds the way back from each word to the word that
    called it, and the parameters of `DO` loops. `>R`, `R>` and `R@`
    lend it to programs.

Search order, word list
:   In systems with several word lists, separate dictionaries, the order
    in which they are searched. Forth74 has one word list,
    `FORTH-WORDLIST`.

Stack effect, stack comment
:   What a word takes and leaves, written `( before -- after )` with the
    top of the stack on the right.

Standard system, standard program
:   A system that provides the words of the standard as it defines them,
    and a program that uses only those words in the ways it allows.

Threaded code
:   Code made of the addresses, or tokens, of the words to run, stepped
    through by the inner interpreter. Indirect, direct, subroutine and
    token threading are its kinds; Forth74 is direct-threaded.

`THROW` code
:   The number thrown by `THROW` and caught by `CATCH`: the standard's
    own errors are negative, such as -13 for a word not found.

Top of stack, TOS
:   The item on top of the data stack, the last put on; many Forths keep
    it in a register.

Vocabulary
:   An older name for a word list, from before the search-order words.

Word
:   A named definition in the dictionary, and so the unit of every Forth
    program; also a sequence of characters between spaces in the input.

Word set
:   A group of related words in the standard, such as Core,
    Floating-Point or File-Access, that a system can provide or not.
