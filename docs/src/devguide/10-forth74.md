# How Forth74 is built {#how-forth74-is-built}

Forth74 is a large cartridge, 32 754 of its 32 768 bytes used, and it
meets every problem of the earlier chapters. This chapter shows how it
solves them, as a worked example; the sources are in the repository's
`src` folder.

## The sources

| File | Holds |
|------------------|------------------------------------------------------|
| `src/forth74.asm` | the register names, the memory map, the macros, the cartridge header and the entry |
| `src/hal.asm` | everything that calls the operating system: display, keyboard, files |
| `src/prims.asm` | the words written in machine code |
| `src/float.asm` | the decimal floating-point engine |
| `src/kernel.fth`, `src/float.fth`, `src/tools.fth` | the words written in Forth, compiled by `tools/meta.py` into `src/kernel_hl.asm` |

`python3 tools/build.py` runs the metacompiler, the assembler and
`mkcart.py`, and writes `build/forth74.bin`, its listing and its symbols.
The build is reproducible: the same sources always give the same image.

## The header and the entry

The header is the one of chapter \ref{the-cartridge-image}, with flags
9Eh and two keywords: `FORTH`, which `RUN` finds, and `@F`, the last in
the table, which the operating system starts at power-on because bit 7
of the flags is set (as Learn PASCAL's `@$@P` is). `@F` decides whether
the TI-74 should come back in Forth: only if Forth74 was what switched it
off, which `hal_off` marks by leaving the letters `ON` in a volatile
variable just before it calls routine 1Dh. Every entry clears the
volatile variables, so after `BYE`, after RESET in the middle of Forth,
or after a session in BASIC, the mark is gone and `@F` hands the TI-74
to BASIC's command loop, with BASIC's memory untouched:

```asm
        db      "HTROF",5       ; FORTH
        dw      cart_entry
        db      00h,00h         ; the first keyword: the search ends here
        db      0FFh,0FCh
        db      00h,0C4h
forth_end   equ $-1
        db      "F@",2          ; @F: what the OS starts at power-on
        dw      auto_entry
        dw      forth_end-$+1   ; back to FORTH's last byte
        db      0FFh,0FCh
        db      00h,0C4h
cmdtab_end  equ $-1

auto_entry:
        lda     @V_ON
        cmp     %'O',a
        jnz     ae_basic
        lda     @V_ON+1
        cmp     %'N',a
        jz      cart_entry
ae_basic:
        trap    21              ; BRPAG 16h: BASIC's command loop
        db      16h
```

Starting Forth only after Forth was switched off matters because Forth's
memory overlaps BASIC's: a cartridge that always started would write its
stacks over the variables of a BASIC program left in memory. The mark is
two bytes, so the chance that BASIC leaves them there by accident is one
in 65 536, and even then the dictionary's own checksum makes Forth start
cold rather than trust a dictionary that is not its own.

The entry moves the stack to r32, sets up Forth's own stacks in RAM,
clears its volatile variables, clears the display and starts the Forth
system:

```asm
cart_entry:
        dint
        mov     %STACK_INIT,b   ; 1Fh: the machine stack from r32 up
        ldsp
        eint
        movd    %R0,RS          ; the return stack, in RAM
        movd    %S0,PS          ; the data stack, in RAM
        ...
        call    @hal_init       ; clear the display
        movd    %boot_thread,IP
        NEXT
```

`BYE` sets BASIC's memory up empty with routine 0Fh, which leaves the
dictionary alone, and leaves with `TRAP 21` and routine 16h. OFF at the
prompt or in a key wait, and KEYIN's switch-off after nine minutes, do
the same with routine 1Dh, after closing any open file, sealing the
dictionary and leaving the mark for `@F`.

## The registers

| Registers | Use |
|-------------|------------------------------------------------------|
| r4:r5 | IP, the instruction pointer of the threaded code |
| r6:r7 | W, the word being executed |
| r8:r9 | the data stack pointer, pointing to the second item |
| r10:r11 | the top of the data stack |
| r12:r13 | the return stack pointer |
| r14--r19 | scratch pairs that survive operating system calls |
| r20--r31 | scratch that never has to survive one |
| r32 up | the machine stack, never above r39 at an operating system call |

The data and return stacks are in RAM, not on the machine stack, so that
the machine stack stays short and far from r75 whatever a program does.

## The RAM

| Address | Holds |
|--------------|------------------------------------------------------|
| 2200h--2211h | the system block: the mark `F74` and a version, a checksum of the dictionary, the id of the ROM build, `HERE`, `LATEST`, `BASE`, `DWELL` and `PRECISION` |
| 2212h--39EFh | the user's dictionary |
| 39F0h--3A1Fh | the floating-point work area |
| 3A20h--3ABFh | the floating-point stack |
| 3AC0h--3E7Fh | the volatile area: variables, the copy of r4--r19 kept during operating system calls, the input buffers, `PAD`, the line buffer, the PAB and the record buffer |
| 3E80h--3EFFh | the data stack |
| 3F00h--3FFFh | the return stack |

The volatile area is set up again at every entry. The system block and
the dictionary persist: at entry Forth74 checks the mark, the build id
and the checksum, and starts "warm" with the old dictionary if all three
are right, or "cold" with an empty one if not. The build id is a hash of
the ROM image, built once with the id as 0: any change to the code, whether
it comes from the sources or from the tools that turn them into code,
gives a new id, so a dictionary made by another build is never trusted,
and an unchanged image keeps its id.

## Talking to the operating system

Every operating system call is in `src/hal.asm`, and each public routine
there follows one pattern:

```asm
hal_page:
        call    @os_save        ; r4-r19 to RAM
        oscall  17h             ; clear the display
        clr     a
        sta     @V_COL          ; Forth's own column count, in RAM
        call    @os_rest        ; r4-r19 back
        rets
```

Arguments and results pass through RAM variables (`V_TMP`, `V_RES`)
rather than registers, and `os_save` and `os_rest` copy r4 to r19 to RAM
and back, so nothing Forth needs is in a register the operating system
could touch. Forth74 uses routines 02h, 04h, 0Bh, 0Fh, 12h, 13h, 17h and
1Ah, the jumps to 16h and 1Dh, and the input/output routine at F045h;
nothing else.

The display follows chapter \ref{display-and-keyboard}: `EMIT` keeps a
column count, sets r83 from it before each call of routine 12h (routine
17h leaves r83 at 30), holds a full line for `DWELL` polls of the
keyboard (or until a key), and clears the display. `KEY` waits with
routine 04h.
`KEY?` and the BREAK check poll with 13h; a key seen by the BREAK check
that is not BREAK is kept for the next `KEY`, and OFF counts as BREAK.
The BREAK check runs once every 256 branches of the threaded code: each
branch counts down a register (`TICK`), and when it reaches zero the
check is made. `ACCEPT` and the interpreter read lines with the line
editor, putting the key that cleared the last output in as the first
character, at 208Dh, and copy the line out from 208Dh downward.

## Files

The DockBus layer, `hal_fopen`, `hal_fcmd` and `hal_fclose`, follows
chapter \ref{files-and-devices}: one PAB, one record buffer of 128 bytes,
one file open at a time, the open file's flags at 2024h cleared before an
open and after a close. It knows nothing about kinds of device: a spec
such as `100.NAME`, `12` or `20.B=9600` is split into the device number
and the options, which go to the device as they are. The record length
the device asks for is kept, but never more than the buffer. When a
program opens a file while `INCLUDE` is reading one, `INCLUDE`'s file is
closed and reopened later where it left off.

## Testing

Forth74 is tested in the emulator at every change: the assembler against
MAME's tables, the processor core, 174 core word tests, 54 system
scenarios, random arithmetic, about 7300 floating-point checks against
Python's `decimal` module, every function against mpmath, every example
program, every session in its documents, and Gerry Jackson's Forth-2012
test suite. All of it runs both under the model of the operating system
and, with `FORTH74_REAL=1`, under TI's own ROMs; the second found the
column and line-order mistakes that versions before 2.1.2 had. The emulator's strictness (chapter \ref{the-toolchain}) is
the point: the random registers after each call, the faults for writes
outside Forth's RAM and for a stack near r75, and the random r92 after
an empty poll have each caught real mistakes.
