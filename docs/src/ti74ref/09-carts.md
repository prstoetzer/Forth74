# Cartridges {#ref-carts}

## The slot {#ref-slot}

The slot maps a cartridge at 4000h--BFFFh, 32 KB at most; a smaller ROM
is seen from 4000h up. The processor only reads a ROM cartridge, through
the clock divider for slow memory (MAME, ROM). TI's ROM cartridges each
hold one HN61256, a 32 KB CMOS ROM like the system ROM: Learn PASCAL,
Mathematics, Statistics, Chemical Engineering and Finance; the slot
takes EPROM cartridges too, for programs made in small numbers (TDM).

TI's RAM cartridge holds one HM6264, 8 KB of static RAM, and a 3 V
lithium cell that keeps its contents for up to five years out of the
TI-74. Software makes it one of two things: more memory for BASIC, about
15.5 KB for programs and data in all, or a storage device of 8 KB;
status 29 says that a cartridge was not set up as storage (TDM). BASIC's
subprogram `ADDMEM`, named in its table of built-in subprograms beside
`IO`, `ERR`, `KEY`, `PUT` and `GET`, adds the memory (ROM, TI): routine
9Ch (C04Ch) tests 6000h and whether 4000h shows through at it, puts the
top of BASIC's memory at 5FFFh for 8 KB or BFFFh for more, and sets
2014h, which nothing else sets; `NEW ALL` puts the top back at 3FFFh and
clears 2014h (ROM, measured). The power-on routine tests 4000h for RAM
first if 2014h is set, then looks for the signature, and tests 4000h and
6000h for RAM when there is none, keeping flags at 2014h and 2023h; each
test writes a byte and puts it back (ROM). So RAM that holds a cartridge
image is a cartridge to the TI-74, and RAMLOAD puts one there from a
drive (the *Cartridge Programming Guide*). How the cartridge is used as
a storage device, and under which number, has not been followed here.

## The connector {#ref-cartpins}

The slot is a card edge of 30 contacts in two rows. Looking into the
slot, contacts 1 to 15 run along the top from right to left, and 16 to
30 along the bottom from left to right (TDM):

| Pin | Signal | Pin | Signal | Pin | Signal |
|----:|--------|----:|--------|----:|--------|
| 1 | A7 | 11 | A2 | 21 | D4 |
| 2 | A6 | 12 | A1 | 22 | GND |
| 3 | A13 | 13 | D1 | 23 | D5 |
| 4 | A5 | 14 | D0 | 24 | VDD for the RAM |
| 5 | A4 | 15 | A0 | 25 | R/W |
| 6 | A15 | 16 | D7 | 26 | D6 |
| 7 | VDD | 17 | A11 | 27 | A8 |
| 8 | A3 | 18 | A10 | 28 | A9 |
| 9 | GND | 19 | D3 | 29 | A14 |
| 10 | D2 | 20 | A12 | 30 | CS2, low |

The slot carries the whole address bus, the data bus, the read/write
line and a chip select of its own, CS2, which the processor pulls low
for the slot's addresses. VDD on pin 7 is the switched 5 V supply; pin
24 carries the RAM's supply, which stays on while the TI-74 is off, for
a RAM cartridge to keep its contents in the slot (TDM, its schematic).

## The header {#ref-header}

