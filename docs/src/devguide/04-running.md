# Entry, running and exit {#entry-running-and-exit}

## Starting

When `RUN "HELLO"` is typed at the BASIC prompt, the operating system
searches the cartridge's keyword table, finds `HELLO`, and jumps to its
address from bank 2 of the system ROM with `BR *R1` (D00Eh). A cartridge
whose flags byte has bit 7 set is also started at power-on, by its last
keyword (chapter \ref{the-cartridge-image}). These are the conditions at
the first instruction, read from the ROM and checked by running it:

- SP is 03h. Nothing on the stack belongs to the cartridge, and there is
  nothing to return to: `RETS` would pop r2:r3.
- Interrupts are disabled (ST is 0), and IOCNT0 has all three interrupts
  disabled; INT1's flag is set when the batteries are good.
- System ROM bank 2 is in view (port B, P6, reads FEh).
- P24 is 38h, or 3Ah for a cartridge whose flags ask for slower memory.
- r75 is 60h, r79 points into the keyword entry, and the other operating
  system registers hold what `RUN` left; none of them is an argument.
- The display is blank, with the cursor off and the indicators shown.

Learn PASCAL, Forth74 and the sample all leave through operating system
routines (below), never by `RETS`.

## The first instructions

The first thing a cartridge does is to put the stack where it wants it:

```asm
        dint
        mov     %1Fh,b          ; the first push lands in r32
        ldsp
        eint
```

