# Entry, running and exit {#entry-running-and-exit}

## Starting

When `RUN "HELLO"` is typed at the BASIC prompt, the operating system
searches the cartridge's keyword table, finds `HELLO`, and calls its
address with `CALL *` from its dispatcher in bank 1 (ROM). A cartridge
whose flags byte has bit 7 set is also started at power-on, by its last
keyword (chapter \ref{the-cartridge-image}).

At that moment:

- the return address into the dispatcher is on top of the stack, and the
  stack pointer is wherever the operating system had it, up among the
  registers it owns (the emulator enters with SP at 62h, two bytes above
  a stack at 60h);
- interrupts are taken to be on, as the emulator has them;
- the system ROM bank in view is the dispatcher's own, bank 1, unless it
  switches (not checked);
- the display shows whatever was there, the BASIC line just typed.

Nothing is known about what the dispatcher would do if the cartridge
returned to it with `RETS`. TI's Learn PASCAL never returns that way, and
neither does Forth74 nor the sample: they leave through the operating
system's function 16h (below). Treat the entry as a one-way street.

## The first instructions

The first thing a cartridge does is to put the stack where it wants it:

```asm
        dint
        mov     %1Fh,b          ; the first push lands in r32
        ldsp
        eint
```

`LDSP` loads SP from B, and interrupts are off for the two instructions
in which SP changes. Every operating system call, and every interrupt,
then pushes on this stack, from wherever SP is at the time; so SP must
always be well below r75, where the operating system keeps its own
registers, whenever the operating system can run, which with interrupts
on is all the time. How deep the operating system's own calls go is not
known. Forth74's stack starts at r32 and is never above r39 when it calls
the operating system, which leaves 35 bytes for the operating system's
pushes; under emulation that is ample, and nothing on a TI-74 is known to
need more.

## Who owns the registers

| Registers | Owner | Notes |
|------------|----------|------------------------------------------------------|
| r0, r1 (A, B) | anyone | scratch; operating system functions return values here (13h returns its status in B), so assume both change at every call |
| r2, r3 | operating system | used by the interrupt routines at any moment; never rely on them |
| r4--r74 | the cartridge | the operating system's display, keyboard and input/output functions are not known to touch them (ROM; asmtrm keeps its state in r59--r74 across such calls); the stack lives here too |
| r75--r127 | operating system | its variables and scratch; a cartridge writes only the ones it passes to a function (below) |

Of the operating system's registers, these are known:

| Register | Use | Source |
|------------|------------------------------------------------------|---------|
| r76 | flags of the line editor (function 02h): bit 7 clear and bit 3 set before editing, as Learn PASCAL sets them | ROM |
| r77 | the current BASIC token, when a BASIC subprogram is entered | ROM |
| r79 | BASIC's text pointer, walked downward by `TRAP 18` | ROM |
| r82 | line editor state, cleared before editing | ROM |
| r83 | the cursor column, 0 to 30, for functions 12h, 1Ah and the editor | ROM, asmtrm |
| r84:r85 | the limit of the floating-point stack | ROM |
| r86:r87 | the floating-point stack pointer | ROM |
| r88:r89 | a pointer: the buffer for function 0Ah, the source for `TRAP 15` | ROM, asmtrm |
| r92 | the character: in for function 12h, out of functions 02h, 04h and 13h | ROM, asmtrm |
| r101--r106 | source, destination and count of the block move at F189h | ROM |
| r107--r114 | ARG, the floating-point operand | ROM |
| r115, r116 | arithmetic scratch | ROM |
| r117--r124 | FPAC, the floating-point accumulator; r117:r118 also carries the PAB's address to the input/output routine | ROM, asmtrm |
| r125--r127 | arithmetic scratch | ROM |

Registers r76, r82, r83, r88, r89, r92, r117 and r118 are the ones a
cartridge sets, as arguments; the repository's emulator reports any
other change to r75--r127 as a fault.

A cartridge can keep its own values in r4 to r74 across operating system
calls, as far as is known. Forth74 does not rely even on that: it copies
r4 to r19 to RAM before each call and back after, and keeps everything
else that must survive a call in RAM, so that it would still work if
some function turned out to use one of its registers. The emulator
helps by scrambling r2 to r31 at every call, so that code that forgets
to save a register fails at once under test. A sample-sized cartridge
can do as `devkit/hello.asm` does and push what it needs on the stack
around each call.

