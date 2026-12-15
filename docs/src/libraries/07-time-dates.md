# Time and dates {#time-and-dates}

## TIME: hours, minutes and seconds {#lib-time}

Calculators keep times and angles as H.MMSS, 12.3045 for 12 h 30 min
45 s. `TIME` converts between that and decimal hours, between hours,
minutes and seconds and a count of seconds in a double number, and has
a countdown timer.

```session fresh
INCLUDE 100.TIME
12.3045E0 HMS> F.  12.5125E0 >HMS F.  1 2 3 HMS>S D. → 12.5125 12.3045 3723
3723. S>HMS .HMS         → 1:02:03
```

| Word | Stack | Does |
|----------|----------------|--------------------|
| `HMS>` | ( F: h.mmss -- hours ) | H.MMSS to decimal hours |
| `>HMS` | ( F: hours -- h.mmss ) | decimal hours to H.MMSS |
| `HMS>S` | h m s -- d | seconds in all, as a double |
| `S>HMS` | d -- h m s | a double count of seconds, 0 to 32767 hours, as hours, minutes and seconds (-11 beyond) |
| `.HMS` | h m s -- | shows them as `1:02:03` |
| `TIMER` | seconds -- | counts down on the display; a key stops it |

`TIMER` counts with `MS`, so it is only as good as `MS` on the TI-74 at
hand.

The hours may pass a day: `HMS>S` and `S>HMS` go up to 32767 hours,
nearly four years, and `S>HMS` throws -11 for a count beyond that.

```session
600 0 0 HMS>S 2DUP D. S>HMS .HMS            → 2160000 600:00:00
```

## DATES: calendar arithmetic {#lib-dates}

`DATES` works with dates as business needs them: day numbers, the days
between two dates, counted as they are or as 30/360 for US bonds,
adding days, the day of the week, leap years, the lengths of months, and
Easter. A date is three numbers on the stack, day, month and year; a day
number is a float that goes up by one a day. The words are good from 1
March 1900 to 28 February 2100.

```session fresh
INCLUDE 100.DATES
13 12 2026 DOW .  1 1 2026 31 12 2026 DAYS . → 0 364
13 12 2026 90 +DAYS .DATE → 2027-03-13
S" 2024-02-28" >DATE 1 +DAYS .DATE → 2024-02-29
31 1 2026 28 2 2026 D360 .  2027 EASTER . . → 28 3 28
2 2024 MDAYS .  2100 LEAP? . → 29 0
```

13 December 2026 is a Sunday (0); Easter 2027 is on 28 March.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `DAY#` | d m y -- ( F: -- dn ) | the day number of a date |
| `DATE` | ( F: dn -- ) -- d m y | the date of a day number |
| `DOW` | d m y -- n | the day of the week, 0 Sunday to 6 Saturday |
| `DAYS` | d1 m1 y1 d2 m2 y2 -- n | the days from the first date to the second |
| `+DAYS` | d m y n -- d' m' y' | the date n days on (or back, for n < 0) |
| `D360` | d1 m1 y1 d2 m2 y2 -- n | the days between them as 30/360 counts them |
| `LEAP?` | y -- flag | true for a leap year |
| `MDAYS` | m y -- n | the days in month m of year y |
| `.DATE` | d m y -- | shows a date as `2026-12-13` |
| `>DATE` | c-addr u -- d m y | a date from text such as `2026-12-13` or `2026 12 13` |
| `EASTER` | y -- d m | Easter Sunday in the Gregorian calendar |

`D360` follows the US (NASD) rule: a 31st becomes the 30th, and so does
a second date's 31st when the first date is the 30th or 31st.

## RTC: the real-time clock {#lib-rtc}

The TI-74 keeps no time of its own. `RTC` reads the date and time from
a clock on the DockBus and sets it: the HEXTIr's clock, device 230, or
the clock in the BackPack drive of the Soigeneris HEXBUS adapter, which
answers on the drive's command channel. The first use looks for the
HEXTIr's clock, then for a BackPack drive at 100, and `RTC` holds the
device found: `100 TO RTC` names a BackPack drive outright, and
`230 TO RTC` the HEXTIr. The two clocks give the date in different
orders, and `RTC` turns both into the order of the Forth-2012 word
`TIME&DATE`, seconds first. `SET-TIME` sends a BackPack drive its
`tmset` command with the time on the same line, as the Universal
BackPack Drive's firmware takes it; the HEXBUS adapter's manual puts the
time on a line of its own, which that drive refuses. On the drive
tested, running firmware V1.37, the clock then held the time it was
given and did not move on, and did the same when set from the drive's
own console: a fault of the drive's. The code of an earlier firmware
suggests a cause: it writes a stray byte into the clock chip's control
register whenever it sets the clock, and that register can take the
chip off its crystal. If `NOW` shows the same time twice a minute
apart, the drive's clock has stopped, and only a mended drive will move
it on. The clocks' numbers are decimal, so every
word of `RTC` works in decimal whatever `BASE` is, and leaves `BASE` as
it found it, after an error too.

```session fresh
INCLUDE 100.RTC
TIME&DATE . . . . . .           → 2026 12 13 15 30 0
NOW                             → 2026-12-13 15:30:00
0 0 18 24 12 2026 SET-TIME  NOW → 2026-12-24 18:00:00
RTC .                           → 230
0 0 12 29 2 2025 SET-TIME       → Bad date
HEX TIME&DATE DECIMAL . . . . . . → 2026 12 24 18 0 0
-300 TO ZONE  UTC&DATE . . . . . . → 2026 12 24 23 0 0
0 30 22 31 12 2026 SET-TIME
UTC&DATE . . . . . .            → 2027 1 1 3 30 0
0 30 15 13 12 2026 SET-TIME  0 TO ZONE
```

`TIME&DATE` leaves the year on top, so the six numbers come off the
stack year first. `SET-TIME` takes only a time that can be: a year from
2000 to 2099, as the clocks keep it, a day that the month has (29
February in a leap year only), an hour to 23 and minutes and seconds to
59. Anything else stops with `Bad date` before the clock is touched,
since a DS1307 clock would keep an impossible date as it was given.

A clock is best kept on UTC, as radio logs and satellite times are. One
that keeps local time needs `ZONE`, the minutes it runs ahead of UTC:
-300 for Eastern Standard Time, 60 for Central European Time. Then
`UTC&DATE` gives the time in UTC, with the day, month and year that go
with it: 22:30 on New Year's Eve in New York is 03:30 on 1 January in
UTC, as the session shows. `LOGBOOK` and `AGENDA` take their times from
`RTC` when it is loaded before them.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `TIME&DATE` | -- sec min hour day month year | the date and time, as Forth-2012 has them |
| `SET-TIME` | sec min hour day month year -- | sets the clock, if the time can be |
| `NOW` | -- | shows the date and time as `2026-12-24 18:00:00` |
| `UTC&DATE` | -- sec min hour day month year | the date and time in UTC, from `ZONE` |
| `ZONE` | -- n | minutes the clock runs ahead of UTC; `-300 TO ZONE` sets it (0 to begin with) |
| `RTC` | -- n | the clock's device: 230, a BackPack drive's number, or 0 until found |
| `LEAP?` | year -- flag | whether a year has 29 February |
| `MDAYS` | month year -- n | the days in a month |

`LEAP?` and `MDAYS` are the words `DATES` has; when `DATES` is loaded
first, `RTC` uses its words and does not define them again. With no
clock on the bus, the words stop with `No clock`.
