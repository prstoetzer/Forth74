# Before you start {#before-you-start}

Forth74 is one file, `build/forth74.bin`: a 32 KB cartridge image for the
TI-74. This guide puts it on a Soigeneris memory cartridge with an XGecu
universal programmer, from whichever computer you have.

| Computer | Program | Chapters |
|----------|---------|----------|
| Mac | minipro, from Homebrew | \ref{setting-up-a-mac} and \ref{programming-with-minipro} |
| Linux PC | minipro, packaged or built from source | \ref{setting-up-linux} and \ref{programming-with-minipro} |
| Windows PC | Xgpro, from XGecu | \ref{programming-on-windows} |

Chapter \ref{the-cartridge-and-the-programmer} (the cartridge, its
switches and the adapter) and chapter \ref{running-forth74} (running
Forth74) apply whatever the computer. Chapter
\ref{when-something-goes-wrong} is for when something goes wrong, and the
appendix puts each way on one page.

## What you need

- A TI-74. Forth74 runs on the TI-74 only: the TI-95 takes different
  cartridge images.
- A Soigeneris FLASH or COMBO cartridge for the TI-74 and TI-95. A V3
  FLASH or a COMBO cart has 16 banks, and as shipped banks 10 to 15 are
  blank, so Forth74 can go into one of them without losing anything. A V1
  or V2 FLASH cart has 8 banks, all holding TI's cartridges, so Forth74
  takes the place of one of them.
- The cart's programming adapter, which connects the cart to the socket
  of the programmer. The cart's manual describes it (as the reversed
  adapter) and points to a video of one in use.
- An XGecu programmer: a T48, also sold as the TL866-3G, or a TL866II
  Plus. The T56 and the older TL866A and TL866CS can do it too (section
  \ref{other-programmers}).
- The programmer's USB cable, and on a computer with only USB-C ports, an
  adapter if the cable ends in USB-A.
- Python 3, to run `tools/flashcart.py`, which works out what goes into
  the chip.
- The Forth74 repository (section \ref{getting-forth74}).

## How it goes

The cart keeps each cartridge image in a 32 KB bank of one flash chip,
and its DIP switches choose the bank that the TI-74 sees. A programmer
erases and writes a flash chip as a whole, so putting Forth74 into one
bank takes four steps:

1. Read the whole chip into a file. This file is the backup: it holds
   every bank.
2. Run `flashcart.py` on the backup. It checks that the backup looks like
   the chip of a cart, then writes a copy with Forth74 in a blank bank and
   every other bank as it was.
3. Program the whole chip with the copy, and verify it.
4. Set the switches to the new bank, and run Forth74.

Step 3 writes every bank back from the backup, so TI's cartridges come
through untouched, provided that the backup was read correctly. That is
why the steps read the chip twice and compare the two files before going
on.

```{=latex}
\begin{notebox}[Keep the backup]
```
The backup is the way back. Programming it into the chip puts the cart
back exactly as it was (section \ref{putting-the-cart-back-as-it-was}).
Keep a copy of it somewhere safe.
```{=latex}
\end{notebox}
```

## Getting Forth74 {#getting-forth74}

Clone the repository with Git:

```text
git clone https://github.com/prstoetzer/Forth74.git
```

Without Git, open `github.com/prstoetzer/Forth74`, click Code, then
Download ZIP, and unpack the file. Either way you have a folder holding
`build/forth74.bin` and `tools/flashcart.py`. The commands in this guide
expect the folder to be called `Forth74`: in your home folder on a Mac or
Linux, and as `C:\Forth74` on Windows. A folder unpacked from the ZIP is
called `Forth74-main`; rename it.

`flashcart.py` came just after the 2.1.0 release: the source code
archives of 2.1.1 and later have it, and those of 2.1.0 do not.

## Other cartridge boards

A cartridge board for the TI-74 that holds a single 32 KB chip needs no
`flashcart.py`: program `build/forth74.bin` into its chip as it is,
following the board's instructions. The reference manual's section
"Making the cartridge" says where the bytes go.

## Without a programmer

A RAM cartridge of 32 KB, such as the COMBO's RAM, takes Forth74 from a
drive on the TI-74 itself, with no programmer: chapter
\ref{ram-in-the-slot}.

## Where to find more

- Soigeneris's cartridges, with their manual:\
  <https://www.soigeneris.com/ti-74-ti-95-mem-cart>
- minipro: <https://gitlab.com/DavidGriffith/minipro>
- XGecu and Xgpro: <http://www.xgecu.com/en/>
- Homebrew: <https://brew.sh>
- Python: <https://www.python.org>
- Forth74: <https://github.com/prstoetzer/Forth74>
