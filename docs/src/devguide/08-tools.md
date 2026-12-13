# The toolchain {#the-toolchain}

Everything needed to build and test a cartridge is in the repository's
`tools` folder and needs nothing but Python 3:

| Tool | Does |
|---------------------|------------------------------------------------------|
| `tms7asm.py` | the assembler: TMS7000 source to a binary, a listing and a symbol file |
| `mkcart.py` | pads an image to 32 KB and writes the CRC; decodes and checks an image |
| `tms7emu.py` | the emulator: a TMS70C46 with a model of the TI-74's operating system, display, keyboard and DockBus devices |
| `tms7dis.py` | the disassembler |
| `flashcart.py` | puts an image in a bank of a Soigeneris FLASH or COMBO cartridge's chip image |

The development loop is short: edit, assemble, build the image, run it
in the emulator, and only then try it in MAME with real ROMs and burn it
for a real TI-74.

```text
python3 tools/tms7asm.py devkit/hello.asm -o build/hello.raw \
        -s build/hello.json -l build/hello.lst
python3 tools/mkcart.py build build/hello.raw build/hello.bin
python3 tools/mkcart.py info build/hello.bin
python3 tools/tms7emu.py build/hello.bin build/hello.json --entry hello
```

## The assembler

`tms7asm.py` assembles TMS7000 source in TI's style. A line is a label
(with or without a colon), an instruction or directive, its operands and
a comment after `;`:

```asm
loop:   lda     @table(b)       ; a byte from the table
        djnz    b,loop
```

**Operands.** `A` and `B`; `rN` for a register (`r92`); `%expr` for an
immediate value; `@expr` for a memory address and `@expr(B)` for an
address plus B; `*rN` for the byte a register pair points to; `pN` for a
peripheral register; `ST` for the status register; and a plain
expression for a jump's target. `MOVD` takes a 16-bit immediate
(`movd %4000h,r118`) or an indexed one (`movd %table(b),r5`).

**Numbers and expressions.** `123`, `0FFh`, `0x1F`, `0b101`, `'c'`, and
`$` for the current address; names; the operators `+ - * / % & | ^ ~ <<
>>` and parentheses; `hi(x)` and `lo(x)` for the bytes of a word.

```{=latex}
\needspace{14\baselineskip}
```

**Directives.**

| Directive | Does |
|------------------------|------------------------------------------------------|
| `org addr` | sets the address |
| `db` / `byte` | bytes and strings: `db 0C3h,"RC@"` (a `""` in a string is one quote) |
| `dw` / `word` | 16-bit words, high byte first |
| `cstr "text"` | a counted string |
| `ds n[,fill]` | n bytes of fill |
| `NAME equ expr`, `NAME = expr` | a constant |
| `NAME regdef n` | a register name: `IP regdef 5` makes `IP` mean r5 |
| `NAME macro p1,p2` ... `endm` | a macro; `\?` in its body becomes a number unique to each use |
| `include "file"` | reads another source |
| `assert expr[,"message"]` | stops the assembly if expr is 0 |
| `end` | the end of the source |

`header` and `romhash` lay down Forth74's dictionary and are of no use
elsewhere.

**Pseudo-instructions.** `incd rN` assembles `INC rN` and `ADC %0,r(N-1)`,
the TMS7000 having no 16-bit increment. A jump (`JMP`, `JZ`, `JNC` and
the rest) whose target is too far for its one-byte offset is made into a
`BR`, or an inverted jump around a `BR`, automatically.

**The `TRAP 20` byte.** The operating system's calls are a `TRAP`
followed by a data byte, which the assembler does not know about: write
the byte with `db` on the next line, or with a macro:

```asm
oscall  macro   fn
        trap    20
        db      fn
        endm
```

**Options.** `-o file` writes the binary, from the start address (4000h
by default, `--start` to change) to the last byte used; `-l file` a
listing with the address and bytes of every line; `-s file` the symbols
as JSON, which the emulator uses; `-D NAME=value` defines a name;
`--end` sets the end of the address range (C000h).

The assembler's encodings follow MAME's TMS7000 core, and the
repository's tests assemble every instruction form and compare the
result with MAME's tables (`tests/t_asm.py`).

