# What is not known yet {#what-is-not-known-yet}

This chapter gathers every point of the guide that rests on a single
source or on none, and says how to settle it. Most can be settled in a
few minutes on a TI-74 running Forth74, with the short programs below;
some need MAME's debugger with the TI-74's ROMs, which can stop at the
cartridge's entry and show the registers.

The programs use Forth74's `MCALL`, which loads registers r0 to r15 from
the 16 bytes at `MREGS`, calls a machine-code routine, and stores the
registers back there afterwards. Each routine is given as the bytes to
lay down with `C,`, assembled with the repository's assembler from the
source beside it. They call the operating system from inside `MCALL`,
which is safe: Forth74 puts its own registers back afterwards.

## Settling the keyboard questions

**The poll (routine 13h).** The ROM reading made for Snek74 and the
working asmtrm disagree on what B means after the poll (chapter
\ref{operating-system-services}); Forth74 2.1.1 follows asmtrm. This
routine polls once and returns the status in B and the key in A:

```asm
        trap    20              ; EB 13
        db      13h
        mov     r92,a           ; 12 5C
        rets                    ; 0A
```

`KWATCH` polls n times and then shows, for each value B took, how many
times it came and the key code last seen with it:

```forth
HEX
CREATE KS  EB C, 13 C, 12 C, 5C C, 0A C,
DECIMAL
CREATE NB 512 ALLOT  CREATE KB 256 ALLOT
: KWATCH ( n -- )  NB 512 ERASE  KB 256 ERASE
   0 ?DO KS MCALL  MREGS 1+ C@  DUP 2* NB + 1 SWAP +!  MREGS C@ SWAP KB + C!
   LOOP
   256 0 DO I 2* NB + @ ?DUP IF
      ." B=" I . ." x" . ." key " KB I + C@ . CR THEN LOOP ;
```

Type `3000 KWATCH`, and while it runs press A three times, then hold
it down for a second. If asmtrm is right, one line reads `B=0 x3 key 65`
(or near it: a press can fall in between) and the other values of B came
many times; then Forth74 2.1.1 reads the keyboard correctly. If instead
B=255 is the rare value that comes with key 65, the Snek74 reading is
right, and Forth74's three tests of B in `src/hal.asm` (`cmp %0,b`)
must become `cmp %0FFh,b`, as they were before 2.1.1.

The same thing shows without any program: with the poll misread, the
lines of `: T 10 0 DO I . CR LOOP ; T` would not pause, and `KEY?` would
say a key is waiting when none is.

**BREAK and OFF.** `: KEYCODES BEGIN KEY DUP . 13 = UNTIL ;` shows the
code of each key until ENTER. Press BREAK, then the arrows, CLR, RUN and
SHIFT 7, and note the codes. Then press OFF: it either shows its code
(E6h is 230, E7h 231) or switches the TI-74 off from inside routine 04h,
which is worth knowing too.

## The operating system's registers and stack

How far the operating system's routines push on the stack, and whether
any of them uses registers between r40 and r74 for itself, decide how
much room a cartridge must leave above its stack and where it can keep
values across a call. This routine fills r40--r74 with a pattern, calls
routine n, and reports how many of them changed, the stack pointer, and
the highest register changed:

```asm
        mov     %35,b           ; r40 .. r74
f1:     mov     b,a
        xor     %0A5h,a
        sta     @39(b)          ; r(39+b) := b xor A5h
        djnz    b,f1
        trap    20
        db      13h             ; the routine to try: offset 0Bh
        clr     r15             ; how many changed
        clr     r14             ; the highest changed
        mov     %35,b
f2:     mov     b,a
        xor     %0A5h,a
        cmpa    @39(b)
        jz      f3
        inc     r15
        mov     r14,a
        jnz     f3
        mov     b,a
        add     %39,a
        mov     a,r14
f3:     djnz    b,f2
        stsp                    ; B = SP
        mov     r15,a
        rets
```

