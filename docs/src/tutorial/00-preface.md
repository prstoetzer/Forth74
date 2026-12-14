# Before you start {.unnumbered}

```{=latex}
\markboth{Before you start}{Before you start}
```

This tutorial teaches Forth on the TI-74, one short lesson at a time. It
assumes you know your way around the TI-74 and perhaps a little BASIC, but
nothing about Forth. Each lesson introduces a few words, shows them at
work, and ends with exercises; the answers are at the back. The first
fourteen lessons need only the TI-74 and the Forth74 cartridge. The later
ones use a DockBus drive, such as the HEXTIr's SD card, and other devices.

The best way to learn Forth is to type the examples. Most look like this:

```session fresh
2 3 + .                  → 5
```

The left-hand side is what you type, ending each line with ENTER. The
right-hand side, in colour, is what the display then shows. A line with
nothing on the right shows nothing. When a key has to be pressed after
ENTER, it is shown in a box like \key{A}, and a line typed in answer to a
program is shown in grey italics followed by \key{ENTER}. Every example in
this tutorial was typed at an emulated TI-74 running the cartridge, and
what it shows is what the display showed.

The cartridge image goes into a cartridge ROM, or into a spare bank of a
Soigeneris FLASH or COMBO cartridge; chapter 2 of the reference manual
gives the steps for both.

The *Forth74 Reference Manual* describes everything in full, including all
372 words, the *Forth74 Quick Reference Card* fits in the TI-74's case, and
the *Forth74 Example Programs* book takes the 43 example programs apart
one by one.
