# Forth

Forth is a programming language and, at the same time, the system you use
it in. Charles H. Moore built it up through the 1960s as his own working
tools, and it first stood complete in 1971, running a radio telescope at
Kitt Peak in Arizona. It has run telescopes, airports, couriers' hand-held
computers, the start-up firmware of workstations and Macintoshes, and
instruments on spacecraft, including the lander that came down on a
comet in 2014. It runs on the TI-74 with Forth74.

These pages are about Forth in general, the language that Forth74 is one
of many systems for. Every example in them is typed at an emulated TI-74
running Forth74, and what they show is what its display showed, so you
can try each one on a TI-74, or in [the emulator](/project/emulator.html).

```session fresh
: GREET ." Hello from Forth" ;
GREET                    → Hello from Forth
3 4 + 5 * .              → 35
: AVERAGE ( a b -- avg ) + 2/ ;
10 20 AVERAGE .          → 15
```

## The pages

```{=html}
<div class="guides">
<div class="guide"><h2><a href="/forth/what-is-forth.html">What Forth is</a></h2><p>Words, the stack, compiling as you type, a language you can extend, and what Forth is good and bad at.</p></div>
<div class="guide"><h2><a href="/forth/first-steps.html">First steps</a></h2><p>Numbers and the stack, arithmetic, defining words, decisions and loops: the core of the language.</p></div>
<div class="guide"><h2><a href="/forth/data.html">Data and memory</a></h2><p>Variables, values and constants, memory and arrays, characters and strings, number formatting, double numbers, floating point and structures.</p></div>
<div class="guide"><h2><a href="/forth/extending.html">Extending the language</a></h2><p>Words that make words, execution tokens, compiling words of your own, exceptions, locals, files and the dictionary.</p></div>
<div class="guide"><h2><a href="/forth/inside.html">Inside a Forth system</a></h2><p>The dictionary, the text interpreter, threaded code and the inner interpreter, and how a Forth builds itself.</p></div>
<div class="guide"><h2><a href="/forth/style.html">Writing good Forth</a></h2><p>Factoring, naming, stack comments, testing as you go, and the mistakes everybody makes.</p></div>
<div class="guide"><h2><a href="/forth/standards.html">The standards</a></h2><p>From fig-Forth and Forth-79 to ANS Forth and Forth-2012: what each settled, and the word sets.</p></div>
<div class="guide"><h2><a href="/forth/compared.html">Forth and other languages</a></h2><p>Forth beside BASIC on the TI-74, beside C and assembly language, RPN calculators, and the other stack languages.</p></div>
<div class="guide"><h2><a href="/forth/terms.html">Forth's terms</a></h2><p>The words Forth programmers use about Forth, from cell to xt, explained.</p></div>
<div class="guide"><h2><a href="/forth/resources.html">Learning more</a></h2><p>Books, the standard, Forth systems for other computers, and where Forth programmers meet.</p></div>
<div class="guide"><h2><a href="/manual/a-history-of-forth.html">A history of Forth</a></h2><p>From a card interpreter for satellite orbits in 1958 to Forth in silicon, in space and in firmware, in the manual's appendix.</p></div>
</div>
```

## Forth on the TI-74

Forth74 is a Forth-2012 system: it follows the current standard, so what
these pages say of standard Forth holds on the TI-74, and the few things
that are particular to Forth74, or to the TI-74, are said as they come.
Its cells are 16 bits, as on most small Forths, so a single number runs
from -32768 to 32767; its floating point is decimal, with sixteen
digits; and its files are on DockBus drives, named as `100.NAME`. [The
tutorial](/tutorial/index.html) teaches Forth on the TI-74 from the
start, and [the reference manual](/manual/index.html) describes every one
of Forth74's 372 words.
