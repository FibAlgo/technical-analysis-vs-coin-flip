# Technical analysis vs a coin flip

**English** · [简体中文](README.zh-CN.md)

[![tests](https://github.com/FibAlgo/technical-analysis-vs-coin-flip/actions/workflows/tests.yml/badge.svg)](https://github.com/FibAlgo/technical-analysis-vs-coin-flip/actions/workflows/tests.yml)

Popular trading ideas, each next to a control group: made-up markets where only luck decides.

**Try it on your own chart: [drop your file on this page](https://fibalgo.github.io/technical-analysis-vs-coin-flip/).** It counts how often RSI, MACD, moving averages, Bollinger Bands and candlestick patterns got the direction right on your candles, next to pure luck. You can also write your own rule there. No Python needed, and the file stays on your computer.

**What did others find?** More than 20 authors have tested RSI, MACD, Bollinger Bands, moving averages, breakouts, candlesticks, chart patterns, and support and resistance. [All their numbers in one table](WHO-TESTED-INDICATORS.md), each next to its control group. The few that beat luck are in it, too.

Three results from the Federal Reserve’s daily exchange rates:

- **A small AI model (KNN) predicted whether an exchange rate would be higher or lower four trading days later.** It got 66.5% right on days it had seen, but only 50.3% on new days. On new days, luck alone gives 49.7% to 50.4%.
- **RSI signals got the direction right 48.6% of the time** (2,937 signals, checked 20 trading days later). Luck alone gives 47.0% to 53.2%.
- **Big moves came in groups, but didn’t tell us which way the price would go.** After one of the 25 biggest moves of the past 250 days, the next day also cleared that threshold 16.6% of the time. In random order, it was 10.0%. When the next day’s rate changed, it moved in the same direction as the big move 49.9% of the time.

**Have a rule of your own?** Write it [on the page](https://fibalgo.github.io/technical-analysis-vs-coin-flip/#own) or in [`your_rule.py`](#test-your-own-rule). Both compare it with luck in the same way.

Each Python script here takes one popular idea and counts how often it was right on the Federal Reserve's daily exchange rates: nine currencies against the US dollar, going back to 1974, up to 18 December 2026. Then it runs the same count on 200 to 2,000 made-up markets where only luck decides. If the real result lies inside the range that luck reaches, it can't be told apart from luck.

<img src="charts/overview.svg" width="720" alt="How often nine calls about direction were right, next to the range of coin-flip markets. All nine lie inside the range.">

Indicators and chart patterns are judged 20 trading days after the signal, candlesticks after four weeks, the AI model after four days. The candles are weekly and built from one rate a day. The real highs and lows are missing, so patterns that need a wick aren’t counted.

**All nine results in the chart fall within the range of luck.** The chart counts how often the direction was right, not how much a trade earned.

**On TradingView?** Our open-source [Event Stats](https://github.com/FibAlgo/free-tradingview-indicators#event-stats-up-rate-after-events-vs-base-rate) counts what the price did on your own chart after RSI crossed back above 30, next to the average candle. [29 more free indicators](https://fibalgo.com/library?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme-top) open with a free account: an email address and a 6-digit code.

Four of the nine are trend rules: the golden and death cross, the 200-day moving average, MACD and the 20-day breakout. We also tested each rule by holding a position every day: long while it says up, short while it says down. A rule can be right about half the time and still earn, if its wins are bigger than its losses. In 1975–1998, all four earned more than the coin-flip range, before costs and interest. Most of the gain came before 1990. Since 1999, all four have been inside the range.

## Test your own rule

```
git clone https://github.com/FibAlgo/technical-analysis-vs-coin-flip
cd technical-analysis-vs-coin-flip
python your_rule.py              # Fed exchange rates
python your_rule.py chart.csv    # your own chart: replace chart.csv with your file name
```

Python 3.8 or later, nothing to install. The script starts with the RSI rule from the chart above. With no file name, you should see this after a few minutes:

```
Fed H.10, 9 currencies, 98,452 daily rates up to 2026-12-18
2,937 signals. 20 trading days later 48.6% of them were right.
In 95% of 1,000 coin-flip markets the same rule was right 47.0% to 53.2% of the time.
Inside that range: this cannot be told apart from luck.
```

Then replace `rule()` in [`your_rule.py`](your_rule.py) with your own. For example, sell every new 20-day high:

```python
def rule(price):
    # price: daily rates of one currency, oldest first. -1 says down, 1 says up
    return [(day, -1) for day in range(20, len(price))
            if price[day] > max(price[day - 20:day])]
```

It warns you if your rule looks at prices from after the signal.

### On your own chart

1. **Export the candles.**
   - **TradingView** (Plus plan or higher): choose "Download chart data…" from the dropdown menu above the chart. You get the candles that are loaded, so scroll the chart to the left first if you want more.
   - **MetaTrader 5** (free): press Ctrl+U, open the Bars tab, choose the symbol and the time frame, click Request, then export the bars.
   - **Dukascopy** and **Binance** (free): the CSV files of Dukascopy's Historical Data Export and of data.binance.vision work as they are.
2. **Give the file to a script.** [`your_chart.py`](your_chart.py) counts the six indicator rules and 19 candlestick patterns, `your_rule.py` counts your own rule. Or [drop it on the page](https://fibalgo.github.io/technical-analysis-vs-coin-flip/), which runs the same two scripts in your browser.

```
python your_chart.py chart.csv
python your_rule.py chart.csv
```

You can try them with the two files in [`examples/`](examples). A random number generator made them, so there is nothing to find in them. That MACD is below its range here is luck:

```
$ python your_chart.py examples/random_tradingview.csv
...
20 candles after the signal             cases   right   pure luck
  MACD crosses its signal line            227   44.5%   45.2% to 55.2%   BELOW
  RSI back above 30 or below 70            79   46.8%   36.7% to 64.4%   inside
  20-candle breakout                       89   47.2%   40.4% to 60.3%   inside
...
2 of 18 rows outside the range of luck. In 22% of the coin-flip markets at least as many are outside.
```

```
$ python your_rule.py examples/random_tradingview.csv
random_tradingview.csv: 3,000 candles from 2026-01-05 to 2026-06-26. The price rose 1.5%.
79 signals. 20 candles later 46.8% of them were right.
In 95% of 1,000 coin-flip markets with the same trend the same rule was right 36.7% to 64.4% of the time.
Inside that range: this cannot be told apart from luck.
```

- **The coin-flip markets keep the trend of your chart.** Without it, almost any rule that buys looks clever on a chart that went up. We tried it on 160 made-up charts with a steady rise and nothing else but luck: compared with a plain coin, buying every 20-candle breakout looked better than luck in 67 of them. With the trend kept, in 3 ([`tests/trend_check.py`](tests/trend_check.py)).
- **Few signals, wide range.** With 79 signals, anything from 37% to 64% can be luck. The script needs at least 300 candles, and 3,000 or more are better. The first 250 only warm up. If a rule really is right 55% of the time, it takes about 6,000 candles for MACD or engulfing to show it in four of five charts, and about 45,000 for RSI, which signals less often.
- **Does your rule need highs and lows?** Write `def rule(price, high, low)`.
- **Several charts are counted together:** `python your_rule.py gold.csv silver.csv`. Take them from the same source, so that their clocks agree.
- **Use normal candles,** not Heikin Ashi or Renko. Nobody traded at those prices.
- Your file is only read on your computer.

**Want to test order blocks or liquidity sweeps?** Our [ICT / SMC backtest](https://github.com/FibAlgo/smart-money-concepts-backtest#test-your-own-chart) reads the same CSV. For SMT divergence, give it two charts with the same candle interval.

## The seven studies

### 1. How often is a small AI model right on days it hasn't seen?

**50.3% of the time. On days it had already seen: 66.5%.** On new days, coin-flip markets give 49.7% to 50.4%. And in a market made of coin flips, where there is nothing to learn, the model still scores 66.5% on the days it has seen.

<img src="charts/66-percent-right-or-luck.webp" width="800" alt="Animation: a small AI model is right 66.5% of the time on days it had already seen, and 66.5% on coin-flip markets too. On new days it is right 50.3% of the time, inside luck’s range of 49.7% to 50.4%.">

15 seconds, no sound. Share it if you like: [the film as MP4](https://github.com/FibAlgo/technical-analysis-vs-coin-flip/raw/media/66-percent-right-or-luck.mp4). The same numbers [as a still chart](charts/ai-seen-vs-new.svg).

The model looks up the 8 past days most like today and follows what most of them did (nearest neighbours). [`ai_seen_vs_new.py`](ai_seen_vs_new.py) · [Full article](https://fibalgo.com/education/ai-trading-indicators-guide?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme)

### 2. Do RSI, MACD, Bollinger Bands and moving averages call the direction?

**Not in this count. A month after the signal, six textbook rules were right 48.6% to 52.0% of the time over all years, all inside the coin-flip range.** Up to 1998 two of them were outside it: the 20-day breakout was right 55.6% of the time (coin: 46.8% to 53.1%), the Bollinger rule only 46.1% (47.1% to 53.0%).

Following the four trend rules every day earned 2.5% to 4.2% a year up to 1998, before costs and interest, when luck gives about ±2%. Since 1999 it has been −0.3% to 1.0%.

<img src="charts/trend-rules.svg" width="720" alt="The yearly gain of four trend rules, added up since 1975: 89% by 1989, 100% by 1998 and 110% by 2026.">

The average of the four trend rules, each year's gain added up, before costs. Grey: 95% of 1,000 coin-flip markets. Most of the gain came before 1990, a cut we chose after seeing this chart. The chart counts every year the same, the yearly figures above count every day of every currency the same, so the two don't add up exactly. [`indicator_count.py`](indicator_count.py) · [Full article](https://fibalgo.com/education/does-technical-analysis-work?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme)

### 3. Do candlestick patterns work?

**Four weeks later, 15 patterns on weekly candles were right in 48.8% of 4,040 cases. A coin gets 47.7% to 52.3%.** No single pattern left its own range either.

<img src="charts/candlestick-patterns.svg" width="720" alt="Eight groups of candlestick patterns, each inside the range of a coin.">

A candle opens at the first rate of the week and closes at the last one. Patterns that need a wick are left out, because one rate a day has no real highs and lows. [`candle_count.py`](candle_count.py) · [Full article](https://fibalgo.com/education/candlestick-patterns-cheat-sheet?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme)

### 4. Do chart patterns work?

**No single pattern beat the coin on the same question at more than one swing size. All patterns together came out slightly above the coin's range at some sizes, and we can't say why.**

<img src="charts/chart-patterns.svg" width="720" alt="14 chart pattern families next to the range of a coin. Triple tops and bottoms and rectangles lie above it, the other twelve inside.">

- **Has the rate moved in the breakout direction 20 trading days later?** At the main swing size, 12 of 14 families were inside the range. Triple tops and bottoms (right in 22 of 30) and rectangles were above it, but not at the smaller or larger size. Luck alone puts two or more families outside in 16% of the coin-flip markets. All together: 52.0% at the main size, inside. Without flags, which have only one size, 52.9% at the smaller size (coin: 47.8% to 52.2%) and 54.7% at the larger (45.6% to 54.3%), both just above.
- **Does it reach the pattern's target before its stop?** Three families were above the range at the main size, none of them at another size. Luck puts three or more outside in only 4% of the markets.

[`chart_pattern_count.py`](chart_pattern_count.py) · [Full article](https://fibalgo.com/education/chart-patterns-cheat-sheet?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme)

### 5. Do losing trades come in streaks?

**No. If anything, a little less often than luck would have it.** 20,326 simulated trades of six textbook rules in 17 currencies had 1,537 streaks of three or more losses. In random order, the same trades average 1,555. Longer streaks fell further behind: 179 of seven or more, against 208.

<img src="charts/losing-streaks.svg" width="720" alt="Losing streaks counted and in random order. 3 or more: 1,537 and 1,555. 5 or more: 518 and 555. 7 or more: 179 and 208. 10 or more: 38 and 49.">

[`streak_study.py`](streak_study.py) · [Full article](https://fibalgo.com/education/losing-streaks-in-trading?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme)

### 6. Does a big day bring another big day?

**Yes. After one of the 25 biggest days of the last 250, the next day was that big again 16.6% of the time. In random order it would be 10.0%.** It says nothing about direction: the next day went the same way 49.9% of the time.

<img src="charts/volatility.svg" width="480" alt="209 weeks of EUR/USD in real order and shuffled. In real order the widest weeks stand in two groups.">

The same 209 weeks of EUR/USD, 2007 to 2010, in real order (top) and shuffled (bottom). The 21 widest are gold. [`volatility_clusters.py`](volatility_clusters.py) · [Full article](https://fibalgo.com/education/volatility-clustering?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme)

### 7. Which RSI setting works best?

**We found none. A week after the signal, the best of 30 settings was right 50.5% of the time. In coin-flip markets the best of 30 averages 53.3%.** Four of the 30 were below the coin's range; luck alone puts four or more outside in 12% of the coin-flip markets. Only settings with at least 100 signals compete, in the coin-flip markets too.

<img src="charts/rsi-settings.svg" width="720" alt="Eight RSI settings, two past winners in later years, two rules with a trend filter and Larry Connors' RSI(2) rule, each next to the range of a coin. Two settings lie below the range, everything else inside.">

Dot: how often the rule was right. Grey bar: where 95% of the coin-flip markets ended up. The bars are lined up at their middles, so the dot shows the distance from there. Orange: below that range.

- **The best setting of the past was ordinary afterwards.** Up to 1998, RSI(2) with the lines at 65 and 35 came first, right 51.1% of the time. Since 1999 it has been right 50.2% of the time, 11th of the 24 settings with enough signals. In 95% of the coin-flip markets, a winner picked the same way is right 43.3% to 58.1% of the time afterwards.
- **A high win rate can come from the exit alone.** Larry Connors' RSI(2) rule closes 63.6% of its trades in profit. On coin flips it closes 63.3% on average: getting out as soon as the price crosses its 5-day average makes many small wins and fewer, larger losses.
- **Some results did leave the range.** Taking the signal when RSI enters the zone instead of leaving it, 12 of the 26 settings were below the range after a week. With a 200-day average as a filter, three of 32 combinations (after 5 or 20 days) were above it over all years, none of them both before and since 1999. RSI(21) 80/20 entries gained 0.60% on average, more than the coin's best of 30 (up to 0.33%), but there were only 135 of them.

**Does waiting for a higher RSI make a better short? No level from 60 to 85 did better than a coin.** RSI(14) closed above 70, coming from 70 or below, 1,517 times. A month (20 trading days) later the rate was lower in 46.1% of those cases. Coin-flip markets give 46.4% to 53.6%. At 80 it was 47.7% of 264 cases (coin: 41.5% to 59.7%), at 85 exactly half of 60. Five of these 26 levels, 70 among them, came out below the coin's range, by less than one percentage point. That is no buy signal: neighbouring levels share many of the same cases, and counted since 1999 only, all 26 are inside the range.

<img src="charts/rsi-levels-60-to-85.png" width="800" alt="How often nine exchange rates were lower a month after daily RSI(14) closed above each level from 60 to 85, since 1974: 49% at 60, 48% at 65, 46% at 70, 45% at 75, 48% at 80 and 50% at 85. The cases fall from 3,954 to 60. A grey band shows where 95% of 1,000 coin-flip markets land. The line never rises above it.">

To check a level yourself, replace the last three lines of `rule()` in [`your_rule.py`](your_rule.py) with this one, put your level in place of 70 and run `python your_rule.py`:

```python
    return [(day, -1) for day in range(1, len(price)) if rsi[day - 1] <= 70 < rsi[day]]
```

[`rsi_settings_count.py`](rsi_settings_count.py) · [Full article](https://fibalgo.com/education/best-rsi-settings?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme)

## Run the studies

`python indicator_count.py` prints the tables of study 2, and the other scripts work the same way. Only `ai_seen_vs_new.py` needs `pip install numpy scipy`. Every script loads the rates itself and takes a few minutes, some of them longer. The options and the exact rules stand at the top of each file. What the scripts printed for us is in [`results/`](results), so you can compare. `bash tests/all.sh` runs all checks but the one of the browser page, `tests/test_page.py`.

## How the coin works

- Every daily move keeps its real size. One coin a day decides whether all nine currencies keep that day's direction or all turn around. Quiet and wild times stay where they were, and so do the links between the currencies.
- Then the same count runs again: in 1,000 such markets for the indicators and the RSI settings, 2,000 for the patterns, 200 for the AI model. The middle 95% are the grey bar.
- Studies 5 and 6 shuffle the order of the trades or days instead.
- The rules of studies 2, 3, 4 and 7 were written down before the first count.

## What this can't tell you

- **Small edges can hide.** "Can't be told apart from luck" is not "proven useless". Most of these ranges are wide enough to hide an edge of one or two percentage points. For a single chart pattern, even five points or more can hide.
- **The seven studies use only currencies, one rate a day.** No stocks, no crypto, nothing within the day, and no highs, lows or volume. For those, [try your own chart](#on-your-own-chart).
- **Being right isn't earning money.** Apart from the trend rules in study 2 and one RSI result in study 7, the numbers above say how often something was right, not what it earned.

## Data and licence

Rates: Board of Governors of the Federal Reserve System, Foreign Exchange Rates, H.10. Some scripts can also use the euro reference rates of the European Central Bank. The scripts download them, no rates are stored here. All counts and percentages are our own calculations. Code: [MIT](LICENSE). The page runs Python with [Pyodide](https://pyodide.org) (MPL 2.0); `web/python_stdlib.zip` is Python's own standard library from there (PSF licence). Nothing here is trading advice.

Found a mistake? Please open an issue.

---

Made by [FibAlgo](https://fibalgo.com/?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme). Our [open-source TradingView indicators](https://github.com/FibAlgo/free-tradingview-indicators) are on GitHub too, and 29 more free ones (order blocks, fair value gaps, liquidity, Wyckoff) open with a [free FibAlgo account](https://fibalgo.com/signup?plan=basic&utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme).
