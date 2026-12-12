# Locals

## Names for stack items

Some words need several values at once, and keeping them in order on the
stack gets hard. Take ax² + bx + c, worked out for x given a, b and c.
On the stack it needs care:

```session fresh
: QUAD ( x a b c -- y )  >R >R OVER DUP * * SWAP R> * + R> + ;
2 3 4 5 QUAD .           → 25
```

`>R` and `R>` park numbers on the *return stack* for a while, one more
juggling trick. It works, but it is hard to read. *Locals* give the values
names for the length of the word:

```session
: QUAD2 {: x a b c -- y :}  a x * x *  b x * +  c + ;
2 3 4 5 QUAD2 .          → 25
```

`{:` declares the locals, up to `:}`. Each name takes a value from the
stack, the last name from the top, so here x is 2, a is 3, b is 4 and c is
5. Inside the word, a local's name gives its value. Everything from `--`
to `:}` is a comment, by custom the word's results.

## Locals that change

Names after a `|` are locals that start without a value, for working
results. `TO name` stores a new value in any local.

```session
: DIST2 {: x1 y1 x2 y2 | dx dy -- d :}
  x2 x1 - TO dx  y2 y1 - TO dy  dx dx * dy dy * + ;
1 2 4 6 DIST2 .          → 25
```

That is the square of the distance from (1, 2) to (4, 6).

## Rules

- A word can have up to 16 locals.
- Locals hold ordinary numbers (cells), not floats.
- Locals can be used anywhere in the word, inside loops too.
- Locals belong to one run of the word: each time the word runs, it gets
  fresh ones.

Locals are no excuse for long words. But when a word really does need
four or five values, they make it far easier to write and to read.

```{=latex}
\begin{tipbox}
```
1. Write `VOLUME ( l w h -- v )` with locals.
2. Write `CLAMP ( n lo hi -- n' )`, which keeps n between lo and hi,
   with locals.
```{=latex}
\end{tipbox}
```

| Words in this lesson | |
|---|---|
| `{: :}` | declare locals |
| `TO` | change a local |
| `>R R>` | park numbers on the return stack |
