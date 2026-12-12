# Setting up Linux {#setting-up-linux}

minipro was written for Linux and other Unix systems, so on Linux it is
the natural choice. It needs version 0.7.4 or later: earlier versions
predate most of minipro's work on the T48.

## Installing minipro

Some distributions package minipro. If yours does, install the package and
check `minipro -V`; a version older than 0.7.4 is better replaced by one
built from source, which takes a minute. First the tools it needs; on
Debian, Ubuntu and their relatives:

```text
sudo apt-get install build-essential pkg-config git \
    libusb-1.0-0-dev zlib1g-dev
```

On Fedora:

```text
sudo dnf install make pkg-config git gcc libusb1-devel \
    zlib-ng-compat-devel
```

Then fetch the 0.7.4 release, build it and install it:

```text
git clone --branch 0.7.4 https://gitlab.com/DavidGriffith/minipro.git
cd minipro
make
sudo make install
```

Leave out `--branch 0.7.4` to get the newest code instead of the release.

## Letting your user use the programmer {#letting-your-user-use-the-programmer}

Without further setting up, only root can use the programmer, and minipro
run as anyone else says `No programmer found.` minipro comes with udev
rules that give the programmer to the user at the machine and to the
`plugdev` group. From the `minipro` folder of the build:

```text
sudo cp udev/*.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
sudo udevadm trigger
sudo usermod -a -G plugdev $USER
```

Then log out and in again. On a system without a `plugdev` group, leave
out the last command. A packaged minipro usually installs the rules
itself.

## Python and Forth74

Python 3 and Git come with most distributions; if not, install them
(`sudo apt-get install python3 git` on Debian and Ubuntu). Then get
Forth74:

```text
git clone https://github.com/prstoetzer/Forth74.git ~/Forth74
```

Plug the programmer in, with its socket empty, and ask minipro what it
can see:

```text
minipro -k
```

It should report `Found T48` (or `Found TL866II+`) and the programmer's
firmware version. With a T48 it also says
`Warning: T48 support is not yet complete!`, which minipro prints whenever
it finds a T48; carry on. A warning about the firmware version is only a
warning too.

The machine is ready. Go on to chapter \ref{programming-with-minipro}.
