# Satellites and the sky {#satellites-and-the-sky}

Four programs for working amateur satellites: Doppler shift in scaled
integers, an orbit from its mean motion with Kepler's equation, the
geometry and radio path of a pass, and where the Sun is.

## DOPPLER: Doppler shift in integers {#ex-doppler}

The Doppler shift of a satellite's signal, worked out in whole numbers
with `M*/`, across a pass from approach to departure. It takes 120 bytes,
and when loaded shows the shifts on the two frequencies of AO-7's mode B,
432.150 MHz up and 145.950 MHz down.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `DOPPLER` | d-f10k v -- d-hz | the shift in Hz, for a frequency in units of 10 kHz and a range rate in m/s |
| `.DOP` | d-f10k v -- | shows the range rate and the shift |
| `PASS` | d-f10k -- | the shift from -7000 to +7000 m/s, in steps of 1750 |

### Try it

```session fresh
INCLUDE 100.DOPPLER  →  -7000 m/s  10090 Hz
                     →  -5250 m/s   7567 Hz
                     →  -3500 m/s   5045 Hz
                     →  -1750 m/s   2522 Hz
                     →      0 m/s      0 Hz
                     →   1750 m/s  -2522 Hz
                     →   3500 m/s  -5045 Hz
                     →   5250 m/s  -7567 Hz
                     →   7000 m/s -10090 Hz
                     →  -7000 m/s   3407 Hz
                     →  -5250 m/s   2555 Hz
                     →  -3500 m/s   1703 Hz
                     →  -1750 m/s    851 Hz
                     →      0 m/s      0 Hz
                     →   1750 m/s   -851 Hz
                     →   3500 m/s  -1703 Hz
                     →   5250 m/s  -2555 Hz
                     →   7000 m/s  -3407 Hz
14595. -5000 .DOP    →  -5000 m/s   2434 Hz
43215. 6500 .DOP     →   6500 m/s  -9369 Hz
```

### How it works

The shift is -f v/c, with v the range rate, positive when the satellite
moves away. With f in units of 10 kHz (145.950 MHz is 14595, typed as the
double `14595.`) and v in m/s, the shift in Hz is -f v/29979, since c is
29 979 tens of kilometres a second. The product f v passes the range of
a single cell (and that of a double too, at higher frequencies), but
`M*/` multiplies a double by a single into a triple-cell intermediate and
divides that by a single, so nothing overflows at any frequency a
satellite uses. A single cell would stop at 327.67 MHz.

### Listing

<!--EXAMPLE:DOPPLER-->

## ORBIT: orbits and Kepler's equation {#ex-orbit}

A satellite's period, size, height and speed from its mean motion, the
revolutions a day given in its element set, assuming a circular orbit;
and the eccentric and true anomaly of an elliptical orbit from Kepler's
equation. It takes 589 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `MU` | F: -- 398600.4418 | the Earth's gravitational parameter, km^3^/s^2^ |
| `RE` | F: -- 6378.137 | the Earth's equatorial radius, km |
| `RAD` `DEG` | F: r -- r' | degrees to radians and back |
| `.F` | F: r -- | shows r to 6 significant digits |
| `ORBIT` | F: rev/day -- | shows period, semi-major axis, height and speed |
| `MA` `EC` | -- addr | the mean anomaly and the eccentricity |
| `KEPLER` | F: M-degrees e -- | shows E and the true anomaly |

### Try it

The International Space Station makes about 15.5 revolutions a day:

```session fresh
INCLUDE 100.ORBIT
15.5E ORBIT        → period 92.9032 min
                   → a 6794.86 km
                   → height 416.726 km
                   → speed 7.65911 km/s
60E 0.7E KEPLER    → E 99.5511
                   → true anomaly 140.879
```

### How it works

The period is 1440 minutes divided by the revolutions a day. Kepler's
third law gives the semi-major axis from the mean motion n in radians a
second: a = (μ/n^2^)^1/3^; take away the Earth's radius for the height,
and the circular speed is √(μ/a).

Kepler's equation, E - e sin E = M, links the mean anomaly M, which
grows evenly with time, to the eccentric anomaly E. It has no closed
solution, so `KEPLER` uses Newton's method, starting from E = M and
repeating E := E - (E - e sin E - M)/(1 - e cos E) until the step is
below 10^-14^. The true anomaly, the actual angle from perigee, is then
2 atan2(√(1 + e) sin(E/2), √(1 - e) cos(E/2)).

### Listing

<!--EXAMPLE:ORBIT-->

## SATLINK: a satellite pass {#ex-satlink}