`LDSP` loads SP from B. Interrupts can stay on afterwards: the operating
system enables its interrupts only around its own waits (KEYIN's sleep
and the input/output routine's time-out), and turns them off again
before it returns, so a cartridge running with ST.I set is never
interrupted unless it enables one in IOCNT0 itself.

Every operating system call pushes on this stack, from wherever SP is.
The deepest of the routines measured in chapter
\ref{operating-system-services} is the line editor, 14 bytes above the
caller's SP including the TRAP's own two and the timer interrupt taken
during its key wait. So SP must stay well below r58: some routines copy
code into r58--r70 and run it there (the RAM checksum at power-off), and
the operating system's own registers start at r75. Forth74's stack
starts at r32 and is never above r39 when it calls the operating system,
which leaves room for 18 bytes before r58.

## Who owns the registers

| Registers | Owner | Notes |
|------------|----------|------------------------------------------------------|
| r0, r1 (A, B) | anyone | every call changes them; some routines return a result here (KSTAT in B) |
| r2, r3 | operating system | `TRAP 20` itself uses them, so every call changes them |
| r4--r57 | the cartridge | no routine described here touches them (measured: chapter \ref{operating-system-services}); the stack lives here too |
| r58--r74 | the cartridge, with care | the power-off and power-on checksums copy code to r58--r70; the power-off code itself runs from r92--r95 |
| r75--r127 | operating system | its variables and scratch; a cartridge writes only the ones it passes to a routine |

The registers a cartridge passes are r76 (the editor's flags), r82 and
r83 (the editor's window and the cursor column), r88:r89 (a pointer),
r92 (a character) and r117:r118 (the PAB); chapter
\ref{operating-system-services} lists which routines change which
registers. Forth74 copies r4 to r19 to RAM around each call and keeps
everything else that must survive in RAM; the emulator's model of the
operating system scrambles r2--r31 at each call so that a forgotten
register fails at once under test. A cartridge as small as the sample can
push what it needs around each call.

## The RAM

The operating system uses 2000h to 21FFh (the appendix lists what is
known of each address). BASIC uses the rest, 21E1h to the top of RAM:
its user-defined keys, its variable names and its floating-point stack
grow up from the bottom, and its program sits at the very top and grows
down, starting as a nine-byte empty program at 3FF6h--3FFFh (routines
0Fh and 10h; TI's *Technical Data Manual*). The pointers that describe
this are in the operating system's RAM: 2000h--2001h the top of memory,
21E0h--21E1h the bottom, 20E8h--20EDh the edges of the free space.

A cartridge has three choices:

1. **Use none of it,** as the sample does, keeping its data in registers
   and on the stack. BASIC's programs stay as they were.
2. **Take all of it,** as Forth74 and Learn PASCAL do. Learn PASCAL asks
   "Erase program (y/n)?" first; Forth74's manual says that it takes
   BASIC's memory. Afterwards BASIC's pointers no longer describe its
   memory, and its `LIST` says `E14 Bad program type`. Routine 0Fh puts
   that right without touching anything from 21EEh to 3FF5h: it sets
   BASIC's memory up empty, as `NEW ALL` does. Forth74 calls it on the
   way out (below).
3. **Share it with BASIC,** by taking memory through the pointers, as
   TI's `GETMEM` subprogram does for machine code. That has not been
   worked out here.

The RAM keeps its contents while the TI-74 is off, if it was switched off
properly: the power-off routine stores an XOR checksum of 2000h--3FFFh at
2004h, and the power-on routine checks it and two marks at 2002h--2003h
(A5h and 5Ah, swapped at each power-on). If the checksum is wrong it
shows `W27 contents may be lost`; if the marks are wrong, or the RAM has
never been set up, it sets BASIC's memory up afresh and shows
`W30 Initialized`. Neither clears 2200h and up, but a cartridge that
keeps data there from one run to the next must still check it on each
entry, since BASIC may have used the memory in between: Forth74 keeps a
block at 2200h with a mark (`F74`), a checksum of the dictionary, and
the id of the ROM build that made it, and starts cold if any of them is
wrong.

## Leaving

A cartridge leaves with one of two jumps:

```asm
        trap    21              ; back to BASIC's prompt
        db      16h
        trap    21              ; switch the TI-74 off
        db      1Dh
```

`TRAP 21` is the operating system's jump: it goes to the routine and does
not come back. Routine 16h (CBA0h in bank 0) resets SP to 03h and enters
BASIC's command loop; Learn PASCAL leaves the same way. Routine 1Dh
(C97Ah) is what the OFF key does at the BASIC prompt: it saves 201Dh,
works out the RAM checksum, turns the display off, copies the two
instructions `MOVP %FBh,P6` and `IDLE` into r92--r95 and jumps to them,
because port B's bit 2 is the power latch and the system ROM goes when it
drops. At the next ON the TI-74 starts at the BASIC prompt, with the RAM
as it was.

A cartridge that took BASIC's memory should call routine 0Fh first, with
the stack low, as Forth74's `BYE` does:

```asm
        mov     %1Fh,b          ; the stack well below r58
        ldsp
        trap    20              ; BASIC's memory, empty
        db      0Fh
        trap    21
        db      16h
```

**The OFF key and the automatic switch-off.** The editor and KEYIN
report the OFF key as code E6h, and KEYIN also returns E6h by itself
after about nine minutes without a key, so that whoever called it
switches off; BASIC does so through routine 1Dh. A cartridge that
waits for keys should do the same when it sees E6h, or the TI-74 will
never switch itself off while the cartridge waits (Forth74 did not,
before version 2.1.2). OFF pressed while a program runs, and seen by a
KSTAT poll, can stop the program as BREAK does instead.

## When things go wrong

The operating system has no safety net for a cartridge: a jump into the
wrong place, a stack that runs into r58, or a write over the operating
system's RAM can hang the TI-74. Its RESET button starts it again
through the power-on routine; since no checksum was made, it will
usually say `W27 contents may be lost`.

BASIC's error routine is `TRAP 8`, followed by an error number: it shows
the message (`E13 Not found`, `W30 Initialized`) and goes back to BASIC's
command loop, so it ends a cartridge. The numbers and messages are in
the appendix. A cartridge reports its own errors on the display.

A program that runs for a long time should look at the keyboard now and
then, so that BREAK can stop it (chapter \ref{display-and-keyboard}).
