# 技术分析 vs 抛硬币

[English](README.md) · **简体中文**

[![tests](https://github.com/FibAlgo/technical-analysis-vs-coin-flip/actions/workflows/tests.yml/badge.svg)](https://github.com/FibAlgo/technical-analysis-vs-coin-flip/actions/workflows/tests.yml)

**每条规则都配了随机对照组：** 只由运气决定涨跌的随机行情。

**用你自己的图表试试：[打开网页，选择 K 线文件](https://fibalgo.github.io/technical-analysis-vs-coin-flip/?lang=zh)。** 网页会统计 RSI、MACD、均线、布林带和 K 线形态在你的图表上有多少次猜对了方向，和纯靠运气的结果放在一起比。也可以写自己的规则来测。不用装 Python，文件只在你的设备上读取，不会上传。

**别人测出了什么？** 有 20 多位作者和团队测过 RSI、MACD、布林带、均线、突破、K 线形态、图表形态、支撑和阻力。[他们的数字都在这一张表里](WHO-TESTED-INDICATORS.zh-CN.md)，每一项旁边都有对照组，少数胜过运气的也收在里面。

用美联储公布的每日汇率回测，先看三个结果：

- **小型 AI 模型（KNN）预测四个交易日后的涨跌。** 在见过的数据上，方向猜对了 66.5%；换成没见过的数据，只有 50.3%。在新数据上，纯靠运气也能猜对 49.7% 到 50.4%。
- **RSI 发出 2,937 次信号，20 个交易日后看，方向猜对了 48.6%。** 纯靠运气，能猜对 47.0% 到 53.2%。
- **大波动会扎堆，但看不出方向。** 当天波动幅度排进过去 250 天的前 25 名，次日波动也超过这条门槛的比例是 16.6%。把每天的行情随机打乱后，只有 10.0%。大波动之后，扣除次日汇率不变的情况，次日跟前一天同向的占 49.9%。

**想测自己的规则？** 可以[写在网页上](https://fibalgo.github.io/technical-analysis-vs-coin-flip/?lang=zh#own)，也可以写在 [`your_rule.py`](#检验你自己的规则) 里。两边的统计方法一样，都会和纯靠运气的结果比。

每个 Python 脚本都检验一个常见说法。数据是美联储公布的每日汇率：九种货币兑美元，最早从 1974 年开始，到 2026 年 12 月 18 日为止。脚本先统计这个说法对了多少次，然后在 200 到 2,000 组随机行情里，把同样的统计再跑一遍。如果真实结果落在运气能达到的范围之内，就无法排除只是运气。

<img src="charts/overview.zh.svg" width="720" alt="九种方向判断的准确率，以及随机行情的范围。九种全部落在范围之内。">

判断对错的时间点：技术指标和图表形态是信号出现后第 20 个交易日，K 线形态是四周后，AI 模型是四天后。周 K 线由每天一个汇率拼成，没有真正的最高价和最低价，所以需要影线的形态没有统计。

**图中这九种方法，准确率都没超出纯靠运气的范围。** 这里看的是方向猜对了多少次，不是赚了多少钱。

**在用 TradingView？** 我们的开源指标 [Event Stats](https://github.com/FibAlgo/free-tradingview-indicators/blob/main/README.zh-CN.md#event-stats-up-rate-after-events-vs-base-rate事件统计) 会在你自己的图表上统计：RSI 重新回到 30 以上之后，价格怎么走，再和全部 K 线的平均值比。另外还有 [29 个免费指标](https://fibalgo.com/zh/library?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme-top-zh)，注册免费账号就能用：填邮箱、收 6 位验证码。

其中四种是趋势规则：金叉和死叉、200 日均线、MACD、突破 20 日高低点。我们还按每种规则每天持仓：看涨时做多，看跌时做空。即使只猜对一半左右，只要对的时候赚得比错的时候亏得多，也能赚钱。1975 至 1998 年，这四种规则各自的收益都高于纯靠运气的范围（未计成本和利息），大部分收益来自 1990 年以前。1999 年以来，收益就没超出这个范围了。

## 检验你自己的规则

```
git clone https://github.com/FibAlgo/technical-analysis-vs-coin-flip
cd technical-analysis-vs-coin-flip
python your_rule.py              # 美联储汇率
python your_rule.py chart.csv    # 用自己的 K 线，把 chart.csv 换成你的文件名
```

需要 Python 3.8 或更高版本，不用安装其他库。脚本自带上图里的 RSI 规则。运行时不指定文件名，几分钟后应该看到：

```
Fed H.10, 9 currencies, 98,452 daily rates up to 2026-12-18
2,937 signals. 20 trading days later 48.6% of them were right.
In 95% of 1,000 coin-flip markets the same rule was right 47.0% to 53.2% of the time.
Inside that range: this cannot be told apart from luck.
```

然后把 [`your_rule.py`](your_rule.py) 里的 `rule()` 换成你自己的规则。比如，每次创 20 日新高就看跌：

```python
def rule(price):
    # price：一种货币的每日汇率，从旧到新。-1 看跌，1 看涨
    return [(day, -1) for day in range(20, len(price))
            if price[day] > max(price[day - 20:day])]
```

如果你的规则用到了信号之后的数据（未来函数），它会提醒你。

### 用你自己的 K 线

1. **导出 K 线。**
   - **TradingView**（Plus 或更高套餐）：在图表上方工具栏的下拉菜单里选“下载图表数据…”（Download chart data…）。图表加载了多少就导出多少，想要更多，先把图表往左拖。
   - **MetaTrader 5**（免费）：按 Ctrl+U 打开“交易品种”，切到“柱”（Bars）标签，选好品种和周期，点“请求”，再导出。
   - **Dukascopy** 和**币安**（免费）：Dukascopy 历史数据导出（Historical Data Export）的 CSV，以及 data.binance.vision 上的 CSV，都可以直接用。
2. **把文件交给脚本。** [`your_chart.py`](your_chart.py) 统计六条指标规则和 19 种 K 线形态，`your_rule.py` 统计你自己的规则。也可以[在网页上选文件](https://fibalgo.github.io/technical-analysis-vs-coin-flip/?lang=zh)，浏览器里跑的就是这两个脚本。

```
python your_chart.py chart.csv
python your_rule.py chart.csv
```

可以先用 [`examples/`](examples) 里的两个文件试跑。它们是随机生成的，本来就没有规律。下面 MACD 低于范围（BELOW），纯属运气：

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

- **对照用的随机行情会保留你这张图原有的涨跌趋势。** 不保留的话，只要行情一路上涨，几乎任何做多的规则都会显得很准。我们用 160 个虚构行情试过，里面只有稳定的涨势和随机波动：对照不带涨势时，“突破 20 根 K 线的高点就做多”在 67 个行情里看起来胜过运气；带上涨势之后，只剩 3 个（[`tests/trend_check.py`](tests/trend_check.py)）。
- **信号少，范围就宽。** 只有 79 次信号时，37% 到 64% 之间都可能只是运气。最少 300 根 K 线才能运行，建议 3,000 根以上；前 250 根只用来预热，不计入统计。如果一条规则真的有 55% 猜对方向，MACD 和吞没形态大约要 6,000 根 K 线，才能在五张图表里的四张上看出来；RSI 信号少，大约要 45,000 根。
- **规则要用最高价和最低价？** 写成 `def rule(price, high, low)`。
- **几个文件可以合在一起统计：** `python your_rule.py gold.csv silver.csv`。最好来自同一个来源，时间才对得上。
- **请用普通 K 线，** 不要用平均 K 线（Heikin Ashi）或砖形图（Renko），那些价格并不是真实的成交价。
- 文件只在你的电脑上读取，不会上传。

**想测订单块或流动性扫荡？** 我们的 [ICT / SMC 回测脚本](https://github.com/FibAlgo/smart-money-concepts-backtest/blob/main/README.zh-CN.md)可以直接读取同一个 CSV 文件。要测 SMT 背离，请用两个品种的文件，K 线周期要相同。

## 七项研究

### 1. 小型 AI 模型在没见过的数据上，准确率有多少？

**50.3%。在见过的数据（样本内）上是 66.5%。** 在没见过的数据（样本外）上，随机行情的范围是 49.7% 到 50.4%。而在完全由抛硬币生成、没有任何规律可学的市场里，模型的样本内准确率照样是 66.5%。

<img src="charts/66-percent-right-or-luck.zh-CN.webp" width="800" alt="动图：小型 AI 模型在见过的数据上准确率是 66.5%，在抛硬币生成的随机行情上照样是 66.5%；换成没见过的数据只有 50.3%，落在纯靠运气的范围（49.7% 到 50.4%）之内。">

15 秒，无声，欢迎转发：[下载 MP4](https://github.com/FibAlgo/technical-analysis-vs-coin-flip/raw/media/66-percent-right-or-luck.zh-CN.mp4)。同样的数字也有[静态图](charts/ai-seen-vs-new.svg)（英文，seen 指样本内，new 指样本外）。

模型会找出历史上和今天最像的 8 天，按其中多数的走势来判断（K 近邻算法，KNN）。[`ai_seen_vs_new.py`](ai_seen_vs_new.py) · [完整文章（英文）](https://fibalgo.com/education/ai-trading-indicators-guide?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme-zh)

### 2. RSI、MACD、布林带和均线能判断方向吗？

**从这次统计看，不能。信号出现一个月后，六条教科书经典规则在全部年份里的准确率在 48.6% 到 52.0% 之间，全部落在随机行情的范围内。** 截至 1998 年，有两条在范围之外：20 日突破的准确率是 55.6%（硬币 46.8% 到 53.1%），布林带规则只有 46.1%（硬币 47.1% 到 53.0%）。

如果每天都按其中四条趋势规则持仓，截至 1998 年，每年收益为 2.5% 到 4.2%（未计成本和利息），而纯靠运气大约在 ±2% 以内；1999 年以来是 −0.3% 到 1.0%。

<img src="charts/trend-rules.svg" width="720" alt="四条趋势规则的年收益从 1975 年起累加：到 1989 年 89%，到 1998 年 100%，到 2026 年 110%。">

四条趋势规则的平均年收益，逐年累加（单利），未扣成本。灰色：1,000 组随机行情中 95% 所在的范围。大部分收益来自 1990 年以前，这个分界是看过图之后才选的。图中每一年的权重相同，而上面的年收益按每种货币的每一天计算，所以两者不能精确对上。[`indicator_count.py`](indicator_count.py) · [完整文章（英文）](https://fibalgo.com/education/does-technical-analysis-work?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme-zh)

### 3. K线形态有用吗？

**在周线上，15 种形态共出现 4,040 次，四周后有 48.8% 判断正确。抛硬币是 47.7% 到 52.3%。** 单独看每一种形态，也没有一种超出对应的硬币范围。

<img src="charts/candlestick-patterns.svg" width="720" alt="八组K线形态，每一组都落在抛硬币的范围内。">

每根周K线以当周第一个汇率开盘，以最后一个汇率收盘。每天只有一个汇率，没有真实的最高价和最低价，所以需要影线的形态没有统计。[`candle_count.py`](candle_count.py) · [完整文章（英文）](https://fibalgo.com/education/candlestick-patterns-cheat-sheet?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme-zh)

### 4. 图表形态有用吗？

**同一项检验里，每种形态最多只在一个波段级别上胜过抛硬币。所有形态合在一起，在部分级别上略高于硬币的范围，原因我们说不清。**

<img src="charts/chart-patterns.svg" width="720" alt="14 类图表形态和抛硬币的范围。三重顶/三重底和矩形高于范围，其余 12 类在范围之内。">

- **突破后第 20 个交易日，汇率是否朝突破方向移动？** 在主要波段级别上，14 类中有 12 类落在范围内。三重顶/三重底（30 次中对了 22 次）和矩形高于范围，但在更小和更大的级别上都没有。单凭运气，也有 16% 的随机行情会出现两类或更多落在范围外。全部合计：主要级别 52.0%，在范围内。旗形只有一个级别，不计旗形时，较小级别是 52.9%（硬币 47.8% 到 52.2%），较大级别是 54.7%（硬币 45.6% 到 54.3%），都略高于范围。
- **是否先到目标价，后到止损价？** 在主要级别上有三类高于范围，换一个级别就都没有了。单凭运气，只有 4% 的随机行情会出现三类或更多落在范围外。

[`chart_pattern_count.py`](chart_pattern_count.py) · [完整文章（英文）](https://fibalgo.com/education/chart-patterns-cheat-sheet?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme-zh)

### 5. 亏损会扎堆出现吗？

**不会，甚至比随机情况略少。** 六条经典规则在 17 种货币上产生了 20,326 笔模拟交易，连续亏损三笔及以上出现了 1,537 次；同样的交易打乱顺序后，平均是 1,555 次。更长的连亏差得更多：七笔及以上 179 次，打乱后平均 208 次。

<img src="charts/losing-streaks.zh.svg" width="720" alt="连续亏损的实际次数和打乱顺序后的平均次数。3 笔及以上：1,537 和 1,555。5 笔及以上：518 和 555。7 笔及以上：179 和 208。10 笔及以上：38 和 49。">

[`streak_study.py`](streak_study.py) · [完整文章（英文）](https://fibalgo.com/education/losing-streaks-in-trading?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme-zh)

### 6. 大波动之后还会有大波动吗？

**会。如果某天是最近 250 个交易日里波动最大的 25 天之一，第二天仍是这种大波动的比例是 16.6%；打乱顺序后只有 10.0%。** 但这不能用来判断涨跌方向：第二天与当天同向的比例是 49.9%。

<img src="charts/volatility.svg" width="480" alt="EUR/USD 的 209 周，真实顺序和打乱后的顺序。真实顺序中，波动最大的那些周集中在两段时间里。">

EUR/USD 2007 至 2010 年的同一批 209 周，上图是真实顺序，下图是打乱后的顺序。金色是波动最大的 21 周。[`volatility_clusters.py`](volatility_clusters.py) · [完整文章（英文）](https://fibalgo.com/education/volatility-clustering?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme-zh)

### 7. RSI 参数怎么设最好？

**没有找到哪组参数明显更好。用信号判断一周后的涨跌，30 组中最好的一组准确率是 50.5%；在随机行情里，同样从 30 组里挑出最好的一组，准确率平均能到 53.3%。** 30 组中有四组的准确率低于随机行情的 95% 范围，而单凭运气，也有 12% 的随机行情会出现四组或更多落在范围外。只比较信号不少于 100 次的参数，随机行情也按同样的标准筛选。

<img src="charts/rsi-settings.svg" width="720" alt="八组 RSI 参数、两个过去的第一名在之后年份的表现、两条带趋势过滤的规则，以及 Larry Connors 的 RSI(2) 规则，和抛硬币的范围。两组低于范围，其余都在范围内。">

圆点：每条规则的准确率。灰条：95% 的随机行情落在这个范围内；各灰条按中点对齐，圆点的位置表示与中点的差距。橙色圆点：准确率低于这个范围。

- **过去的第一名，后来表现平平。** 截至 1998 年，准确率最高的是 RSI(2)，超买/超卖线为 65/35，准确率 51.1%；1999 年以来是 50.2%，在信号满 100 次的 24 组中排第 11。在随机行情里用同样的方法选出第一名，这个第一名后来的准确率，95% 落在 43.3% 到 58.1% 之间。
- **高胜率可能只是平仓方式造成的。** Larry Connors 的 RSI(2) 规则胜率为 63.6%，放到随机行情里平均也有 63.3%：价格一回到 5 日均线就平仓，结果是赚的次数多、每次赚得少，亏的次数少、每次亏得多。
- **也有结果在范围之外。** 如果把进入超买超卖区（而不是离开）当作信号，一周后 26 组参数中有 12 组低于范围。加上 200 日均线过滤后，32 种组合（5 天或 20 天后）中有三种在全部年份里高于范围，但没有一种在 1999 年前和 1999 年以来都高于范围。RSI(21) 80/20 的进入信号平均收益是 0.60%，高于随机行情中 30 组里最好的一组（最高 0.33%），但只有 135 次信号。

**RSI 越高，做空就越准吗？从 60 到 85，没有一个数值胜过抛硬币。** RSI(14) 收盘升破 70 共有 1,517 次，一个月（20 个交易日）后汇率更低的占 46.1%，随机行情是 46.4% 到 53.6%。升破 80 有 264 次，之后汇率更低的占 47.7%（随机行情 41.5% 到 59.7%）；升破 85 有 60 次，之后更低的正好一半。这 26 个数值中有五个（包括 70）低于随机行情的范围，但差距不到一个百分点。这不是做多信号：相邻的数值有很多次是重复的，而且只统计 1999 年以来的数据，26 个全部在范围之内。

<img src="charts/rsi-levels-60-to-85.zh-CN.png" width="800" alt="1974 年以来，九个货币对的日线 RSI(14) 收在 60 到 85 各个数值以上之后，过一个月汇率更低的比例：60 是 49%，65 是 48%，70 是 46%，75 是 45%，80 是 48%，85 是 50%。次数从 3,954 降到 60。灰色区域是 1,000 组随机行情中 95% 所在的范围，真实行情的线从未高于它。">

想自己验证某个数值：把 [`your_rule.py`](your_rule.py) 里 `rule()` 的最后三行换成下面这一行，把 70 改成你要测的数值，再运行 `python your_rule.py`：

```python
    return [(day, -1) for day in range(1, len(price)) if rsi[day - 1] <= 70 < rsi[day]]
```

[`rsi_settings_count.py`](rsi_settings_count.py) · [完整文章（英文）](https://fibalgo.com/education/best-rsi-settings?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme-zh)

## 运行这些研究

`python indicator_count.py` 会输出研究 2 的表格，其他脚本用法相同。只有 `ai_seen_vs_new.py` 需要 `pip install numpy scipy`。脚本会自动下载汇率数据，通常几分钟跑完，有几个更久。参数和完整规则写在每个文件的开头（英文）。我们运行得到的输出已经放在 [`results/`](results) 里，可以直接对照。`bash tests/all.sh` 运行除网页以外的全部测试，网页的测试在 `tests/test_page.py` 里。

## 随机行情是怎么生成的

- 每天的涨跌幅度都保留真实值，只有方向是随机的：每天抛一次硬币，决定九种货币是全部保持当天的方向，还是全部反转。这样，低波动期和高波动期仍在原来的位置，货币之间的联动也保留了下来。
- 然后用同样的规则重新统计：技术指标和 RSI 参数 1,000 个市场，形态 2,000 个，AI 模型 200 个。中间的 95% 就是灰条。
- 研究 5 和 6 不翻转方向，而是打乱交易或日期的顺序。
- 研究 2、3、4、7 的规则在第一次统计之前就已经写定。

## 这些结果不能说明什么

- **可能漏掉微弱的优势。** “无法排除运气”不等于“证明无效”。大多数范围都比较宽，一两个百分点的优势会被淹没在里面。对单个图表形态来说，五个百分点甚至更大的优势也可能看不出来。
- **七项研究只用了外汇，每天只有一个汇率。** 没有股票、加密货币和日内数据，也没有最高价、最低价和成交量。想测这些，可以[用你自己的 K 线](#用你自己的-k-线)。
- **判断正确不等于赚钱。** 除了研究 2 的趋势规则和研究 7 的一项 RSI 结果，上面的数字只说明对了多少次，不说明赚了多少。

## 数据与许可证

汇率来自美国联邦储备委员会（Board of Governors of the Federal Reserve System, Foreign Exchange Rates, H.10）。部分脚本也可以改用欧洲央行的欧元参考汇率。脚本运行时会自动下载，本仓库不保存汇率数据。所有次数和百分比都是我们自己计算的。代码采用 [MIT 许可证](LICENSE)。内容不构成投资建议。

发现错误？欢迎提 Issue，中文、英文都可以。

---

由 [FibAlgo](https://fibalgo.com/zh?utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme-zh) 开发。我们的[开源 TradingView 指标](https://github.com/FibAlgo/free-tradingview-indicators/blob/main/README.zh-CN.md)也在 GitHub 上，另有 29 个免费指标（订单块、公允价值缺口、流动性、威科夫等），[注册免费账号](https://fibalgo.com/zh/signup?plan=basic&utm_source=github&utm_medium=referral&utm_campaign=technical-analysis-vs-coin-flip&utm_content=readme-zh)后即可使用。