```forth
HEX
CREATE RT  52 C, 23 C, 62 C, 25 C, A5 C, AB C, 00 C, 27 C, CA C, F8 C, EB C,
 13 C, D5 C, 0F C, D5 C, 0E C, 52 C, 23 C, 62 C, 25 C, A5 C, AD C, 00 C, 27 C,
 E2 C, 0B C, D3 C, 0F C, 12 C, 0E C, E6 C, 05 C, 62 C, 28 C, 27 C, D0 C, 0E C,
 CA C, EB C, 09 C, 12 C, 0F C, 0A C,
DECIMAL
: OSREGS ( n -- )  RT 11 + C!  RT MCALL
   ." changed " MREGS C@ .  ." SP r" MREGS 1+ C@ .  ." top r" MREGS 14 + C@ . ;
```

`19 OSREGS` tries routine 13h, `23 OSREGS` routine 17h, and `4 OSREGS`
routine 04h (press a key). The emulator, which models the routines in
Python, answers `changed 0 SP r33 top r0` for each. On a TI-74, the
operating system's pushes land just above the stack pointer: if the
registers changed run without a gap from r40 up to the top register
shown, they are the stack, and the top shows how deep the routine went;
a change far above the rest is a register the routine uses for itself.

## The list

| Question | Matters because | How to settle it |
|-----------------------------|----------------------------------|---------------------------------|
| What B means after routine 13h | every poll of the keyboard | `KWATCH`, above |
| Which of E6h and E7h is BREAK, and whether OFF reaches a program | stopping programs; switching off | `KEYCODES`, above |
| How deep the operating system's routines push, and whether they use r40--r74 | where a cartridge's stack and values can be | `OSREGS`, above |
| The stack pointer, the status register and the bank at entry | how much a cartridge may assume | MAME's debugger: a breakpoint at the cartridge's entry |
| What vectors 2 and 3 and the bytes at 4010h--4013h are for | a header with other values | the ROM at D049h and the code that uses 20F0h, in MAME |
| Whether the keyword search tells small letters from capitals, and the longest name | naming keywords | `RUN "forth"` on a TI-74; a cartridge with a long name |
| What `RETS` from a keyword does | a cartridge that would return | the dispatcher at D258h--D269h, in MAME |
| Whether the power-on routine and `RUN` leave 2200h--3FFFh alone | keeping data between runs | Forth74's `warm` after `BYE`, `RUN "FORTH"`, and off and on (the manual's bring-up checklist) |
| How fast cartridge code runs (the clock divider, P24) | timing loops, `MS`, `DWELL` | `HEX 18 P@ . DECIMAL` shows P24; time a loop with a stopwatch and compare with the emulator's cycles |
| What the display shows for codes 80h--FFh | other characters | `: CH 256 128 DO I EMIT LOOP ;` |
| Which bits of 201Fh (and nearby bytes) drive which indicators | using the indicators | write a value to 201Fh with `C!`, call routine 00h (`EB 00 0A` with `MCALL`), look, and put the old value back |
| Whether routine 04h switches the TI-74 off after a time, as the BASIC prompt does | battery life while a cartridge waits | leave Forth74 waiting for a key for 15 minutes |
| What the input/output routine does with A, and what it leaves in r117:r118 | calling F045h | the routine at F5AEh, in MAME |
| Whether the open file's flags at 2024h mean what Forth74 takes them to | opening files | a drive: open, close and open again from Forth74 (the manual's checklist) |
| How BASIC reaches the subprograms of kind 48h and 49h, and whether `CALL` can reach a cartridge keyword | cartridges of BASIC subprograms | TI's Mathematics cartridge, in MAME |
| How to take RAM the way `GETMEM` does | sharing memory with BASIC | the pointers at 20E9h and 21E0h, and `LOAD.PGM` |
| The arguments of routines 1Bh, 1Ch, 1Fh, 52h and the file routines 40h--4Eh | using more of the operating system | the ROM, in MAME, against what BASIC does with them |
| The cartridge connector's pin-out, and what a RAM cartridge looks like to a program | building hardware | a cartridge board and a meter |

Anything settled belongs in this guide and in Forth74's emulator, whose
model of the operating system is only as good as what is known; the
repository's issue tracker is the place to report it.
