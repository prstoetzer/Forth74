# The monitor {#the-monitor}

`MONITOR` looks inside the TI-74's memory a byte at a time and runs
machine code under control, as the monitors of the early home
computers did. It needs `OPCODES` and `DISASM`, which shows machine code
as instructions, and the three take about fifteen seconds to load
(`SAVE` and `OLD` keep them, as chapter \ref{assembling-on-the-ti-74}
shows for the assembler):

```session fresh
INCLUDE 100.OPCODES  INCLUDE 100.DISASM  INCLUDE 100.MONITOR
→ MONITOR loaded: MON for help
MON                      → D U M G R F C S L W: hex
```

`MON` shows the commands as a reminder. Each is typed at the Forth
prompt, and every number it takes is hexadecimal, whatever `BASE` is;
the register numbers of `R` are decimal, as their names are.

| Command | Does |
|---------------|------------------------------------------------------------|
| `D addr` | shows memory, 8 bytes a line; ENTER or the down arrow shows the next 8, the up arrow the 8 before |
| `U addr` | shows the instruction at addr; ENTER or down shows the next |
| `M addr` | shows a byte to change: two hex digits replace it and go on to the next, ENTER or down keeps it, up goes back |
| `G addr` | calls the code at addr with `MCALL`, then shows A and B |
| `R` | shows the registers that `MCALL` loads and keeps, r0 to r15 from `MREGS`, four a screen |
| `R n hh` | sets register n (0--15) to hh |
| `F from to hh` | fills memory from from to to with hh |
| `C from to n` | copies n bytes from from to to |
| `S from to hh` | shows each place hh is, ENTER for the next; `No more` at the end |
| `L addr file` | `BLOAD`s a file to addr |
| `W addr n file` | `BSAVE`s n bytes from addr |

`D` and `U` go on from where they were left when no address is given.
Any other key leaves a display, and BREAK stops any command.

## A session

`MUL8`, kept in `100.MULCODE` in chapter
\ref{running-machine-code-from-forth}, is loaded into a buffer, looked
at, tried and changed. The addresses depend on what has been loaded
before; here the buffer is at 2FA3h:

```session
CREATE BUF 16 ALLOT  BUF 16 0 FILL  HEX BUF U. DECIMAL   → 2FA3
L 2FA3 100.MULCODE       → 0002 bytes
U 2FA3  «↵» «x»          → 2FA3 MPY B,A
                         → 2FA4 RETS
R 0 C8
R 1 96
G 2FA3                   → A=75 B=30
D 2FA3  «x»              → 2FA3 6C 0A 00 00 00 00 00 00
S 2FA3 2FB2 0A  «x»      → 2FA4
```

`U` shows the two instructions, `R 0 C8` and `R 1 96` set A and B to
200 and 150, `G` runs the routine, and A:B is 7530h, 30000. `D` shows
the bytes and `S` finds the `RETS`, 0Ah. `M 2FA5` could now type a
routine in by hand after it, two digits an instruction byte, or `F`
clear the buffer with `NOP`s (`F 2FA3 2FB2 0`).

## Finding a fault

When a routine does not do what it should:

- `U` the code and compare it with the source: a wrong operand or a
  jump to the wrong place shows at once.
- Set its registers with `R`, run it with `G`, and look at the
  registers and memory afterwards with `R` and `D`.
- To stop part of the way, put a `RETS` (0Ah) where it should stop,
  with `M`, and `G` it: the registers show the state at that point.
  Put the old byte back afterwards.
- A routine that never returns needs the reset; keep the source and a
  `SAVE`d dictionary on the drive before trying it.