The first 1Eh bytes, which the operating system checks at power-on
(ROM; TI's five cartridges follow one pattern):

| Offset | Bytes | Meaning | Source |
|--------|-------------------|------------------------------------------------|---------|
| 00h | A5 5A | the signature; without it the slot holds no ROM | ROM |
| 02h | type | 00 Learn PASCAL and Chemical Engineering, 01 Finance, 02 Mathematics and Statistics; not read at power-on | ROM, TI |
| 03h | flags | bit 7 starts the last keyword at power-on; bits 0--6 at 23h or more ask for slower memory (P24 = 3Ah rather than 38h) | ROM |
| 04h | address | the keyword table's last byte; copied to 20DBh--20DCh for `RUN` | ROM |
| 06h | address | the last byte of the words at 0Ah--0Fh; copied to 20F0h--20F1h if not 0 | ROM |
| 08h | address | the first byte past the code; not read by the operating system | ROM |
| 0Ah, 0Ch, 0Eh | 4010h, 4013h, address | "vectors" 3, 2 and 1; 1 is the byte before the first keyword | TI |
| 10h | 00 F7 18 00 | found on Learn PASCAL, Mathematics and Statistics | TI |
| 14h | 8C addr | `BR @entry` on every cartridge | TI |
| 17h | 00 00 01 C3 52 43 40 | seven bytes every cartridge has before its first keyword | TI |

**The power-on check** (bank 0, C8F7h--C94Eh) sets P24 to 3Ah, compares
4000h and 4001h with A5h and 5Ah, copies the words at 06h and 04h, and
sets P24 from the flags. With bit 7 of the flags set, and the kind byte
of the table's last entry with bit 7 set, it runs that keyword through
routine 8Ch: that is how Learn PASCAL comes up at power-on, its last
keyword being the hook `@$@P`, and how Forth74's hook `@F` chooses
between Forth and BASIC (ROM).

## The keyword table {#ref-kwtable}

The names `RUN` accepts, each a small structure read backward from its
last byte p and linked to the entry before it; the search starts at the
address in the header's word at 04h and ends at a link of 0 (routine
5Ah, bank 1, D1FCh--D23Fh, ROM):

| Address | Contents |
|------------------|------------------------------------------------------|
| p | the kind: C4h for machine code entered with a jump; 48h and 49h for BASIC subprograms in ROM |
| p−1 | 00h |
| p−3, p−2 | FFFCh |
| p−5, p−4 | the distance from p−6 to the previous entry's last byte; 0000h for the first entry |
| p−7, p−6 | the address `RUN` jumps to, high byte first |
| p−8 | the length of the name, n |
| p−9 ... | the name, first letter at p−9, stored back to front |

The name is compared by F574h, length first, then letter by letter
downward. `RUN` puts the name it is given into capitals, so the table's
names must be capitals. Names starting with `@` are hooks for the
system, not for typing. A keyword is in effect a small program header in
ROM: a saved program also starts with a kind word, FFFCh and zeros.

## Entry and exit {#ref-entry}

`RUN` ends, for kind C4h, in `BR *R1` (bank 2, D00Eh). At the first
instruction (ROM, watched):

- SP is 03h; there is nothing to return to.
- Interrupts are off (ST is 0) and disabled in IOCNT0.
- System ROM bank 2 is in view (port B reads FEh).
- P24 is 38h, or 3Ah for slow memory.
- r75 is 60h; r79 points into the keyword entry.
- The display is blank, the cursor off, the indicators shown.

A cartridge leaves with `TRAP 21` to routine 16h (BASIC's prompt) or 1Dh
(switch off), after routine 0Fh if it took BASIC's memory. TI's
cartridges and Forth74 never return with `RETS`. The *Cartridge
Developer's Guide* builds a working cartridge step by step.

## Soigeneris FLASH and COMBO cartridges {#ref-soigcarts}

Soigeneris's cartridges of today hold sixteen 32 KB images (eight on the
V1 and V2) in flash, one chosen by switches, with TI's cartridges in the
first banks as shipped. The COMBO adds battery-backed RAM, chosen by a
slide switch in place of the flash. The P switches disconnect the flash
from the TI-74 so that a programmer can write it (Soigeneris cartridge
manual, version 1.7). The *Cartridge Programming Guide* in this
repository puts an image on one. As shipped, the banks hold:

| Bank | As shipped |
|-----:|------------|
| 0--4 | TI-74 Learn PASCAL, Math, Finance, Statistics, Chemical |
| 5--7 | TI-95 Math, Statistics, Chemical |
| 8, 9 | TI-95 Utility, TI-74 PIDWIZ (V3 and COMBO, from February 2025) |
| 10--15 | blank (V3 and COMBO) |
