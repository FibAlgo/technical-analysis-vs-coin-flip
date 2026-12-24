# Has anyone tested RSI, MACD and candlestick patterns? The tests we found, each next to a control group

**English** · [简体中文](WHO-TESTED-INDICATORS.zh-CN.md) · [Our own seven studies, and the script for your rule](README.md)

Yes, many times. RSI, MACD, Bollinger Bands, moving averages, breakouts, candlestick patterns, chart patterns, and support and resistance have all been tested, some of them on hundreds of thousands of signals. Here are the numbers, with a link to each author.

A win rate alone says little. In a market that went up, almost any signal to buy looks good. So the tables only hold tests that measured the same thing on a **control group**: random entries, ordinary days, other assets on the same days, or made-up prices where only luck decides.

- **Most signals end up close to their control group.** That goes for MACD crossovers, the golden cross, and most candlestick and chart patterns.
- **Buying after a fall did a little better in some tests.** For a low RSI and for a close below the lower Bollinger Band, five of 14 tests found a lead that is more than luck. Most of the others found none, and one on gold found the opposite.
- **Moving averages and breakouts used to beat luck, at least before costs:** on the Dow Jones up to 1986, and on exchange rates up to 1998. In later years the lead is gone, in a well-known paper on the Dow and in our own count of exchange rates. Another paper on exchange rates saw the profits fade, too, although it compared them with zero, not with a control group: [Neely, Weller and Ulrich (2009, we read the 2007 draft)](https://fraser.stlouisfed.org/docs/publications/frbsl_wp/2006-046.pdf). On four exchange rates, a mix of nine simple trend rules, three of them moving averages, made 6.8% a year after costs from 1976 to 1990, and about zero from 1991 to mid-2005. Breakout rules fell from 5.7% a year (1982–1990) to 1.9%.
- **Support and resistance held a little more often than chance in three studies of prices within the day.** At levels that six currency trading firms published in 1996–1998, the price was still on the right side 15 minutes later in 60.8% of the cases, and at arbitrary ones in 56.2%. Zones drawn by a simple rule on eight recent charts held in 58.9%, against 57.9% for the same zones moved up or down, and that can be luck.
- **Costs matter.** A lead of one or two percentage points in the win rate is often too small to pay the spread.
- **None of this proves that a signal can't work for anyone.** These are fixed rules. A trader who also uses judgement does something that these tables haven't measured.

Some of the authors sell trading products. So do we: TradingView indicators, [35 of them free](https://fibalgo.com/library?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=who-tested) with an account (an email address and a 6-digit code).

## At a glance

One large test for each signal. Most of them are by PatternsWizard, a website that tests patterns and indicators on some 2,300 assets, so look at the other authors in the detailed tables, too.

| Signal | One large test | What came out, next to the control group |
|---|---|---|
| [RSI](#rsi) | 93,150 drops below 30, by PatternsWizard | Buying them made 0.53% more per trade than other assets did on the same days, after costs. Of seven other tests, two found a lead that is more than luck, and one found the opposite |
| [MACD](#macd) | 336,504 crossovers, by PatternsWizard | Buying them made 0.21% less per trade than other assets did, after costs. Of five other authors, one found a lead, of up to two percentage points in the win rate |
| [Bollinger Bands](#bollinger-bands) | 228,929 closes below the lower band, by PatternsWizard | Buying them made 0.18% more per trade than other assets did, after costs. Of five other tests, one found a lead that is more than luck |
| [Moving averages and the golden cross](#moving-averages-and-the-golden-cross) | 24,409 golden crosses, by PatternsWizard | 0.43% less per trade than other assets, after costs, which can be luck. Older tests on the Dow and on currencies did beat luck |
| [20-day breakout](#20-day-breakout) | 404,467 breakouts, by PatternsWizard | 0.50% less per trade than other assets, after costs |
| [Candlestick patterns](#candlestick-patterns) | 59,948 bullish engulfing patterns, by PatternsWizard | The price was higher ten days later after 52.3% of them, and after 52.2% of random days |
| [Chart patterns](#chart-patterns) | 7,951 double tops, by PatternsWizard | The price was lower ten days later after 44.9% of them, and after 45.5% of random days |
| [Support and resistance](#support-and-resistance) | 61,693 touches, by Carol Osler | The price turned at published levels in 60.8% of the cases, and at arbitrary ones in 56.2% |
| [179 candlestick and chart patterns](https://patternswizard.com/do-chart-patterns-work/) | 52,032,635 cases, by PatternsWizard | 174 patterns could be judged, by the price ten candles later, before costs. Three did better than other assets on all markets together, four on a single market, and ten did worse. 153 showed no measurable difference, four had too few cases |
| [92 academic studies](https://ageconsearch.umn.edu/record/37487/files/AgMAS04_04.pdf) | A review by Park and Irwin (2004) | 58 found profits, 24 didn't, ten were mixed. Most of them had weak points, say the authors, such as rules picked after seeing the data |

## Did anything beat its control group and still make money after costs?

Yes, a few rules. The first six come with fewer doubts than the others, and none of them is a sure thing.

- **RSI back above 30, daily:** bought with a 2R target, 36.4% of the trades won. A third is enough to break even ([FxBacktest](https://fxbacktest.app/research/indicator-signal-win-rates/)).
- **MACD cross up, daily:** the same trade, 36.5% won ([FxBacktest](https://fxbacktest.app/research/indicator-signal-win-rates/)).
- **RSI(2) below 10 in an uptrend, on SPY:** +0.62% per trade. On QQQ and on the DAX the same rule didn't pass ([RIP Backtest](https://ripbacktest.com/posts/rsi-2-strategy-spy/)).
- **Moving averages and filter rules on currency futures, 1976–1990** (Levich and Thomas, in the [review by Park and Irwin](https://ageconsearch.umn.edu/record/37487/files/AgMAS04_04.pdf)). We know of no such result for recent years.
- **Head and shoulders on the German mark and the yen, 1973–1994**, with one of two exit rules (Chang and Osler, in the same review). Simple moving averages earned more.
- **Three-day candlestick patterns on stocks of the S&P 500, 1992–1996:** 0.56% to 0.76% in two days (Caginalp and Laurent, in the same review). In PatternsWizard's larger and more recent count, no trade on a pattern did better than on random dates.
- **With a clear catch:** three white soldiers and black crows, small head and shoulders, the hourly golden cross and RSI(2) on gold, and trendline breaks on Dow futures. The catch stands in each row below.

PatternsWizard's trades after RSI below 30 and after the lower Bollinger Band made money, too. With a stop and a target, though, they did no better than random days.

## How to read the tables

- **Compare a number only with the control group in its own row.** Every author has their own rule, exit and costs.
- **Better than luck?** This is the author's own statistical test. **Yes:** chance alone rarely gives such a lead. **No:** the difference can easily be chance. **Worse:** the signal did worse than its control group, and that is rarely chance either. **Not tested:** the page doesn't say. It says nothing about costs: a signal can beat luck and still lose money.
- **"Beats 63% of the runs":** RIP Backtest places the same trades at random times, 500 times over, and counts how many of these runs the real trades beat. The site asks for at least 95%.
- **0.53% more** means that the average trade gained 0.53 percentage points more than the control group.
- **Other assets:** what the other assets of the same market did over the same days, on average. That way a signal gets no credit for a good day for everyone. For its patterns, PatternsWizard judges luck by this comparison, not by the percentages in the row.
- **R** is the distance to the stop, so −0.10R means that the average trade lost one tenth of it. With a 1R target, half of the trades have to win to break even; with a 2R target, a third. Where RIP Backtest tests without a stop, R is 1.5 average candles. In its rows on head and shoulders and double tops, R is the height of the pattern.
- **Settings:** EdgeTools tried millions of combinations of settings and holding times. With so many tries some look good by luck, so each one has to pass a much stricter test.
- **Coin-flip markets** are ours: the real price moves, with a coin deciding up or down. In 95% of these markets, the result lies inside the range we give, such as 47.0–53.2%.
- **ES** are futures on the S&P 500. **SPY and QQQ** are funds on the S&P 500 and the Nasdaq 100.

## RSI

RSI(14) with the lines at 30 and 70, unless the row says otherwise.

| Who | Market and years | How many? | What came out | Control group | Better than luck? |
|---|---|---:|---|---|---|
| [PatternsWizard](https://patternswizard.com/relative-strength-index-indicator/) | Stocks, ETFs, indices, forex, crypto and commodities, daily, since 1970 | 93,150 | Bought when RSI fell below 30, sold when it was back at 50. The trades made 0.53% more than the control group, after costs. Delisted stocks are missing in the data, which flatters such trades | Other assets | Yes. With a stop and a 2R target, against random days: no |
| same page | same | 155,419 | Sold short when RSI rose above 70. The trades did 0.28% better than the control group, after costs, but they lost money, because prices rose on average | Other assets | Yes. With a stop and a 2R target, against random days: no |
| [FxBacktest](https://fxbacktest.app/research/indicator-signal-win-rates/) | 93 markets: forex, metals, indices and crypto, daily, 2010–2026 | 2,787 | Bought when RSI came back above 30, 2R target: 36.4% won, after the spread | Random entries: 33.4% | Yes |
| same page | same | 2,936 | The same with a 1R target: 52.2% won | Random entries: 51.1% | No |
| [EdgeTools](https://www.tradingview.com/chart/NQ1!/sFWPbpFO-15-Million-Tests-Zero-Edge-The-RSI/) | 16 ETFs and currency pairs, daily, up to January 2025 | 15 million tests | Buying a low RSI made 0.01% less than buying on an average day, and selling a high one 0.00% more, held for 1 to 90 days, before costs | All days of the same market | No |
| [CoinPaprika](https://coinpaprika.com/education/crypto-indicators-actually-work/) | Eight coins, daily, 2017–2026 | 889 days below 30, in 158 separate falls | The price was higher a week later after 59.7% of the days. With each fall counted once: 53.8%. A month later, the average gain was smaller than usual: 7.4% against 8.7% | All days: 49.9% | Not tested |
| [RIP Backtest](https://ripbacktest.com/posts/rsi-30-70-strategy-gold/) | Gold, 5 minutes, 2004–2026, no stop | 10,881 | −0.40R after costs, although 63.6% of the trades won. Some losses grew very large | The same trades on other days: −0.37R | No, beats 37% of the runs |
| [RIP Backtest](https://ripbacktest.com/posts/rsi-2-strategy-spy/) | SPY, daily, 1994–2026, RSI(2) below 10 in an uptrend | 257 | +0.62% per trade after costs | Other dips in an uptrend: +0.32% | Yes, beats all runs. The same rule on QQQ: no, 93%. On the German DAX index: no, 45% |
| [Richard Baraja](https://www.mql5.com/en/blogs/post/785952) | Gold, 1 hour, 2021–2026, RSI(2) below 10 or above 90 | About 9,100 | Bought below 10 and sold above 90, held for 24 hours: −$19,169 in total, after costs, with one ounce per trade | Random hours: −$10,400 to +$3,066 in 90% of the runs | Worse. Held for 4 hours: no |
| same page | same | same signals | The other way round: +$13,704 after costs, almost all of it in 2025 and 2026 | Random hours: −$9,079 to +$5,239 | Yes, but "not an edge yet", says the author. Held for 4 hours: no |
| [FibAlgo](README.md#2-do-rsi-macd-bollinger-bands-and-moving-averages-call-the-direction) | Nine currencies against the US dollar, daily, 1974–2026 | 2,937, both directions | 48.6% were right 20 trading days later | Coin-flip markets: 47.0–53.2% | No, but the average move was slightly worse than luck |

## MACD

MACD(12, 26, 9), unless the row says otherwise.

| Who | Market and years | How many? | What came out | Control group | Better than luck? |
|---|---|---:|---|---|---|
| [PatternsWizard](https://patternswizard.com/macd-indicator/) | Stocks, ETFs, indices, forex, crypto and commodities, daily, since 1970 | 336,504 | Bought when MACD crossed above its signal line, held until the opposite cross. The trades made 0.21% less than the control group, after costs | Other assets | Worse |
| [FxBacktest](https://fxbacktest.app/research/indicator-signal-win-rates/) | 93 markets: forex, metals, indices and crypto, daily, 2010–2026 | 9,642 | Bought after a cross up, 2R target: 36.5% won, after the spread | Random entries: 34.6% | Yes |
| same page | same | 10,069 | The same with a 1R target: 52.6% won | Random entries: 52.0% | No |
| same page | same markets, 4 hours | 50,550 | The same with a 1R target: 49.7% won, so the average trade lost a little | Random entries: 49.0% | Yes |
| [EdgeTools](https://www.tradingview.com/chart/ES1!/cWRegl0n-What-14-Million-Tests-Say-About-MACD/) | 20 ETFs, daily, about 20 years | 1.8 million settings | The crossover did about as well as an average day | All days of the same ETF | No |
| same page | same | 1.8 million settings | Bought when the price made a new low and the MACD histogram didn't, held for one day to a year. On average, that made 0.32% more than buying on any day, before costs | All days of the same ETF | Only 255 of the settings passed the strict test |
| [CoinPaprika](https://coinpaprika.com/education/crypto-indicators-actually-work/) | Eight coins, daily, 2017–2026 | 825 crosses up | The price was higher a week later after 49.1% | All days: 49.9% | Not tested |
| [RIP Backtest](https://ripbacktest.com/posts/macd-crossover/) | ES, 1 hour, 2020–2026, buying only | 1,629 | +$39 per trade after costs. Buying and selling lost money | Random trades | No, beats 63% of the runs |
| [FibAlgo](README.md#2-do-rsi-macd-bollinger-bands-and-moving-averages-call-the-direction) | Nine currencies against the US dollar, daily, 1974–2026 | 7,446, both directions | 49.8% were right 20 trading days later | Coin-flip markets: 48.9–51.1% | No |

## Bollinger Bands

A 20-day average with bands two standard deviations above and below, unless the row says otherwise.

| Who | Market and years | How many? | What came out | Control group | Better than luck? |
|---|---|---:|---|---|---|
| [PatternsWizard](https://patternswizard.com/bollinger-bands-indicator/) | Stocks, ETFs, indices, forex, crypto and commodities, daily, since 1970 | 228,929 | Bought after a close below the lower band, sold at the middle band. The trades made 0.18% more than the control group, after costs. Delisted stocks are missing here, too | Other assets | Yes. With a stop and a 2R target, against random days: no |
| same page | same | 280,715 | Bought after a close above the upper band. The trades made 0.41% less than the control group, after costs | Other assets | Worse |
| [FxBacktest](https://fxbacktest.app/research/indicator-signal-win-rates/) | 93 markets: forex, metals, indices and crypto, daily, 2010–2026 | 7,102 | Bought after a close below the lower band, 1R target: 52.0% won, after the spread | Random entries: 51.6% | No |
| [EdgeTools](https://www.tradingview.com/chart/ES1!/FwfqO55g-Buy-the-Panic-What-20-Million-Bollinger-Tests-Found/) | 14 ETFs, daily, about 20 years, bands of 5 to 200 days and 0.5 to 4 standard deviations | 1.3 million settings | Bought after a close below the lower band, held for one day to a year. On average, that made 1.22% more than buying on any day, before costs | All days of the same ETF | Yes, says the author: 7,131 of the settings passed the strict test |
| same page | same | 7.2 million settings | Traded the "squeeze", when the bands are narrow: about the same as an average day | All days of the same ETF | No |
| [CoinPaprika](https://coinpaprika.com/education/crypto-indicators-actually-work/) | Eight coins, daily, 2017–2026 | 1,211 days below the lower band | The price was higher a week later after 55.2% | All days: 49.9% | Not tested |
| [RIP Backtest](https://ripbacktest.com/posts/bollinger-band-reversal/) | ES, 1 hour, 2020–2026, buying below the lower band | 828 | +$125 per trade after costs. On four currency pairs, no version of the rule made money | Random entries below the middle band: +$77 | No, beats 91% of the runs. With a stricter control group, added later: 81% |
| [FibAlgo](README.md#2-do-rsi-macd-bollinger-bands-and-moving-averages-call-the-direction) | Nine currencies against the US dollar, daily, 1974–2026 | 5,754, both directions | 49.1% were right 20 trading days later | Coin-flip markets: 47.8–52.0% | No. Up to 1998 on its own it was worse: 46.1% |

## Moving averages and the golden cross

The golden cross: the 50-day average rises above the 200-day average. The death cross is the opposite.

| Who | Market and years | How many? | What came out | Control group | Better than luck? |
|---|---|---:|---|---|---|
| [Brock, Lakonishok and LeBaron (1992)](https://ideas.repec.org/a/bla/jfinan/v47y1992i5p1731-64.html) | Dow Jones, daily, 1897–1986 | Ten rules | The index rose 0.042% a day while the rules said buy and fell 0.025% a day while they said sell, before costs. That is a gap of 0.067% | Made-up markets from four models: a gap of 0.018% at most | Yes |
| [Sullivan, Timmermann and White (1999)](https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Sullivan_Timmermann_White.pdf) | Dow Jones, daily, 1897–1996 | 7,846 rules: averages, breakouts and others | The best rule, a 5-day average, made 17.2% a year over the whole time, before costs. In 1987–1996 it made 2.8% a year | 500 random reshuffles of the price history | Yes up to 1986, no in 1987–1996 |
| Levich and Thomas (1993), numbers from [Park and Irwin](https://ageconsearch.umn.edu/record/37487/files/AgMAS04_04.pdf) | Five currency futures, 1976–1990 | Moving averages and filter rules, which follow a move of a set size | About 6% to 9% a year after costs, except on the Canadian dollar | 10,000 random reshuffles of the price history | Yes |
| [PatternsWizard](https://patternswizard.com/moving-average-crossover/) | Stocks, ETFs, indices, forex, crypto and commodities, daily, since 1970 | 24,409 golden crosses | Bought at the golden cross, sold at the death cross or after 100 days. The trades made 0.43% less than the control group, after costs | Other assets | No |
| [FxBacktest](https://fxbacktest.app/research/indicator-signal-win-rates/) | 93 markets: forex, metals, indices and crypto, daily, 2010–2026 | 780 golden crosses of exponential averages | 52.4% won with a 1R target, after the spread | Random entries: 53.0% | No |
| [CoinPaprika](https://coinpaprika.com/education/crypto-indicators-actually-work/) | Eight coins, daily, 2017–2026 | 70 golden and 70 death crosses | The price was higher a week later after 48.5% of the golden crosses and 65.7% of the death crosses | All days: 49.9% | Not tested |
| [RIP Backtest](https://ripbacktest.com/posts/200-day-moving-average-strategy-spy/) | SPY with dividends, daily, 1993–2026, held only above its 200-day average | 112 | +2.87% per trade after costs, or 8.9% a year. Its worst fall was 24.6%. Simply holding SPY made 10.9% a year, with a worst fall of 55.2% | The same holding periods on other dates: +2.47% per trade | No, beats 82% of the runs |
| [RIP Backtest](https://ripbacktest.com/posts/golden-cross-1-hour/) | Gold, 1 hour, 2004–2026, averages of 50 and 200 hours, no stop | 387 | +1.67R after costs, the best of 24 versions. Simply holding gold made more | The same holding periods on other dates: +0.98R | Undecided. It passed every check at first, then the site found gaps in the early data. The same rule on ES and on EUR/USD: no |
| [FibAlgo](README.md#2-do-rsi-macd-bollinger-bands-and-moving-averages-call-the-direction) | Nine currencies against the US dollar, daily, 1975–2026 | Four trend rules, in the market every day | 2.5% to 4.2% a year up to 1998, most of it before 1990. −0.3% to 1.0% since 1999. Before costs and interest | Coin-flip markets: about −2% to +2% | Yes up to 1998, no since 1999 |

- **Could anyone have known the best rule beforehand?** [Bajgrowicz and Scaillet (2012)](https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Bajgrowicz_Scaillet.pdf) looked at the same 7,846 rules on the Dow from 1897 to 2011. An investor could never have picked the future winners in advance, they write, and even low costs took all the gains.
- The numbers of Brock and his co-authors, here and in the next table, come from Park and Irwin's review, because their paper isn't free to read.

## 20-day breakout

Buying when the price closes above its highest point of the last 20 days, the idea behind Donchian channels and the Turtle rules.

| Who | Market and years | How many? | What came out | Control group | Better than luck? |
|---|---|---:|---|---|---|
| [Brock, Lakonishok and LeBaron (1992)](https://ideas.repec.org/a/bla/jfinan/v47y1992i5p1731-64.html) | Dow Jones, daily, 1897–1986, highs and lows of 50, 150 and 200 days | Six rules | In the ten days after a break up, the index rose 0.63% on average. After a break down it fell 0.24%. Before costs | Made-up markets from four models: a much smaller gap | Yes |
| [PatternsWizard](https://patternswizard.com/donchian-channel/) | Stocks, ETFs, indices, forex, crypto and commodities, daily, since 1970 | 404,467 | Sold at the 10-day low. The trades made 0.50% less than the control group, after costs | Other assets | Worse |
| [RIP Backtest](https://ripbacktest.com/posts/donchian-channel-breakout/) | ES, 1 hour, 2020–2026, highs of 20 hours, buying only | 717 | +$57 per trade after costs. Buying and selling lost money | Random buying: +$50 | No, beats 55% of the runs |
| [FibAlgo](README.md#2-do-rsi-macd-bollinger-bands-and-moving-averages-call-the-direction) | Nine currencies against the US dollar, daily, 1974–1998 | 967, both directions | 55.6% were right 20 trading days later | Coin-flip markets: 46.8–53.1% | Yes |
| same | same, 1999–2026 | 1,984 | 50.2% | Coin-flip markets: 47.2–53.0% | No |

## Candlestick patterns

| Who | Market and years | How many? | What came out | Control group | Better than luck? |
|---|---|---:|---|---|---|
| [PatternsWizard](https://patternswizard.com/engulfing-candlestick-pattern/) | Stocks, ETFs, indices, forex, crypto and commodities, daily, since 1970 | 59,948 bullish engulfing patterns | The price was higher ten days later after 52.3% | Random days of the same assets: 52.2% | No |
| [same site](https://patternswizard.com/hammer-candlestick-pattern/) | same | 15,363 hammers | Higher ten days later after 50.7%. The average price change was 0.10% worse than that of other assets | Random days: 53.3% | No |
| [same site](https://patternswizard.com/harami-candlestick-pattern/) | same | 32,568 bearish harami | Ten days later, the price had done 0.18% worse than the control group, as a bearish pattern should. Selling it short with a stop still lost money | Other assets | Yes, one of three patterns out of 174 |
| [FxBacktest](https://fxbacktest.app/research/candlestick-pattern-win-rates/) | 28 markets: forex, gold, silver, indices and crypto, daily, 2010–2026 | 7,768 bullish engulfing patterns | 47.9% won with a 1R target, after the spread, so the average trade lost money | Random entries with the same stop: 46.1% | Yes |
| same page | same | 729 hammers | 48.8% won with a 1R target, so the average trade lost a little | Random entries: 42.4% | Yes |
| same page | same markets, 4 hours | 4,918 hammers | 42.2% won with a 1R target | Random entries: 41.6% | No |
| [Quanta 72](https://quanta72.substack.com/p/do-candlestick-patterns-work-a-backtest) | About 5,900 US-listed stocks and ETFs, daily, ten years up to 2025, below their 20- and 50-day averages | 216,793 inverted hammers | The price was higher later after 54.3%. The page tests 1, 5 and 10 days, but doesn't say which one this is. The hammer, the bullish engulfing pattern, the morning star and the piercing line did no better than ordinary days | 1,338,850 ordinary days in the same downtrend: 52.2% | Yes. After a simple five-day fall: no |
| [Artis Bergs](https://www.mql5.com/en/blogs/post/782997) | Eight charts: forex, gold, Bitcoin and the Dow | 4,691 engulfing patterns | −0.09R after the spread | The same trades 3, 7 and 13 candles later: −0.09R | No, and the same goes for pin bars, stars, three candles in a row and inside bars |
| [RIP Backtest](https://ripbacktest.com/posts/engulfing-candle-strategy-gold/) | Gold, 1 hour, 2004–2026 | 12,186 engulfing patterns | −0.13R after costs | The same trades on other days: −0.17R | Yes, beats 99.6% of the runs, but it is still a loss |
| [RIP Backtest](https://ripbacktest.com/posts/pin-bar-trading-strategy-gold/) | same | 1,252 pin bars | −0.06R after costs | The same trades on other days: −0.06R | No, beats 51% of the runs |
| [RIP Backtest](https://ripbacktest.com/posts/morning-star-pattern-strategy-gold/) | same | 2,546 morning and evening stars | −0.07R after costs | The same trades on other days: −0.09R | No, beats 74% of the runs |
| same page | same | 355 cases of three white soldiers or three black crows | +0.21R after costs | The same trades on other days: 0.00R | Yes, beats 99.6% of the runs. But the years 2004–2012 on their own could be luck |
| [FibAlgo](README.md#3-do-candlestick-patterns-work) | Nine currencies against the US dollar, weekly, 1974–2026 | 4,040 cases of 15 patterns | 48.8% were right four weeks later | Coin-flip markets: 47.7–52.3% | No |

**Four papers of which we could only read a summary.** Two of them found profits:

- **[Caginalp and Laurent (1998)](https://econpapers.repec.org/RePEc:taf:apmtfi:v:5:y:1998:i:3-4:p:181-205)**, stocks of the S&P 500, 1992–1996: three-day patterns made almost 1% within two days, far more than luck gives. After costs it was 0.56% to 0.76%, says the review by Park and Irwin.
- **[Lu, Shiu and Liu (2012)](https://ideas.repec.org/a/wly/revfec/v21y2012i2p63-68.html)**, 50 large Taiwanese stocks, 2002–2008: three bullish reversal patterns were profitable. In a [later paper](https://ideas.repec.org/a/eee/pacfin/v26y2014icp65-78.html), Lu found four profitable single candles, after costs.
- **[Duvinage, Mazza and Petitjean (2013)](https://ideas.repec.org/a/taf/quantf/v13y2013i7p1059-1070.html)**, the 30 stocks of the Dow Jones, 5 minutes: around a third of the candlestick rules beat simply holding the stock. After costs and a correction for the number of rules, none did.
- **[Marshall, Young and Rose (2007)](https://ideas.repec.org/a/ris/jofitr/0834.html)**, stocks of the Dow Jones, 1992–2002, held for ten days: none of 28 signals predicted the price better than in made-up markets, according to [CXO Advisory's summary](https://www.cxoadvisory.com/technical-trading/candlesticks-fiddlesticks/).

## Chart patterns

| Who | Market and years | How many? | What came out | Control group | Better than luck? |
|---|---|---:|---|---|---|
| [PatternsWizard](https://patternswizard.com/double-top-pattern/) | Stocks, ETFs, indices, forex, crypto and commodities, daily, since 1973 | 7,951 double tops | The price was lower ten days later after 44.9% | Random days of the same assets: 45.5% | No |
| [same site](https://patternswizard.com/head-and-shoulders-pattern/) | same, since 1971 | 7,405 head and shoulders | The price was lower ten days later after 44.6%. On average it did 0.27% better than other assets, the opposite of what a bearish pattern should do | Random days: 45.7% | Worse |
| Chang and Osler (1999), numbers from [Park and Irwin](https://ageconsearch.umn.edu/record/37487/files/AgMAS04_04.pdf) | Six currencies against the US dollar, daily, 1973–1994 | Head and shoulders, number not given there | About 13% a year on the German mark and 19% on the yen, and still a lot after costs. Simple moving averages earned more | 10,000 made-up markets | Yes on the mark and the yen, no on the other four. That is with one exit rule. With fixed holding times, mostly no |
| [Lo, Mamaysky and Wang (2000)](https://bashtage.github.io/kevinsheppard.com/files/teaching/mfe/advanced-econometrics/Lo_Mamaysky_Wang.pdf) | US stocks, daily, 1962–1996 | Ten patterns, for example 1,611 head and shoulders on NYSE and AMEX stocks | After many of the patterns, the daily returns were distributed differently than on other days. The authors stress that this doesn't have to mean a profit | All days of the same stocks | Yes for five or seven of the ten patterns on NYSE and AMEX stocks, depending on the test, and for all ten on Nasdaq stocks |
| [RIP Backtest](https://ripbacktest.com/posts/head-and-shoulders-pattern-gold/) | Gold, 15 minutes, 2004–2026 | 279 small head and shoulders, upright and inverse | +0.16R after costs | The same trades at other times: −0.03R | Yes, beats all runs. But the years up to 2012 on their own were too weak for the site |
| same page | same | 135 large ones | −0.04R after costs | The same trades at other times: −0.02R | No, beats 37% of the runs |
| [RIP Backtest](https://ripbacktest.com/posts/double-top-pattern-gold/) | Gold, 1 hour, 2004–2026 | 272 double tops and bottoms | −0.05R after costs | The same trades on other days: −0.03R | No, beats 34% of the runs |
| [FibAlgo](README.md#4-do-chart-patterns-work) | Nine currencies against the US dollar, daily, 1974–2026 | 2,194 cases of 14 patterns | 52.0% were right 20 trading days later | Coin-flip markets: 47.0–52.8% | No. Two of the 14 patterns did better, but not when we looked for smaller or larger ones. At those sizes, all patterns together were just above the range |

**One more paper on head and shoulders:** [Savin, Weller and Zvingelis (2007, we read the 2006 draft)](https://www.biz.uiowa.edu/faculty/gsavin/papers/HSrevision_paw_10%2019%2006.pdf) looked at thousands of them on US stocks in 1990–1999. Selling them short lost money on stocks of the S&P 500 while the market was rising. After taking out the market's rise and the effects of company size and value, the short trades came out 5% to 7% a year ahead, and about 4% after costs. Part of that came from picking stocks that had already been falling.

## Support and resistance

| Who | Market and years | How many? | What came out | Control group | Better than luck? |
|---|---|---:|---|---|---|
| [Carol Osler (2000)](https://www.newyorkfed.org/medialibrary/media/research/epr/00v06n2/0007osle.pdf), New York Fed | Mark, yen and pound against the US dollar, every minute, 1996–1998, levels published by six trading firms | 61,693 touches | After 60.8% of them, the price was still on the right side of the level 15 minutes later. Costs weren't part of the test | 10,000 sets of arbitrary levels: 56.2% | Yes in 13 of 16 combinations of firm and currency. In the second half of the time, only in about half of them |
| [Garzarelli and others (2011)](https://arxiv.org/abs/1110.5197) | Nine London stocks, a price every 45 to 180 seconds, 2002 | 251 trading days | At an earlier high or low, the price turned more often than it broke through, and, on all but the slowest scale, more often still after several turns. After costs, such chances usually don't pay, say the authors | The same price moves in random order: about half | Yes |
| [Chung and Bellotti (2021)](https://arxiv.org/abs/2101.07410) | EUR/USD, Lloyds shares and Brent oil, every minute, 2018 | 807,891 prices | The same as in the row above. On EUR/USD the effect faded after 6 to 15 hours, on Lloyds shares it hardly did, and on Brent it was gone within 5 hours for levels with a single earlier turn | The same price moves in random order, 1,000 times | Yes in most cases |
| [Artis Bergs](https://www.mql5.com/en/blogs/post/782997) | Eight charts: forex, gold, Bitcoin and the Dow | 18,232 touches of zones | 58.9% held. That means that the price moved away by one average candle before it broke through by as much | The same zones moved up or down, 8,635 touches: 57.9% | No |
| [RIP Backtest](https://ripbacktest.com/posts/round-number-trading-strategy-eurusd/) | EUR/USD, 2004–2026, round numbers such as 1.1000 | 7,957 | Traded against the move at the first touch, once the price was one pip beyond the level: −2.42 pips after costs | The same rule at shifted levels such as 1.1037: −1.97 pips | No, beats 13% of the runs |
| [RIP Backtest](https://ripbacktest.com/posts/trendline-trading-strategy-ym-futures/) | Dow futures, 1 hour, 2020–2026 | 1,286 breaks of a trendline | +$49 per trade after costs, almost all of it in 2020 | The same trades at other times: −$10 | Yes, but only just: beats 95.0% of the runs. Without its ten best trades it lost money |
| same page | same | 1,920 bounces off a trendline | −$26 per trade after costs | The same trades at other times: −$18 | No, beats 44% of the runs |

The previous day's high and low, order blocks and Fibonacci levels are in [the same kind of table for ICT concepts](https://github.com/FibAlgo/smart-money-concepts-backtest/blob/main/WHO-TESTED-ICT.md).

## How we made this list

We searched the web, TradingView, MQL5 and academic papers, and took all numbers from the linked pages on 24 December 2026. We haven't repeated other people's tests, and there are surely more of them than we found. **Want to see a signal on your own chart?** [Drop your file on this page](https://fibalgo.github.io/technical-analysis-vs-coin-flip/), and it compares RSI, MACD and candlestick patterns with luck.

**Do you know another test with a control group, or is a number here wrong?** Please [open an issue](https://github.com/FibAlgo/technical-analysis-vs-coin-flip/issues).

Nothing here is trading advice.
