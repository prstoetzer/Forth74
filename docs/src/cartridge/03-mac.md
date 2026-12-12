# Setting up a Mac {#setting-up-a-mac}

XGecu's own program, Xgpro, runs only on Windows, and running it in a
Windows virtual machine on a Mac is unreliable: the virtual machine may
see the programmer only as a generic USB device, and Xgpro then runs in
demo mode. minipro, an open-source program for XGecu's programmers, runs
on the Mac itself, on Apple silicon and on Intel.

1. Install Homebrew, if the `brew` command is not there already, with the
   command given on `brew.sh`. Its installer also installs Apple's command
   line tools, which bring `git` and `python3`.
2. Install minipro, and check its version, which should be 0.7.4 or
   later:

   ```
   brew install minipro
   minipro -V
   ```

3. Get Forth74:

   ```
   git clone https://github.com/prstoetzer/Forth74.git ~/Forth74
   ```

4. Plug the programmer in, with its socket empty. A Mac laptop with Apple
   silicon may ask whether to allow the accessory to connect: click Allow.
   Then ask minipro what it can see:

   ```
   minipro -k
   ```

   It should report `Found T48` (or `Found TL866II+`) and the programmer's
   firmware version. With a T48 it also says
   `Warning: T48 support is not yet complete!`, which minipro prints
   whenever it finds a T48; carry on. A warning that the firmware is out of
   date, or newer than expected, is only a warning too.

The Mac is ready. Go on to chapter \ref{programming-with-minipro}.