## Building the image

`mkcart.py build raw.bin cart.bin` pads the binary with FFh to 32 768
bytes and writes the CRC at BFFEh--BFFFh. It refuses a binary longer than
32 763 bytes, keeping the last five bytes for TI's date and the CRC, and
warns if the header's word at 08h does not match where the code ends.

`mkcart.py info cart.bin` decodes an image: the signature, the type and
flags, the keyword table's end, the end of the code, the entry branch at
14h, every keyword with its address, and whether the CRC is right. It
reads TI's cartridges as well as yours.

## The emulator

`tms7emu.py` runs a cartridge image without the TI-74's ROMs. Its
processor is a TMS70C46, transcribed from MAME's, with the same cycle
counts; the operating system is modelled at the level a cartridge uses
it:

- `TRAP 20` routines 02h, 04h, 0Bh, 12h, 13h, 17h and 1Ah, and `TRAP 21`
  routine 16h, which ends the run;
- the input/output routine at F045h, with a set of DockBus devices:
  drives (devices 1--8 and 100--117) whose files are files on the
  computer named `100.NAME`, printers (10--19, 50--53) that write to a
  file named after the device (`12.OUT`), serial ports (20--27, 70--73,
  200, 230) that read the lines of `20.IN` and write `20.OUT` (for port
  20), a serial port with a loopback plug (22), and silence for any other
  number;
- the display, as a transcript of the lines shown;
- the keyboard, as keys typed in advance.

It is deliberately strict, to catch on a computer what would go wrong on
a TI-74:

- every operating system call fills r2--r31 and r93--r127 (all but
  r117:r118) with random numbers, as the real routines may use those
  registers;
- a poll of the keyboard with no key leaves a random value in r92;
- a write outside the cartridge's own RAM, to the operating system's RAM
  (except the line buffer and the file flags), to its registers other
  than the arguments of a call, to the peripheral file, or past the
  display's 31st column is a fault;
- a stack that reaches r75 is a fault;
- the line editor called without its buffer blanked, or with the wrong
  flags in r76, is recorded;
- the deepest the stack pointer has been at an operating system call is
  recorded.

From the command line it takes the image, the symbol file, the entry
label, a file of keys and a folder for the devices' files:

```text
python3 tools/tms7emu.py cart.bin cart.json --entry hello --input keys.txt --files work
```

Each line of the key file is typed and ended with ENTER. `{BREAK}` is a
BREAK that a poll can see, `{OFF}` the OFF key, and `{KEY:c}` the key c
for a poll. The display's lines are printed as they appear; `[key]`
marks a line left up while a key was awaited. At the end it prints why
it stopped, the cycles used and the stack's depth.

From Python, the `TI74` class does the same and more: `type()` queues
keys, `enter(addr)` sets up the entry as the operating system's
dispatcher would, `run()` runs, and `transcript`, `violations` and
`pab_log` (every request to the DockBus) can be inspected afterward.
`tests/t_devkit.py` tests the sample cartridge this way, and
`tests/session.py` drives Forth74.

What the emulator cannot tell you is whether the operating system really
behaves as modelled: it is the best reading of the ROMs and of asmtrm,
nothing more. Chapter \ref{what-is-not-known-yet} lists the points still
to be checked on a TI-74.

## The disassembler

`tms7dis.py image.bin base start [count]` disassembles a binary loaded at
`base` from `start`, in MAME's notation. It does not know that `TRAP 20`
is followed by a data byte, so the instruction after each operating
system call comes out wrong; skip the byte by hand.

## MAME

MAME's `ti74` driver runs the real operating system, so it is the next
step after the repository's emulator: `mame ti74 -cart build/hello.bin`,
with your own dumps of the TI-74's two ROMs installed where MAME expects
them. It has no DockBus, so file and device code cannot be tried there,
and it does not model the clock divider, so it runs cartridge code
faster than a TI-74 would.

## A real TI-74

The repository's cartridge programming guide describes putting an image
on a Soigeneris FLASH or COMBO cartridge with an XGecu T48 or TL866II
Plus programmer, from a Mac, a Linux machine or a Windows PC. Then type
the keyword at the BASIC prompt.
