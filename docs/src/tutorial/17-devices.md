# Printers, ports and other devices

## Everything is a file

A printer, a serial port and a modem are DockBus devices just like the
drive, each with its own number, and the same file words work with all of
them. The spec is the device's number, with any settings after a period.

| Device | Usual number |
|--------|--------------|
| PC-324 printer | 12 |
| HEXTIr or HX-3000 serial port | 20 |
| StarDust adapter: USB, DB-25 | 26, 27 |
| HX-3100 modem | 70 |
| BackPack or HEXTIr drive | 100 |
| HEXTIr clock | 230 |

## Printing

A printer opens for writing with just its number, and each `WRITE-LINE`
prints a line:

```session fresh
: PRINT-LIST  S" 12" W/O OPEN-FILE THROW >R
  S" Shopping list" R@ WRITE-LINE THROW
  S" - coax connectors" R@ WRITE-LINE THROW
  R> CLOSE-FILE THROW ;
PRINT-LIST
```

`>R` keeps the file id on the return stack while the word runs, and `R@`
copies it back each time it is needed.

## A serial port

A serial port opens `R/W`, for reading and writing at once, with its
settings after the period: here 9600 baud, 8 data bits, no parity, 1 stop
bit, and `T=C` to pass characters on as they arrive.

```session
S" 20.B=9600,D=8,P=N,S=1,T=C" R/W OPEN-FILE THROW VALUE PORT
S" Hello from my TI-74" PORT WRITE-LINE THROW
```

`READ-LINE` gives whatever has arrived at the port. When nothing has, it
gives an empty line rather than the end of the file, so a program simply
reads the port again and again:

```session
PAD 80 PORT READ-LINE THROW . .    → -1 0
PORT CLOSE-FILE THROW
```

That is a true flag and a length of 0: nothing has arrived yet. The
example program `TERM` turns the TI-74 into a small terminal this way.

## Which devices are there?

The example program `DEVICES` asks every device number whether a device
is there, and what kind it is, a line for each. With a printer, a serial
port and a drive connected it shows something like:

```session nv
INCLUDE 100.DEVICES
DEVICES                  →  12 display
                         →  20 datacom
                         → 100 storage
```

On a real DockBus each absent device takes a moment to time out, so the
whole scan takes a while.

```{=latex}
\begin{tipbox}
```
1. Change `PRINT-LIST` to print the numbers 1 to 10 and their squares, a
   line each.
2. Write `SEND ( c-addr u -- )` that opens port 20, sends a line and
   closes it again.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `R/W` | open for reading and writing |
| `>R R@ R>` | keep a value on the return stack |