## The RAM

The operating system uses 2000h to 21FFh. These addresses are known:

| Address | Use | Source |
|--------------------|--------------------------------------------------|----------|
| 2005h | the INT2 (timer) vector leads here | ROM |
| 2008h | the `TRAP 11` vector leads here | ROM |
| 201Fh | the indicator byte that function 00h shows; bits 0--3 light DEG, RAD, GRAD and STAT | asmtrm |
| 2024h | the flags of the file being handled by the input/output routine; Forth74 clears it before an open and after a close | Forth74 |
| 203Eh--208Dh | the line editor's 80-character buffer | ROM |
| 2044h | a formatting buffer, inside the line buffer (`TRAP 17` writes there) | ROM |
| 207Bh | the length of a file name for BASIC's `OPEN` | ROM (`LOAD.PGM`) |
| 20A9h | the head of the chain of BASIC subprograms loaded in RAM | ROM (`LOAD.PGM`) |
| 20DBh--20DCh | the end of the cartridge's keyword table, saved at power-on | ROM |
| 20E9h--20EBh | system pointers changed when a machine-code module is loaded; 20EAh--20EBh is the floor of the floating-point stack | ROM |
| 20F0h--20F1h | the pointer to the cartridge's vector block, saved at power-on | ROM |
| 2100h | asmtrm uses 30 bytes here as a buffer, as the CC-40 version uses its line buffer | asmtrm |
| 21E0h--21E1h | the end of the machine-code modules | ROM (`LOAD.PGM`) |

A cartridge must not write the operating system's RAM, apart from the
line buffer (which the editor fills) and the file flags at 2024h; the
emulator reports anything else.

The rest, 2200h to 3FFFh, is BASIC's: its programs, variables and loaded
subprograms. A cartridge has three choices:

1. **Use none of it,** as the sample does, keeping its data in registers
   and on the stack. BASIC's programs are left exactly as they were.
2. **Take all of it,** as Forth74 and Learn PASCAL do. Learn PASCAL asks
   "Erase program (y/n)?" first; Forth74 says in its manual that BASIC
   needs `NEW ALL` after it. When the cartridge is left, BASIC's own
   pointers no longer describe what is in its memory, and `NEW ALL`
   resets them.
3. **Share it with BASIC,** by taking memory the way TI's `GETMEM`
   subprogram does for machine code, through the pointers at 20E9h and
   21E0h. How that works has not been worked out.

The RAM keeps its contents while the TI-74 is off. A cartridge that keeps
data there from one run to the next must check it on each entry, since
BASIC may have used the memory in between: Forth74 keeps a block at 2200h
with a mark (`F74`), a checksum of the dictionary, and the id of the ROM
build that made it, and starts cold if any of them is wrong. Whether
the power-on routine or `RUN` leave 2200h and up alone has not been
checked on a TI-74.

## Leaving

A cartridge leaves with

```asm
        trap    21
        db      16h
```

`TRAP 21` is the operating system's jump: it goes to function 16h and
does not come back. Function 16h (CBA0h in bank 0) resets the stack and
returns to BASIC's command loop, the BASIC prompt; Learn PASCAL leaves
the same way (ROM). Nothing needs cleaning up first: the stack is reset,
and the display is the operating system's again.

If the cartridge used 2200h--3FFFh, type `NEW ALL` before using BASIC.

There is no known operating system function a cartridge should call to
switch the TI-74 off. Clearing bit 2 of port B switches it off at once,
but perhaps without what the operating system does to keep the RAM
safely; leave to BASIC and press OFF there.

## When things go wrong

The operating system has no safety net for a cartridge: a jump into the
wrong place, a stack that runs into r75, or a write over the operating
system's RAM can hang the TI-74. Its RESET button starts it again. Forth74 keeps a checksum of its dictionary for this reason, and
checks it at each entry.

BASIC's error routine is `TRAP 8`, followed by an error number; it never
returns, and expects BASIC's state, so it is not for a cartridge. A
cartridge reports its own errors on the display.

A program that runs for a long time should look at the keyboard now and
then, so that BREAK can stop it (chapter \ref{display-and-keyboard}).
