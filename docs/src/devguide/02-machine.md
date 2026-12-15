# The machine {#the-machine}

## The parts

The TI-74 BASICALC (1985) is a smaller descendant of TI's CC-40 Compact
Computer, and the TI-95 PROCALC is its sibling on almost the same board.
MAME's notes on the board list the parts:

| Part | What it is |
|-----------------------|------------------------------------------------------|
| C70009 | the processor: a TMS70C46, which is a TMS70C40 with TI's own additions; 128 bytes of RAM (the registers) and 4 KB of ROM inside |
| HN61256PC93 | the system ROM, 32 KB, Hitachi; seen four 8 KB banks at a time |
| HM6264LP-15 | the RAM, 8 KB of static CMOS, kept alive by the batteries when the TI-74 is off |
| HD44780A00 and HD44100H | the LCD controller and its column driver |
| RC4193N | a switching regulator |
| 4 MHz crystal | the processor's clock |

The machine runs from four AAA batteries. Two connectors lead out: the
cartridge slot, and the DockBus port, TI's peripheral bus. The TI-95 has
a different processor ROM (C70011), system ROM (HN61256PC95) and display,
so a TI-74 cartridge's code means nothing to it, although its cartridge
slot and DockBus are the same (MAME).

## The processor

The TMS70C46 is a TMS70C40 inside, an 8-bit processor of the TMS7000
family, with an interface for external memory and the DockBus added, a
clock divider that slows the processor down while it reads slow memory,
and a wake-up on a key press (MAME). Its crystal is 4 MHz and it divides
that by two, so it runs at 2 MHz (MAME; Cameron Kaiser's article on
asmtrm says the same). Forth74 assumes 2 MHz for `MS`.

**Registers.** The first 128 bytes of the address space, 0000h to 007Fh,
are the processor's RAM and its registers at the same time: r0 to r127.
r0 is also called A and r1 B, and most instructions have shorter forms
for them. Any pair of registers holds a 16-bit value, high byte in the
lower register. 0080h to 00FFh is empty.

**The stack** lives in the registers too. The stack pointer SP is 8 bits
wide and points at the last byte pushed; a push adds 1 to SP and then
stores, so the stack grows upward through the registers. `CALL` pushes
the return address, high byte first; `RETS` pulls it back. `LDSP` loads
SP from B and `STSP` stores it into B. Everything the operating system
and the program push shares this one small stack, which is why its
place matters so much (chapter \ref{entry-running-and-exit}).

**The status register** ST has four flags: C (bit 7, carry), N (bit 6,
negative), Z (bit 5, zero) and I (bit 4, interrupts enabled). `PUSH ST`
and `POP ST` save and restore it; `EINT`, `DINT`, `SETC` and `CLRC` set
and clear flags. After a subtraction or a comparison, C is set when no
borrow was needed, that is when the destination was at least the source
(unsigned); `JHS` (jump if higher or same) is `JC` under another name, and
`JL` is `JNC`.

**Addressing.** An instruction can use A, B or a register directly, an
immediate value (`%`), a 16-bit address (`@4000h`), an address plus B
(`@4000h(B)`, for tables), or a register pair as a pointer (`*R11`, the
byte at the address in r10:r11). The peripheral file is reached with the
`MOVP`, `ANDP`, `ORP`, `XORP`, `BTJOP` and `BTJZP` instructions, which
take a peripheral register `Pn`. Appendix
\ref{the-tms7000-instruction-set} lists every instruction.

## The memory map

| Address | Contents | Source |
|----------------|------------------------------------------------|---------|
| 0000h--007Fh | the registers r0--r127; the stack | MAME |
| 0080h--00FFh | nothing | MAME |
| 0100h--01FFh | the peripheral file P0--P255 (below) | MAME |
| 0200h--0FFFh | nothing known | |
| 1000h--1001h | the LCD controller: 1000h instructions and status, 1001h data | MAME, ROM |
| 1002h--1FFFh | nothing known (the ROM map took 1000h--1FFFh to be system I/O) | |
| 2000h--21FFh | RAM used by the operating system | ROM |
| 2200h--3FFFh | RAM for BASIC's programs and variables, and a cartridge's | ROM |
| 4000h--BFFFh | the cartridge slot, up to 32 KB | MAME, ROM |
| C000h--DFFFh | one 8 KB bank of the system ROM | MAME, ROM |
| E000h--EFFFh | nothing | ROM |
| F000h--FFFFh | the processor's internal ROM | MAME, ROM |

Unmapped addresses read FFh in MAME. Writes to ROM do nothing. Memory
outside the processor (the RAM, the LCD, the system ROM and the
cartridge) is reached through its external memory interface; the
system ROM and the cartridge are "slow" memory, which the clock divider
can be told to slow down for (below).

## The peripheral file

The peripheral file holds the processor's ports, timer and control
registers. The TMS70C40's own registers come first; those from P12 on
are the TMS70C46's additions.

