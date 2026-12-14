# The editor {#the-editor}

## EDITOR: programs written on the TI-74 {#lib-editor}

Most Forth74 programs are written on a computer and loaded from a drive.
`EDITOR` makes the TI-74 enough on its own: the source of a program is
kept in RAM as lines of up to 80 characters, edited with the TI-74's own
line editor as BASIC's lines are, compiled with RUN, and saved to a
drive as a file that `INCLUDE` reads like any other.

`EDIT` opens the source at its first line, or at the line where the last
compilation stopped. Each line is shown in the line editor, where the
arrows, INS, DEL and CLR work as usual, and ENTER keeps the line and
goes on to the next; after the last line, ENTER starts a new one. The
other keys:

| Key | Does |
|--------|-----------------------------------|
| ENTER, down arrow | keeps the line, and goes to the next |
| up arrow | keeps the line, and goes to the one above |
| FN up, FN down | the first line; the end, after the last line |
| FN I | a new, empty line above this one |
| FN D | takes the line out (and keeps it) |
| FN V | puts the line taken out back, above this one |
| FN S | saves the source to a file: the line shows `Save 100.` and the last file's name, to change; ENTER saves |
| FN L | shows which line this is, how many there are, and the bytes free |
| RUN | leaves the editor and compiles the source |
| BREAK, OFF | leaves the editor |

RUN compiles the source as `INCLUDE` compiles a file, after forgetting
everything the last compilation defined, so that a program can be
corrected and run again without filling the dictionary. If a line goes
wrong, the error says which line (`L3: FOO ?`), and the next `EDIT`
starts at that line.

```session fresh
INCLUDE 100.EDITOR
EDIT «: CUBE DUP DUP * * ;↵3 CUBE .↵{RUN}» → 27
4 CUBE .                 → 64
LIST                     → : CUBE DUP DUP * * ;
                         → 3 CUBE .
```

`EDIT` opened the empty source; the two lines typed were kept, and RUN
compiled them, defining `CUBE` and then running the second line. `LIST`
shows the source. To keep it, `EDIT` again, FN S, type a name after
`Save 100.` (`Save 100.CUBE`) and press ENTER; `INCLUDE 100.CUBE` then
loads it without the editor, and `EDIT 100.CUBE` brings it back for more
changes.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `EDIT` | "name" -- | edits the source; with a file name, loads that file into it first |
| `BUILD` | -- | compiles the source, as RUN does in the editor |
| `LIST` | -- | shows the source, a line at a time |
| `NEW` | -- | empties the source, and forgets what it compiled |
| `LINES` | -- n | a `VALUE`: how many lines the source has |

The source has room for 1500 bytes, which is about thirty lines of
average length; `3000 CONSTANT /SOURCE` before loading the editor gives
more. The editor itself takes 3688 bytes with its 1500, which leaves
2422 for what the program compiles to.

`EDIT 100.NAME` loads a file into the source, so the editor can also be
used to correct a program that came from a computer, if its lines fit:
the editor's lines are those of the TI-74's line editor, 80 characters,
fewer than the 128 a drive's record and `INCLUDE` take. A file with a
longer line is refused with `Line over 80`, and one too big for the
source with `Source full`; either way the source and the name it is
saved under stay as they were, and the file is closed. The examples all
fit (`tests/t_repo.py` checks it); most libraries and applications have
longer lines, and are for `INCLUDE`, not the editor.

```session
EDIT 100.WIDE            → Line over 80
LIST                     → : CUBE DUP DUP * * ;
                         → 3 CUBE .
```

The file is read twice, first to see that it fits, then into the
source. Should the drive fail between the two, what was read stays, and
the editor forgets the file's name, so that saving cannot put part of a
file in place of the whole.
