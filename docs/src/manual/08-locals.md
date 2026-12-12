# Locals

A definition that juggles four or five values on the stack is hard to
write and harder to read. *Locals* give the values names for the length of
one run of the definition.

## Declaring locals

`{:` declares the locals of the definition being compiled, up to `:}`. The
names before `|` take their values from the stack when the definition
runs, the last name from the top of the stack. The names after `|` start
with no particular value. Anything from `--` to `:}` is a comment, usually
the definition's results. Inside the definition, a local's name gives its
value and `TO name` stores a new one.

```session
: DIST2 {: x1 y1 x2 y2 | dx dy -- d :}
  x2 x1 - TO dx  y2 y1 - TO dy  dx dx *  dy dy * + ;
1 2 4 6 DIST2 .          → 25
```

The same word without locals needs careful stack work:

```forth
: DIST2 ( x1 y1 x2 y2 -- d )  ROT - DUP * >R  SWAP - DUP * R> + ;
```

Locals hold cells only. A float can be kept in an `FVALUE` instead, or
simply passed on the float stack.

## Rules

- Locals hold cells. A double takes two locals.
- A definition can have up to 16 locals, and their names share 72 bytes
  (each name takes its length plus 2). More gives `Unsupported`.
- Locals can be used anywhere in the definition, inside `DO` loops too.
- Use `{:` once in a definition, before the locals are used; it usually
  comes straight after the name.
- The locals live on the return stack. `;`, `EXIT` and `DOES>` remove them,
  and a `THROW` caught by `CATCH` puts the return stack back as it was.
- A local's name hides any word of the same name until the definition
  ends.

`SEE` shows how locals are compiled: `LOCALS` builds the frame, `L@` and
`L!` reach a local by its cell number, and `LDROP` takes the frame away.

```session
: AVG3 {: a b c -- n :} a b + c + 3 / ;
SEE AVG3                 → : AVG3 LOCALS 3 3 L@ 2 L@ 1 +
                         → L@ 0 + 3 / LDROP 3 EXIT
10 20 33 AVG3 .          → 21
```

`(LOCAL)` is the standard building block underneath `{:`: it declares one
local named by a string, and a name of length 0 ends the list.
