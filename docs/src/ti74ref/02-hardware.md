# The hardware {#ref-hardware}

## The parts {#ref-parts}

The TI-74 BASICALC (1985) is a smaller descendant of TI's CC-40 Compact
Computer, built from the unreleased CC-40 Plus; the TI-95 PROCALC is its
sibling on almost the same board (MAME).

| Part | What it is | Source |
|-----------------------|------------------------------------------------------|---------|
| C70009 | the processor: a TMS70C46, a TMS70C40 with TI's additions, with 128 bytes of RAM (the registers) and 4 KB of ROM inside | MAME, ROM |
| HN61256 | the system ROM, 32 KB (Hitachi), seen 8 KB at a time: PD12 in MAME's set `ti74`, PC93 in `ti74a` | MAME, ROM |
| HM6264LP-15 | the RAM: 8 KB of static CMOS, kept by the batteries while the TI-74 is off | MAME |
| HD44780A00, HD44100H | the display controller and its column driver | MAME |
| RC4193N | the switching regulator | MAME |
| 4 MHz crystal | the processor's clock, divided by two: the processor runs at 2 MHz | MAME, asmtrm |
| four AAA cells | the power; a PC-324 printer on its mains adapter also feeds the TI-74 docked on it | MAME, collectors |

The TI-95 has another processor ROM (C70011), system ROM (HN61256PC95)
and display, so the TI-74's code means nothing to it, though its
cartridge slot and DockBus are the same (MAME). The TI-74S has a blank
faceplate in place of the second functions' legends, and is otherwise a
TI-74 (Wikipedia).

## The processor {#ref-cpu}

The TMS70C46 is an 8-bit processor of TI's TMS7000 family. To the
TMS70C40 inside it, TI added an interface for external memory, the
DockBus lines, a clock divider for slow memory, and a wake-up on a key
press (MAME). Its programmer's model:

| Item | Detail |
|-------------|--------------------------------------------------------------|
| Registers | 128 bytes, r0--r127, at 0000h--007Fh; r0 is also A, r1 B; a pair holds 16 bits, high byte first |
| Stack | in the registers; SP is 8 bits and points at the last byte pushed; a push adds 1, then stores, so the stack grows upward; `CALL` pushes the return address high byte first |
| Status | ST: C (bit 7) carry, N (bit 6) negative, Z (bit 5) zero, I (bit 4) interrupts on |
| Program counter | 16 bits; the reset vector is at FFFEh |
| Clock | 2 MHz from a 4 MHz crystal; one cycle is 0.5 µs |
| Addressing | A, B, Rn; immediate `%n`; direct `@nnnn`; indexed `@nnnn(B)`; indirect `*Rn` through a pair; peripheral registers Pn through `MOVP` and its kin |

After a subtraction or comparison, C is set when nothing was borrowed,
that is when the destination was at least the source, unsigned. Chapter
\ref{ref-isa} lists every instruction.

## The memory map {#ref-memmap}

| Address | Contents | Source |
|----------------|------------------------------------------------|---------|
| 0000h--007Fh | the registers r0--r127, and the stack | MAME |
| 0080h--00FFh | nothing | MAME |
| 0100h--01FFh | the peripheral file, P0--P255 | MAME |
| 0200h--0FFFh | nothing known | |
| 1000h | the display controller: instructions (write), busy flag and address (read) | MAME, ROM |
| 1001h | the display controller: data | MAME, ROM |
| 1002h--1FFFh | nothing known | |
| 2000h--21FFh | the operating system's RAM | ROM |
| 2200h--3FFFh | BASIC's programs and variables, or a cartridge's own use | ROM |
| 4000h--BFFFh | the cartridge slot, 32 KB at most | MAME, ROM |
| C000h--DFFFh | one 8 KB bank of the system ROM | MAME, ROM |
| E000h--EFFFh | nothing | ROM |
| F000h--FFFFh | the processor's internal ROM, with the vectors at FFD0h--FFFFh | MAME, ROM |

Addresses with nothing behind them read FFh in MAME; writes to ROM do
nothing. The RAM, the display, the system ROM and the cartridge are all
reached through the external memory interface, and the system ROM and
the cartridge are *slow* memory, read through the clock divider (below).

## The peripheral file {#ref-pfile}

