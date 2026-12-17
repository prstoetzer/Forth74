```{=html}
<div class="hero"><div class="hero-inner">
<h1>Forth74</h1>
<p class="tag">A complete Forth system on a cartridge for the Texas Instruments TI&#8209;74 BASICALC: an interpreter and compiler, sixteen-digit floating point, files, machine code, and the guides to all of it.</p>
```

```lcd
Forth74 {{CART}} cold 6110 free
```

```{=html}
<div class="buttons">
<a class="btn" href="/getting-started.html">Get started</a>
<a class="btn alt" href="/emulator/index.html">Try it here</a>
<a class="btn alt" href="/documentation.html">Read the guides</a>
<a class="btn alt" href="/forth/index.html">What is Forth?</a>
<a class="btn alt" href="/downloads.html">Download</a>
</div>
<p class="version">Version {{VERSION}}, {{DATE}} &middot; <a href="/project/releases.html">What each release brought</a> &middot; free software under the MIT License</p>
</div></div>
```

Plug the cartridge into a TI-74, type `RUN "FORTH"` at the BASIC prompt,
and the pocket computer becomes an interactive Forth machine. You type a
word and it runs at once; you define a new word and it is compiled as you
press ENTER, ready to run and to build the next word on. It all fits in
the cartridge's 32 KB, with 6110 bytes of the TI-74's memory free for
your own words.

```session fresh
: SQ DUP * ;
7 SQ .                    → 49
2E0 FSQRT F.              → 1.414213562
PI 4E0 F/ FSIN F.         → 0.7071067812
: COUNTDOWN 0 SWAP DO I . -1 +LOOP ;
5 COUNTDOWN               → 5 4 3 2 1 0
```

```{=html}
<div class="features">
<div class="feature"><h3>A whole Forth</h3><p>372 words: all of the Forth-2012 Core, Core Extension, Double, Exception and Locals word sets, and the parts of Facility, File, String and Programming-Tools that make sense on the machine. <a href="/manual/index.html">The manual</a> describes every one.</p></div>
<div class="feature"><h3>Sixteen-digit decimals</h3><p>Floating point on a stack of its own, correctly rounded, with the sines, logarithms, powers and hyperbolic functions of the Forth-2012 Floating-Point word set. Decimal, as BASIC's is, so 0.1 is exact.</p></div>
<div class="feature"><h3>Files and devices</h3><p>Source files load from a DockBus drive (a HEXTIr's SD card or a BackPack drive), the whole dictionary saves to a file, and the same words drive printers, serial ports, modems and clocks.</p></div>
<div class="feature"><h3>Machine code</h3><p>Every address within reach, machine-code subroutines called with their registers, words written in TMS7000 code, and an assembler and a monitor that run on the TI&#8209;74 itself.</p></div>
<div class="feature"><h3>35 libraries</h3><p>Strings and arrays, a formula evaluator, a source editor, mathematics, pictures on the display, dates and a real-time clock, finance and business, checked backups, and the TMS7000's mnemonics.</p></div>
<div class="feature"><h3>38 applications</h3><p>A satellite tracker that predicts passes and corrects for Doppler, with elements keyed in on the TI&#8209;74 from GP data, an orbit analyser and viewer, OSCARLOCATOR crossings, MINIMUF, a sky almanac, an equation solver, scientific and programmer's calculators, a radio log, an appointment book, financial calculators, health and fitness logs, a password vault, disk commands, games, an assembler, a monitor, and tools for the TI&#8209;99/4A.</p></div>
<div class="feature"><h3>Ten guides</h3><p>A reference manual, a tutorial, the example programs, the libraries and applications, assembly language, cartridge programming, a developer's guide and a technical reference to the TI&#8209;74 itself, here and as PDFs.</p></div>
<div class="feature"><h3>Tested, and open</h3><p>Thousands of tests run each release, under a model of the TI&#8209;74's system and under TI's own ROMs, and every example in the guides is checked against the cartridge. Running on a TI&#8209;74 since December 2026. <a href="/project/how-it-was-made.html">How it was made</a>.</p></div>
</div>
```

## On the display

The TI-74 shows one line of 31 characters, each a matrix of 5 by 7
dots, and eight of the characters can be drawn by a program. The
applications make the most of it. These pictures are the display as the
emulated TI-74 left it, running the programs:

```{=html}
<div class="gallery">
```

```screen
INCLUDE 100.FORMULA
INCLUDE 100.LCD
INCLUDE 100.CANVAS
INCLUDE 100.GRAPH
GRAPH
G
```

```screen
INCLUDE 100.SATQSO
1234 PLAY


```

```screen
INCLUDE 100.LCD
INCLUDE 100.RANDOM
INCLUDE 100.GAMES
INCLUDE 100.POKER
312 SEED ! (POKER)

12345
```

```screen
INCLUDE 100.LCD
INCLUDE 100.RANDOM
INCLUDE 100.YACHT
1 SEED ! (YACHT)

S{UP}{UP}{UP}
```

```{=html}
</div>
```

`GRAPH` plotting a function, `SATQSO`'s satellite pass, a flush in
`POKER` and a straight in `YACHT`. [The libraries and applications
guide](/libraries/index.html) has them all, with `SATTRACK`, which
follows a satellite across the sky with its Doppler-shifted frequencies:

```lcd
AO-7 A65.01 E22.3 R2735
SATTRACK following AO-7: azimuth, elevation and range in km
```

## New to Forth?

Forth is a small, old and unusual language: a program is a vocabulary of
*words*, each defined from others, passing numbers to one another on a
stack, and compiled the moment it is typed. It was made for small
computers controlling real machinery, from radio telescopes to
spacecraft, which is why it suits a pocket computer so well. [The pages
on Forth](/forth/index.html) tell what it is, how it works inside, how
to write it well, where it came from and where to learn more, with
examples you can type on a TI-74. [The tutorial](/tutorial/index.html)
teaches it from the beginning, a short lesson at a time.

## Where to go next

```{=html}
<div class="twocol">
<div>
<p><strong><a href="/getting-started.html">Getting started</a></strong>: what you need, how to put Forth74 on a cartridge or run it in the emulator, and your first session.</p>
<p><strong><a href="/emulator/index.html">The emulator</a></strong>: a TI-74 with Forth74 in this browser, with every library and application on its drive.</p>
<p><strong><a href="/documentation.html">Documentation</a></strong>: the ten guides as web pages and PDFs, and <a href="/manual/glossary.html">the glossary</a> of every word.</p>
</div>
<div>
<p><strong><a href="/downloads.html">Downloads</a></strong>: the cartridge image, the libraries and applications to copy to a drive, and the PDFs.</p>
<p><strong><a href="/faq.html">Questions</a></strong>: what works with what, and what to do when something does not.</p>
<p><strong><a href="/project/how-it-was-made.html">How it was made</a></strong>: how Forth74 was written and tested, with Claude, two emulators and a TI-74.</p>
</div>
</div>
```