| Register | Address | What it does | Source |
|----------|---------|------------------------------------------------|---------|
| P0 IOCNT0 | 0100h | interrupt control: d0, d2 and d4 enable INT1, INT2 and INT3; d1, d3 and d5 are their flags (write a 1 to clear one); d6--d7 the memory mode | MAME |
| P2 T1DATA | 0102h | timer 1: write the reload value, read the count | MAME |
| P3 T1CTL | 0103h | timer 1 control: d0--d4 prescaler, d5 the low-power mode of `IDLE`, d6 the clock source, d7 start; read: the count latched by INT3 | MAME |
| P4 APORT | 0104h | port A, input: the keyboard's rows | MAME |
| P6 BPORT | 0106h | port B, output: d0--d1 select the system ROM bank, d2 is the power latch (0 switches the TI-74 off), d3 not connected | MAME, ROM |
| P8--P11 | 0108h--010Bh | ports C and D and their direction registers; their use in the TI-74 is not known | |
| P12 | 010Ch | port E: the keyboard's column select, written here while the external data bus is off (P24 d5 clear) | MAME |
| P13 | 010Dh | written with FFh before each keyboard check, perhaps to acknowledge INT3 | MAME |
| P14 | 010Eh | DockBus data, the four lines HD0--HD3 | MAME |
| P15 | 010Fh | DockBus handshake: read d0 the other side's HSK, d1 its BAV, d3 an interrupt request; write d0 HSK (which also clears the request), d1 BAV | MAME |
| P24 | 0118h | control: d5 turns the external data bus on; d4 turns on the clock divider for slow memory, d0--d3 set it | MAME |

The operating system writes 3Ch to P24 at reset, 38h at power-on and in
KEYIN, and 3Ah while it looks at the cartridge, and leaves 38h, or 3Ah
for a cartridge whose flags ask for slow memory (chapter
\ref{the-cartridge-image}). It never uses 30h. MAME's author notes only
that 30h runs at full speed and 38h about four times slower; on a TI-74,
a timing loop in a Soigeneris flash cartridge took 5.3 times as long as
at full speed (chapter \ref{what-is-not-known-yet}). Code running from the cartridge or the
system ROM may therefore run slower than code in the processor's own ROM
or in RAM, which is why the operating system copies its RAM checksum
loop into the registers. It is one reason timing loops must be checked
on a real TI-74 (chapter \ref{what-is-not-known-yet}).

Port E doubles as the external data bus. To scan the keyboard the
operating system turns the bus off, writes a column pattern to P12 and
reads the rows from P4; while the bus is off nothing outside the
processor can be read, including the program, so this code runs from the
internal ROM: F054h and F057h in its jump table, which a cartridge can
call to read the matrix directly (chapter \ref{display-and-keyboard}).

## Interrupts and traps

The TMS7000 takes the address of each interrupt and each `TRAP`
instruction from a table at the top of memory, in the internal ROM, so a
cartridge cannot change them. Trap n uses the word at FFFEh - 2n, and
the interrupts share the vectors of traps 0 to 5:

| Vector | Used by | In the TI-74 | Source |
|--------|-------------|------------------------------------------------|---------|
| FFFEh | reset, `TRAP 0` | starts the operating system (F0A6h) | ROM |
| FFFCh | INT1, `TRAP 1` | the battery status line, high while the batteries are good; the operating system reads its flag at power-on and never enables it | MAME, ROM |
| FFFAh | INT2, `TRAP 2` | timer 1; the vector leads into RAM at 2005h | ROM |
| FFF8h | INT3, `TRAP 3` | a key press, which also wakes the processor from `IDLE` | MAME, ROM |
| FFF6h, FFF4h | `TRAP 4`, `TRAP 5` | floating point (chapter \ref{operating-system-services}) | ROM |
| FFF2h--FFD0h | `TRAP 6`--`TRAP 23` | the operating system's services | ROM |

An interrupt pushes ST and then the return address, clears ST (so
interrupts are off in the handler), and `RETI` undoes both. Because traps
1 to 5 use the interrupts' vectors, a program must never execute them as
instructions. The vector of INT2 points into RAM, at 2005h, and that of
`TRAP 11` at 2008h, so the operating system can redirect them: KEYIN
writes `BR F6F3h` there before it sleeps, the input/output routine its
time-out handler (chapter \ref{inside-the-roms}).

The operating system enables interrupts only around its own waits and
disables them before it returns: KEYIN sleeps with INT2 and INT3 enabled
and the handlers stop the timer and write AAh to IOCNT0; the
input/output routine enables INT2 for its time-out. A cartridge is
entered with interrupts off (chapter \ref{entry-running-and-exit}), and
may turn them on: nothing interrupts it unless it enables an interrupt
in IOCNT0 itself. asmtrm keeps them off for its whole run.

## The system ROM

The 32 KB system ROM holds BASIC, the calculator, the floating-point
library and the input/output routines. It is seen through the 8 KB window
at C000h--DFFFh, one bank at a time, chosen by bits 0 and 1 of port B
(P6). The internal ROM at F000h--FFFFh, always in view, holds the reset
code, the trap and interrupt handlers, a jump table at F006h, the
floating-point kernels and the routines that switch banks.

