# Programs in files

From here on, the lessons use a DockBus drive: the HEXTIr's SD card or the
BackPack, which the TI-74 knows as device 100.

## Writing on a computer

Typing long programs on the TI-74's keyboard is slow, and a definition
typed wrongly has to be typed again. It is far easier to write programs
on a computer, in any text editor, save them on the drive's SD card, and
load them into Forth with `INCLUDE`. Here is a small program, saved on the
card as `CONVERT`:

<!--FILE:100.CONVERT-->

`INCLUDE` reads the file a line at a time and handles each line just as if
it had been typed:

```session fresh
INCLUDE 100.CONVERT      → CONVERT is loaded
100 C>F .                → 212
26 MI>KM .               → 41
```

The spec `100.CONVERT` means the file `CONVERT` on device 100. A file can
be loaded again after it has been changed: the lines at its top use a
marker, `-CONVERT`, to remove the old version first. (`[DEFINED]` tests
whether the marker exists yet, and `[IF] ... [THEN]` runs `-CONVERT` only
if it does.)

## Mistakes in files

When a line of a file has an error, `INCLUDE` stops and shows the line
number before the message. This file has a typing mistake on line 4:

<!--FILE:100.BROKEN-->

```session
INCLUDE 100.BROKEN       → L4: DOUBEL ?
```

Correct the file on the computer and load it again.

## Rules for files

- Lines can be up to 128 characters long.
- A `(` comment can run over several lines.
- A file cannot `INCLUDE` another file. `REQUIRE 100.NAME` loads a file
  only if it has not been loaded already, which suits a file of words that
  several programs use.
- The HEXTIr treats a line break inside double quotes as part of the line,
  so keep the `"` characters on each line in pairs.

## Saving your work

`SAVE 100.NAME` saves the whole dictionary, everything you have defined,
in a file, and `OLD 100.NAME` brings it back. This is the way to keep work
typed on the TI-74 itself, and to come back to it after using BASIC:

```session
: HELLO  ." Hello again" ;
SAVE 100.MYWORK
COLD                     → Forth74 2.3.3 cold 6110 free
HELLO                    → HELLO ?
OLD 100.MYWORK
HELLO                    → Hello again
```

A dictionary saved with one version of the cartridge can only be loaded
by the same version, so keep the source files of anything important.

```{=latex}
\begin{tipbox}
```
1. Add `IN>CM ( inches -- cm )` to `CONVERT`, rounding to the nearest
   centimetre, and load the file again.
2. What happens if you `INCLUDE 100.CONVERT` twice? Why?
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `INCLUDE REQUIRE` | load a file |
| `MARKER [DEFINED] [IF] [THEN]` | make a file loadable again |
| `SAVE OLD` | save and restore the dictionary |
