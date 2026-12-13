# Running Forth74 {#running-forth74}

1. Set the bank switches to the bank that Forth74 went into (the table in
   section \ref{switches}). For bank 10 on a V3 or COMBO cart, switch 4 is
   up, 3 down, 2 up and 1 down.
2. Set the P switches ON (down). On the COMBO, leave the slide switch on
   the flash; the W switch makes no difference.
3. With the TI-74 off, plug the cart in. Switch the TI-74 on and type
   `RUN "FORTH"` at the BASIC prompt. Forth74 starts and shows its
   banner:

```{=latex}
\begin{center}
\includegraphics[width=4.8in]{lcd-cartridge-banner.pdf}
\end{center}
```

`cold` means that Forth74 has just made a new, empty dictionary for your
words, and 6110 is the number of bytes free for them. The next time you
enter Forth the banner normally says `warm`, and the words you defined are
still there. Switched off in Forth, the TI-74 comes back on in Forth by
itself; after `BYE` it comes back on in BASIC.

Change the switches only with the TI-74 off. The other programs on the
cart, such as Learn PASCAL, use the TI-74's program memory, where Forth74
keeps its dictionary, so `SAVE` your words before you run another bank's
program. The reference manual and the tutorial take it from here.