The geometry of a satellite in a circular orbit over a spherical Earth,
and its radio path: how far away it is at an elevation, how much of the
Earth it sees, its period, the longest pass, the largest Doppler shift
and the path loss. The Earth's rotation is left out. Heights and
distances are in kilometres, angles in degrees. It takes 702 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `RE` `MU` `C` | F: -- r | the Earth's radius, its gravitational parameter, the speed of light (km/s) |
| `DEG>RAD` | F: deg -- rad | |
| `SLANT` | F: h el -- km | the distance to a satellite at height h seen at elevation el |
| `HORIZON` | F: h -- km | the distance at the horizon |
| `FOOTPRINT` | F: h -- km | the radius of ground that sees it |
| `COVERAGE` | F: h el -- km | the radius of ground that sees it above el |
| `PERIOD` | F: h -- minutes | the period |
| `VISIBLE` | F: h -- minutes | the longest pass, overhead |
| `MAXDOPPLER` | F: h mhz -- hz | the largest Doppler shift |
| `PATHLOSS` | F: h el mhz -- dB | the free-space loss at elevation el |
| `FIX.` | n -- ; F: r -- | shows r with n decimals |
| `SATPASS` | F: h -- | a summary for a satellite at height h |

### Try it

A satellite 500 km up, and then a summary for the height of the
International Space Station:

```session fresh
INCLUDE 100.SATLINK
500E 10E SLANT 1 FIX.            → 1695.1
500E HORIZON 1 FIX.              → 2574.5
500E FOOTPRINT 1 FIX.            → 2447.0
500E 10E COVERAGE 1 FIX.         → 1563.6
500E PERIOD 2 FIX.               → 94.62
500E VISIBLE 2 FIX.              → 11.55
500E 435E MAXDOPPLER 0 FIX.      → 10243.
500E 10E 145.9E PATHLOSS 2 FIX.  → 140.31
420E SATPASS                     → Period 93.0 min
                                 → Longest pass 10.5 min
                                 → Horizon 2352. km
                                 → Doppler at 435 10424. Hz
```

### How it works

The triangle of the Earth's centre, the observer and the satellite gives
everything. With R the Earth's radius, h the height and el the
elevation, the slant range is

d = √((R + h)^2^ - (R cos el)^2^) - R sin el,

and the Earth central angle between observer and the point below the
satellite is acos(R cos el/(R + h)) - el, which times R is the ground
distance. At el = 0 these give the horizon distance and the footprint.

The period is 2π√((R + h)^3^/μ). The longest pass is the one straight
overhead, and lasts the fraction of an orbit that the footprint covers:
2 × the central angle out of 2π. The largest range rate comes at the
horizon, where the satellite's orbital speed √(μ/(R + h)) points most
nearly along the line of sight: the component is that speed times
R/(R + h). The Doppler shift is then f v/c, and the path loss is that of
`RFCALC` over the slant range.

### Listing

<!--EXAMPLE:SATLINK-->

## SUNPOS: where the Sun is {#ex-sunpos}

The Sun's elevation and azimuth for a date and time in UTC and a place
given in degrees, north and east positive, to about 0.1°; refraction is
left out. Useful for grey-line paths, solar panels and satellite
eclipses. It takes 920 bytes.

### Words

| Word | Stack | Does |
|----------------|----------------------------|--------------------------------|
| `JDN` | y m d -- d | the Julian day number, as in `CALENDAR` |
| `DEG>RAD` `RAD>DEG` | F: r -- r' | |
| `REV` | F: deg -- deg' | an angle brought into 0 to 360 |
| `ND` `LAT` `LON` `DEC` `HA` | -- addr | float variables: days from 2000, the place, declination, hour angle |
| `SUNPOS` | y m d hhmm -- ; F: lat lon -- el az | the Sun's elevation and azimuth |
| `FIX.` | n -- ; F: r -- | shows r with n decimals |
| `SUN` | y m d hhmm -- ; F: lat lon -- | shows them |

### Try it

Arlington, Virginia (38.88° N, 77.10° W) at noon local time in December
(17:00 UTC), and at 16:00 UTC on the day of the June solstice, about an
hour before the Sun crosses the meridian:

```session fresh
INCLUDE 100.SUNPOS
2026 12 12 1700 38.88E -77.10E SUN → El 28.01 Az 179.43
2026 6 21 1600 38.88E -77.10E SUN → El 68.53 Az 130.85
```

### How it works

`SUNPOS` follows the low-precision formulas of the *Astronomical
Almanac*. With n the days from noon on 1 January 2000, including the time
of day, the Sun's mean longitude is L = 280.46° + 0.9856474° n and its
mean anomaly g = 357.528° + 0.9856003° n; the ecliptic longitude is
λ = L + 1.915° sin g + 0.020° sin 2g, and the obliquity of the ecliptic
ε = 23.439° - 0.0000004° n. Then the declination is δ = asin(sin ε sin λ)
and the right ascension α = atan2(cos ε sin λ, cos λ).

The sidereal time at Greenwich, 280.46061837° + 360.98564736629° n, plus
the longitude, less α, is the Sun's local hour angle H. Finally, for a
latitude φ, the elevation is asin(sin φ sin δ + cos φ cos δ cos H) and
the azimuth, from north through east,
atan2(-sin H, tan δ cos φ - sin φ cos H).

The Julian day number counts from noon, so `SUNPOS` takes away half a
day and adds the time as a fraction of a day: hhmm is split with
`100 /MOD` into hours and minutes.

### Listing

<!--EXAMPLE:SUNPOS-->