A cartridge does not need to switch banks to call the operating system:
`TRAP 20` and `TRAP 21` do it (chapter \ref{operating-system-services}).
To read the system ROM, for example to dump it with Forth74's `BSAVE`, a
program must switch the bank itself. Two rules apply. Bit 2 of port B
must stay 1, or the TI-74 switches off at once: read P6 with `MOVP P6,A`
(which gives back the value last written, in MAME), change bits 0 and 1
only, and write it back. And interrupts should be off while another bank
is in view, since an interrupt routine may expect its own bank there;
turn them back on only after putting the original bank back. Which bank is in view while a cartridge runs has not
been checked; the keyword dispatcher that calls the cartridge is in bank
1.

## The RAM

The 8 KB RAM at 2000h--3FFFh is battery-backed: it keeps its contents
while the TI-74 is off, "provided that the machine is turned off
properly" (MAME). The operating system keeps its variables in
2000h--21FFh, and BASIC its programs and variables from 2200h up.
Chapter \ref{entry-running-and-exit} lists what is known of the
operating system's addresses, and how a cartridge can share the RAM with
BASIC.

## The cartridge slot

The slot maps a cartridge at 4000h--BFFFh, 32 KB at most; a smaller ROM
is seen from 4000h up (MAME). The CPU only reads it. TI made ROM
cartridges and also RAM cartridges, battery-backed static RAM in the same
slot (MAME mentions an HM6264 with a coin cell); the Soigeneris FLASH and
COMBO cartridges of today put a cartridge image in flash, with banks
chosen by switches, and the COMBO adds RAM. The cartridge programming
guide in this repository covers putting an image on one, and the
*TI-74 Technical Reference* gives the connector's pin-out, from TI's
*Technical Data Manual*.

## The display

The display is a single line of 31 characters of 5 × 7 dots, with 14
indicators around it. Behind it is an HD44780A00 controller set up for
two lines of 16 characters (MAME): the first line is shown as the left
16 characters of the display, and the first 15 of the second line as
the right 15. The 16th character of the second line is not shown as a
character at all: its dots drive the indicators.

| Where | Indicators, left to right |
|-------------------|----------------------------------------|
| above the display | `<` SHIFT CTL FN I/O UCL \_LOW `>` |
| below the display | BASIC CALC DEG RAD GRAD STAT |

The controller is at 1000h (instructions and the busy flag) and 1001h
(data), and the operating system drives it: function 12h shows a
character at a column, 17h clears the display, and function 00h shows
the indicators (chapter \ref{display-and-keyboard}). A program can write
to the controller itself, but the operating system keeps its own record
of the cursor and the indicators, so it is better to use its functions.
The characters are those of the HD44780A00's built-in set, ASCII from
20h to 7Dh with ¥ in place of the backslash; what the TI-74 shows for
the codes above 7Fh has not been checked.

## The keyboard

The keyboard is a matrix of 8 columns by 8 rows. Port E selects the
columns (a 1 bit selects one), and port A reads the rows of the columns
selected. RESET and ON are not on the matrix. A key press also raises
INT3, which wakes the processor; the operating system sleeps while it
waits for a key, waking every 16.4 ms on timer 1 as well (ROM).
Appendix \ref{the-keyboard-matrix} gives the whole matrix. Programs read
keys through the operating system, which returns a code for each key
(chapter \ref{display-and-keyboard}).

## Power

The TI-74 is switched on by the ON key, which is not on the matrix and
resets the processor. It is switched off by clearing bit 2 of port B,
the power latch, which the operating system does from code it copies
into the registers, since the system ROM loses its power at that moment.
The OFF key is an ordinary key on the matrix, code E6h, which BASIC
answers by switching off; KEYIN also returns E6h by itself after about
nine minutes without a key. To keep the RAM, the TI-74 must be switched
off by the operating system's routine 1Dh, which leaves a checksum of
the RAM for the next power-on; a cartridge can call it (chapter
\ref{entry-running-and-exit}). When the batteries run low, the battery
line drops and the power-on routine lights LOW.

## The DockBus

The DockBus is TI's peripheral bus for the TI-74 and the TI-95: the
Hexbus of the CC-40 and the TI-99/4A in another connector, with the same
protocol, which TI's *Intelligent Peripheral Bus* specification
describes. The *TI-74 Technical Reference* gives its pin-out and
timing. It has four data lines (HD0--HD3), a handshake
line (HSK) and a bus-available line (BAV), and two lines that carry
power either way. The TMS70C46 drives it through P14 and P15. Devices
are numbered: drives, printers, serial ports, the cassette interface and
modern devices such as the HEXTIr and the StarDust adapter all sit on it.

Programs do not drive the lines themselves. The operating system's
input/output routine at F045h sends a request described by a peripheral
access block (PAB) and handles the protocol, the way BASIC's `OPEN`,
`PRINT #` and `INPUT #` do (chapter \ref{files-and-devices}, which also
gives the protocol at the level of the wires). The CI-7 cassette, device
1, is not driven through that protocol: the internal ROM drives it bit
by bit itself. TI also
defined a "user mode" in which a program drives the four data lines
directly, for devices made to understand it; none of the classic Hexbus
peripherals does.
