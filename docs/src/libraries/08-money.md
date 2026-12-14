# Finance and business {#finance-and-business}

Four libraries do what a financial calculator does: the time value of
money for loans, mortgages, savings and leases (`FINANCE`), investment
analysis from cash flows (`CASHFLOW`), everyday business arithmetic
with amounts shown as money (`BUSINESS`), and bonds (`BONDS`). They
follow the conventions of HP's and TI's financial calculators, so
results can be checked against one: money paid out is negative and money
received positive, rates are percentages, and the methods are the
standard ones (the SIA's for bonds). They were checked against those
calculators' published examples and against Python.

## FINANCE: the time value of money {#lib-finance}

The five values of a financial calculator are FVALUEs: `N` periods, the
yearly rate `I%YR`, the present value `PV`, the payment each period
`PMT`, and the future value `FV`. `P/YR` is the number of payments a
year, 12 to begin with, and payments are made at the END of each period
unless `BEG` says the beginning. Store four values with `TO` and solve
for the fifth: a 30-year mortgage of 250 000 at 6.5%:

```session fresh
INCLUDE 100.FINANCE
360E0 TO N 6.5E0 TO I%YR 250000E0 TO PV 0E0 TO FV
SOLVE-PMT PMT F.         → -1580.170059
1 12 AMORT F. F. F.      → 247205.6863 -2794.313672
                         → -16167.72703
6E0 12 EFF% F.           → 6.167781186
```

The payment is 1580.17 a month, paid out, so negative. `AMORT` splits
the first year's payments: 2794.31 of principal and 16 167.73 of
interest, leaving 247 205.69 owed. A nominal 6% compounded monthly is an
effective 6.168% a year.

Any of the five can be solved for. A savings plan: what does 100 a
year for ten years at 5% come to, paid at the end and at the beginning
of each year?

```session
CLEAR-TVM 10E0 TO N 5E0 TO I%YR 1 TO P/YR -100E0 TO PMT
SOLVE-FV FV F. BEG SOLVE-FV FV F. END → 1257.789254 1320.678716
```

`SOLVE-I` finds the rate by searching, since there is no formula for
it; it tries rates from -90% to 200% a year for a change of sign, and
then closes in on the answer by the Illinois method. The other four are
worked out directly.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `N` `I%YR` `PV` `PMT` `FV` | ( F: -- r ) | the five values, FVALUEs set with `TO` |
| `P/YR` | -- n | a `VALUE`: payments a year |
| `BEG` `END` | -- | payments at the beginning or the end of periods |
| `BEGIN?` | -- flag | a `VALUE`: 1 after `BEG`, 0 after `END` |
| `CLEAR-TVM` | -- | sets the five to 0 |
| `SOLVE-N` `SOLVE-I` `SOLVE-PV` `SOLVE-PMT` `SOLVE-FV` | -- | works one out from the other four |
| `BALANCE` | n -- ( F: -- bal ) | what is left after n payments |
| `AMORT` | k1 k2 -- ( F: -- interest principal balance ) | payments k1 to k2: the interest and principal in them (signed as `PMT`) and the balance after |
| `EFF%` | p -- ( F: nom% -- eff% ) | the effective rate of a nominal rate compounded p times a year |
| `NOM%` | p -- ( F: eff% -- nom% ) | the nominal rate of an effective rate |
| `CONT%` | ( F: nom% -- eff% ) | the effective rate of continuous compounding |
| `FSOLVE` | xt -- ( F: x0 x1 -- x ) | where the function xt ( F: x -- y ) is zero, between x0 and x1 where it changes sign |
| `BRACKET` | xt -- ( F: -- x0 x1 ) | two rates from -90% to 200% between which xt changes sign |

`SOLVE-I`, `FSOLVE` and `BRACKET` stop with error -46 when there is no
answer, as when every value has the same sign; `I%YR` is then left as it
was. A rate where the value is exactly 0 is an answer, also at an end of
the range searched: one period from 100 to 110 is exactly 10%.

```session
1 TO P/YR 1E0 TO N 100E0 TO PV -110E0 TO FV 0E0 TO PMT
SOLVE-I I%YR F.                                   → 10.
```

## CASHFLOW: investment analysis {#lib-cashflow}

`CASHFLOW` analyses a series of cash flows: CF0 now, usually negative
(money put in), and then up to 24 amounts, each repeated for a number
of periods. It gives the net present value, the internal rate of return,
the net future value, the modified IRR, the profitability index, and
the payback period, plain and discounted. Rates are percentages per
period.

An investment of 1000 that returns 300, then 400 for three periods:

```session fresh
INCLUDE 100.CASHFLOW
CF-CLEAR  -1000E0 CF0  300E0 1 CF  400E0 3 CF
10E0 NPV F.  IRR F.      → 177.0370876 17.57145844
10E0 12E0 MIRR F.  PAYBACK F.  10E0 DPAYBACK F. → 15.36372079 2.75 3.352
10E0 PINDEX F.  10E0 NFV F. → 1.177037088 259.2
```

At 10% the investment is worth 177.04 now; its own return is 17.57%; it
pays for itself in 2.75 periods, or 3.35 once the returns are
discounted.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `CF-CLEAR` | -- | no cash flows |
| `CF0` | ( F: amount -- ) | the flow now; sets up a new series |
| `CF` | n -- ( F: amount -- ) | the next amount, for n periods in a row |
| `#CF` | -- n | a `VALUE`: amounts held, CF0 among them |
| `#PER` | -- n | the periods after CF0, in all |
| `CF@` | k -- n ( F: -- amount ) | amount k and its count (CF0 is 0) |
| `NPV` | ( F: rate% -- npv ) | the net present value |
| `IRR` | ( F: -- irr% ) | the internal rate of return: the rate where NPV is 0 |
| `NFV` | ( F: rate% -- nfv ) | the net future value, at the end of the last period |
| `MIRR` | ( F: finance% reinvest% -- mirr% ) | the modified IRR: money put in costs finance%, money returned earns reinvest% |
| `PINDEX` | ( F: rate% -- index ) | the profitability index: what the returns are worth now, per unit put in |
| `PAYBACK` | ( F: -- periods ) | when the sum of the flows reaches 0, in periods and fractions of one |
| `DPAYBACK` | ( F: rate% -- periods ) | the same with the flows discounted; -1 if never |

`IRR` searches as `SOLVE-I` does, and gives error -46 when the flows do
not change sign. A series with more than one change of sign can have
more than one IRR; `IRR` gives the first it finds. A word that fails,
as `MIRR` with a finance rate of -100%, leaves the flows as they were for
the next one, and every word but `CF0` and `CF` throws -24 when there
are no flows.

## BUSINESS: everyday business arithmetic {#lib-business}

`BUSINESS` has percentages and their changes, markup and margin and the
selling prices that give them, break-even points and profit, the yearly
growth rate, three kinds of depreciation, and `MONEY.`, which shows an
amount rounded to the cent with separators.

```session fresh
INCLUDE 100.BUSINESS
80E0 100E0 MARKUP F.  80E0 100E0 MARGIN F. → 25. 20.
80E0 25E0 MARGIN>PRICE F. → 106.6666667
1234567.891E0 MONEY. -0.5E0 MONEY. → 1,234,567.89 -0.50
10000E0 1000E0 5E0 2 SOYD F. F. → 4600. 2400.
10000E0 1000E0 5E0 200E0 5 DB F. F. → 1000. 296.
50000E0 10E0 4E0 BREAKEVEN F.  100E0 200E0 5E0 CAGR F. → 8333.333333 14.8698355
```

A cost of 80 sold at 100 is a markup of 25% on cost and a margin of 20%
on price; a 25% margin on 80 needs a price of 106.67. A machine costing
10 000, worth 1000 after five years, depreciates by 2400 in its second
year by the sum of the years' digits, leaving a book value of 4600; by
double declining balance its fifth year takes it down to the salvage
value. With fixed costs of 50 000, a price of 10 and a cost of 4 each,
8334 units break even. Doubling in five years is 14.87% a year.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `%` | ( F: x pct -- part ) | pct percent of x |
| `+%` | ( F: x pct -- x' ) | x with pct percent added: tax, a markup |
| `-%` | ( F: x pct -- x' ) | x with pct percent taken off: a discount |
| `%CH` | ( F: old new -- pct ) | the change from old to new, in percent |
| `%T` | ( F: part total -- pct ) | part as a percentage of total |
| `MARKUP` | ( F: cost price -- pct ) | the markup, on cost |
| `MARGIN` | ( F: cost price -- pct ) | the margin, on price |
| `MARKUP>PRICE` | ( F: cost pct -- price ) | the price for a markup |
| `MARGIN>PRICE` | ( F: cost pct -- price ) | the price for a margin |
| `MARKUP>MARGIN` `MARGIN>MARKUP` | ( F: pct -- pct' ) | one in terms of the other |
| `BREAKEVEN` | ( F: fixed price unit-cost -- units ) | the units to sell to cover the fixed costs |
| `PROFIT` | ( F: units price unit-cost fixed -- profit ) | the profit on so many units |
| `CAGR` | ( F: start end years -- pct ) | the growth rate a year |
| `SL` | y -- ( F: cost salvage life -- dep book ) | straight-line depreciation in year y, and the book value after it |
| `SOYD` | y -- ( F: cost salvage life -- dep book ) | the same by the sum of the years' digits |
| `DB` | y -- ( F: cost salvage life factor% -- dep book ) | declining balance at factor% of the straight-line rate (200 is double declining), never below the salvage value |
| `MONEY.` | ( F: x -- ) | shows x to the cent, with commas between thousands |

## BONDS: price, yield and duration {#lib-bonds}

`BONDS` works out a bond's price, its yield to maturity, the interest
accrued since the last coupon, and its Macaulay and modified duration,
by the SIA's method, as financial calculators and spreadsheets do.
Prices are per 100 of face value. Load `DATES` first.

The settings are values: the coupon rate `CPN%`, the yield `YLD%`, the
redemption value `RED` (100), coupons `FREQ` times a year (2), and the
day count `BASIS`, 0 for 30/360 and 1 for actual/actual. `BOND` takes
the settlement and maturity dates and finds the coupon dates; the other
words then work on that bond.

```session fresh
INCLUDE 100.DATES
INCLUDE 100.BONDS
2 TO FREQ  0 TO BASIS  5.75E0 TO CPN%  6.5E0 TO YLD%
15 2 2008 15 11 2017 BOND  PRICE F.  ACCRUED F.  #CPN . → 94.63436162 1.4375 20
DURATION F. MDURATION F. → 7.416484696 7.183036026
15 2 2008 15 11 2016 BOND  95.04287E0 YIELD F. → 6.500000688
```

The first bond is the example in Excel's documentation of `PRICE`, which
gives 94.6343616; the second is its example of `YIELD`, which gives
6.5%.

| Word | Stack | Does |
|----------|----------------|--------------------|
| `CPN%` `YLD%` `RED` | ( F: -- r ) | the coupon rate, the yield and the redemption value, FVALUEs |
| `FREQ` | -- n | a `VALUE`: coupons a year, 1, 2, 4 or 12 |
| `BASIS` | -- n | a `VALUE`: 0 for 30/360, 1 for actual/actual |
| `BOND` | sd sm sy md mm my -- | the settlement and maturity dates of the bond |
| `#CPN` | -- n | a `VALUE`: coupons left until maturity |
| `PRICE` | ( F: -- price ) | the clean price at the yield `YLD%` |
| `ACCRUED` | ( F: -- interest ) | the interest accrued since the last coupon |
| `YIELD` | ( F: price -- yield% ) | the yield for a clean price; also sets `YLD%` |
| `DURATION` | ( F: -- years ) | Macaulay's duration at `YLD%` |
| `MDURATION` | ( F: -- years ) | the modified duration |

The full (dirty) price is `PRICE ACCRUED F+`. With one coupon left, the
price follows the SIA's simple-interest rule, as calculators do. A
yield of 0 is a price like any other, the coupons and the redemption
added up; `YIELD` with no answer stops with -46 and leaves `YLD%` as it
was.