| Register | Address | Use | Source |
|----------|---------|------------------------------------------------|---------|
| P0 IOCNT0 | 0100h | interrupt control: d0, d2, d4 enable INT1, INT2, INT3; d1, d3, d5 are their flags (writing 1 clears one); d6--d7 the memory mode | MAME |
| P2 T1DATA | 0102h | timer 1: write the reload value; read the count | MAME |
| P3 T1CTL | 0103h | timer 1 control: d0--d4 prescaler, d5 the low-power mode of `IDLE`, d6 the clock source, d7 start; read, the count latched by INT3 | MAME |
| P4 APORT | 0104h | port A, input: the keyboard's rows | MAME |
| P6 BPORT | 0106h | port B, output: d0--d1 the system ROM's bank; d2 the power latch (0 switches the TI-74 off); d3 not connected | MAME, ROM |
| P8--P11 | 0108h--010Bh | ports C and D and their direction registers; their use in the TI-74 is not known | |
| P12 | 010Ch | port E: the keyboard's column select, written while the external bus is off (P24 d5 clear) | MAME |
| P13 | 010Dh | written with FFh before each look at the keyboard; its purpose is not known | MAME, ROM |
| P14 | 010Eh | the DockBus data lines HD0--HD3 | MAME, ROM |
| P15 | 010Fh | the DockBus handshake: read d0 HSK low, d1 BAV low, d3 the IRQ latch; write d0 pull HSK low (also clears the latch), d1 pull BAV low | MAME, ROM |
| P24 | 0118h | control: d5 turns the external data bus on; d4 turns the clock divider on for slow memory, d0--d3 set it | MAME |

The operating system writes 3Ch to P24 at reset, 38h at power-on and while
KEYIN waits, and 3Ah while it looks at the cartridge; it leaves 38h, or
3Ah for a cartridge whose flags ask for slower memory (chapter
\ref{ref-carts}). It never writes 30h. MAME's author notes that 30h runs
at full speed and 38h about four times slower; the divider has not been
measured on a TI-74. Code in the internal ROM or in RAM runs at full
speed whatever P24 says, which is why the operating system's timing loops
and its RAM checksum run there.

Port E doubles as the external data bus: while the operating system
scans the keyboard it turns the bus off (P24 d5), and nothing outside the
processor can be read, the program included. The scan therefore runs
from the internal ROM (F105h, F116h).

## Interrupts and traps {#ref-vectors}

The TMS7000 takes the address of each interrupt and each `TRAP` from a
table at the top of memory, in the internal ROM, so no program can change
them. Trap n uses the word at FFFEh − 2n, and the four interrupts share
the vectors of traps 0 to 3:

| Vector | Used by | In the TI-74 | Source |
|--------|---------|------------------------------------------------|---------|
| FFFEh | reset, `TRAP 0` | the power-on routine, F0A6h | ROM |
| FFFCh | INT1, `TRAP 1` | the battery line, high while the batteries are good; only its flag is read, at power-on (F6F6h) | MAME, ROM |
| FFFAh | INT2, `TRAP 2` | timer 1; the vector leads into RAM at 2005h, where the operating system writes a `BR` | ROM |
| FFF8h | INT3, `TRAP 3` | a key going down, which also wakes the processor from `IDLE` (F6F3h) | MAME, ROM |
| FFF6h--FFD0h | `TRAP 4`--`TRAP 23` | the operating system's services (chapter \ref{ref-services}) | ROM |

An interrupt pushes ST, then the return address, and clears ST, so the
handler runs with interrupts off; `RETI` undoes both. Since traps 1 to 3
share the interrupts' vectors, a program must not execute them. The
operating system turns interrupts on only around its own waits: KEYIN
sleeps with INT2 and INT3 enabled, the input/output routine enables INT2
for its time-out. A cartridge is entered with interrupts off.

## The system ROM and banks {#ref-banks}

The 32 KB system ROM holds BASIC, the calculator, the arithmetic, the
display and keyboard routines and BASIC's input and output. It is seen
through the window at C000h--DFFFh, one 8 KB bank at a time, chosen by
bits 0 and 1 of port B. The internal ROM, always in view, holds the reset
code, the interrupt and trap handlers, a jump table, the arithmetic
kernels, the DockBus nibble routines, the cassette code and the routines
that switch banks for `TRAP 20` and `TRAP 21` (ROM).

A program that switches banks itself must keep bit 2 of port B at 1, or
the TI-74 switches off at once: read P6 (in MAME it reads back the value
last written), change bits 0 and 1 only, and write it back, with
interrupts off until the original bank is back.

## The RAM {#ref-ram-hw}

The 8 KB RAM at 2000h--3FFFh is static CMOS on the battery: it keeps its
contents while the TI-74 is off, if the operating system switched it off
(chapter \ref{ref-rom}). The operating system uses 2000h--21FFh and BASIC
the rest; chapter \ref{ref-ram} gives the layout. A RAM cartridge adds
memory in the slot (chapter \ref{ref-carts}).

## The display {#ref-display-hw}

The display is one line of 31 characters of 5 × 7 dots, with 14
indicators around it. Behind it is the HD44780A00, set up for two lines
of 16 characters (MAME, ROM):

| Display | Controller (DDRAM) |
|----------------------|------------------------------------------|
| columns 0--15 | 00h--0Fh, the first line |
| columns 16--30 | 40h--4Eh, the second line |
| the indicators | 4Fh: CGRAM character 7, whose dots drive them |

| Where | Indicators, left to right |
|-------------------|----------------------------------------|
| above the line | `<` SHIFT CTL FN I/O UCL LOW `>` |
| below the line | BASIC CALC DEG RAD GRAD STAT |

The controller is at 1000h (instructions; a read gives the busy flag in
bit 7 and the address) and 1001h (data). Its character set is the
HD44780A00's: ASCII 20h--7Dh with ¥ at 5Ch, → at 7Eh and ← at 7Fh,
katakana and symbols at A0h--FFh, and the eight CGRAM characters at
00h--07h (and again at 08h--0Fh). The operating system keeps character 7
for the indicators and leaves 0--6 blank; a program may define them
(instruction 40h + 8n, then eight rows of five dots). Chapter
\ref{ref-display} gives the routines and the indicator bits.

## The keyboard {#ref-keyboard-hw}

The keyboard is a matrix of eight columns by eight rows. A bit of port E
(P12) selects a column, and a pressed key in it sets a bit of port A
(P4). RESET and ON are not on the matrix. A key going down raises INT3,
which wakes the processor from `IDLE` (MAME, ROM).

| Port A | E0 | E1 | E2 | E3 | E4 | E5 | E6 | E7 |
|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| A0 | M | , | SPACE | ENTER | +/- | 0 | . | + |
| A1 | K | L | ; | -- | 1 | 2 | 3 | - |
| A2 | I | O | P | CLR | 4 | 5 | 6 | × |
| A3 | left | right | up | down | 7 | 8 | 9 | ÷ |
| A4 | -- | -- | -- | RUN | BREAK | MODE | OFF | -- |
| A5 | U | Y | T | R | E | W | Q | FN |
| A6 | J | H | G | F | D | S | A | CTL |
| A7 | N | B | V | C | X | Z | -- | SHIFT |

A dash is a place with no key. Column 7, row 4, the place with no key
next to OFF, is where TI's factory test is started from: a short there
at power-on runs an endless test of the DockBus, the RAM and the ROMs
(ROM). Chapter \ref{ref-display} gives the codes the keys produce.

## Power {#ref-power}

| Event | What happens | Source |
|-------------------|------------------------------------------------|---------|
| ON, RESET | ON and the RESET button reset the processor, which starts the power-on routine (F0A6h); ON is not on the matrix | MAME, ROM |
| OFF | an ordinary key, code E6h; BASIC answers it by switching off | ROM |
| no key for about nine minutes | KEYIN returns E6h by itself, and BASIC switches off | ROM |
| switching off | routine 1Dh stores a RAM checksum at 2004h, turns the display off, and clears bit 2 of port B from code copied into the registers, since the system ROM loses its power at once | ROM |
| low batteries | the battery line (INT1) drops; the power-on routine lights LOW | MAME, ROM |

The RAM survives a switch-off by routine 1Dh. A TI-74 that loses its
batteries, or is reset while running, finds a wrong checksum at the next
power-on and says `W27 contents may be lost`; one whose RAM marks are
gone sets BASIC up afresh and says `W30 Initialized` (chapter
\ref{ref-rom}).

## The DockBus {#ref-dockbus-hw}

The DockBus is the TI-74's peripheral port: the Hexbus of the CC-40 and
the TI-99 family in another connector, with the same protocol, which
TI's *Intelligent Peripheral Bus* specification describes. It has four
data lines HD0--HD3, a handshake line HSK and a bus-available line BAV,
all active low and shared by every device, and lines that carry power
either way (TI, MAME). The TMS70C46 reaches the lines through P14 and
P15 (above), and the operating system's input/output routine runs the
protocol; chapter \ref{ref-io} gives it from the PAB down to the
nibbles. Hexbus and DockBus are electrically compatible, and a passive
adapter joins one to the other (chapter \ref{ref-other}).

The TI-74's DockBus connector is a single row of ten contacts; the
Soigeneris adapter plugs straight onto it, and offers the Hexbus's
8-pin connector for CC-40 peripherals (Soigeneris). Which contact is
which has not been settled here.
