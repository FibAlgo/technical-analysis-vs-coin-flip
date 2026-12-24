'''Tries your_rule.py on made-up prices. The first check only fits the RSI example that comes with it.'''
import math
import os
import pathlib
import random
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from itertools import accumulate

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import indicator_count
import your_rule
from read_candles import read_candles


def tomorrow(price):
    '''A rule that already knows the next day'''
    return [(day, 1 if price[day + 1] > price[day] else -1) for day in range(len(price) - 1)]


def middle(price):
    '''A rule that finds a low with the ten days after it'''
    return [(day, 1) for day in range(10, len(price) - 10) if price[day] == min(price[day - 10:day + 11])]


def fading(price):
    '''A rule that calls a high ten days later, as it should, but takes the call back if a higher one follows soon'''
    tops = [day for day in range(10, len(price) - 10) if price[day] == max(price[day - 10:day + 11])]
    return [(day + 10, -1) for day, after in zip(tops, tops[1:] + [None]) if after is None or after - day > 40 or price[after] < price[day]]


for seed in range(6):
    rng = random.Random(seed)
    price = [round(1e8 * math.exp(p)) for p in accumulate(rng.gauss(0, 0.006) for _ in range(1500))]
    ours = sorted(s for s in your_rule.rule(price) if s[0] >= indicator_count.WARM)
    assert ours == sorted((day, side) for which, day, side in indicator_count.signals(price)[0] if which == 3), 'RSI differs from indicator_count.py'
    assert not your_rule.peeks(your_rule.rule, price), 'an honest rule was called a peeking one'
    assert your_rule.peeks(tomorrow, price) and your_rule.peeks(middle, price), 'a peeking rule was not noticed'
    assert your_rule.peeks(fading, price), 'a rule that takes calls back was not noticed'

your_rule.prepare({'MADEUP': [('%05d' % i, 1 + i / 1000) for i in range(400)]})
your_rule.rule = lambda price: [(day, 1) for day in range(300, 390)]
assert your_rule.count(0) == (90, 80, 0), 'in a market that only rises, up is always right'
seen, right, wrong = your_rule.count(1)
assert seen == 90 and right and wrong, 'a coin must turn some of the days around'


# Your own candles

def candles(seed, size=1200, drift=0.0):
    '''[(open, high, low, close)] with five decimals'''
    rng, last, out = random.Random(seed), 1.1, []
    for _ in range(size):
        walk = [last * math.exp(rng.gauss(0, 0.001))]
        for _ in range(6):
            walk.append(walk[-1] * math.exp(rng.gauss(drift / 6, 0.004)))
        out.append(tuple(round(x, 5) for x in (walk[0], max(walk), min(walk), walk[-1])))
        last = walk[-1]
    return out


def rows(form, separator=','):
    return '\n'.join(separator.join([form(t)] + ['%.5f' % x for x in c]) for t, c in zip(hours, made))


made = candles(1)
hours = [datetime(1969, 12, 1, tzinfo=timezone.utc) + timedelta(hours=i) for i in range(len(made))]
new_york = timezone(timedelta(hours=-5))
FILES = {
    'TradingView, UNIX time': ('time,open,high,low,close,Volume,RSI\n' + rows(lambda t: '%d' % t.timestamp()).replace('\n', ',1200,NaN\n') + ',1200,NaN', 'utf-8'),
    'TradingView, ISO time': ('time,open,high,low,close\n' + rows(lambda t: t.astimezone(new_york).isoformat()), 'utf-8'),
    'MetaTrader 5': ('<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\n' + rows(lambda t: t.strftime('%Y.%m.%d\t%H:%M:%S'), '\t'), 'utf-16'),
    'no header, decimal commas': (rows(lambda t: t.strftime('%Y-%m-%d %H:%M'), ';').replace('.', ','), 'utf-8'),
    'Excel in the United States': ('time,open,high,low,close\n' + rows(lambda t: '%d/%d/%d %d:%02d' % (t.month, t.day, t.year, t.hour, t.minute)), 'utf-8'),
    'Excel, AM and PM': ('time,open,high,low,close\n' + rows(lambda t: '%d/%d/%d %d:00:00 %s' % (t.month, t.day, t.year, t.hour % 12 or 12, 'PM' if t.hour > 11 else 'AM')), 'utf-8'),
    'Excel in China': ('time,open,high,low,close\n' + rows(lambda t: '%d/%d/%d %d:00' % (t.year, t.month, t.day, t.hour)), 'utf-8'),
    'Dukascopy': ('Gmt time,Open,High,Low,Close,Volume\n' + rows(lambda t: t.strftime('%d.%m.%Y %H:%M:%S.000')).replace('\n', ',12.5\n') + ',12.5', 'utf-8'),
}
with tempfile.TemporaryDirectory() as folder:
    path = os.path.join(folder, 'chart.csv')
    for name, (text, coding) in FILES.items():
        with open(path, 'wb') as file:
            file.write(text.encode(coding))
        got, bad = read_candles(path)
        assert got == [(t, *c) for t, c in zip(hours, made)] and not bad, name
    days = [(datetime(2020, 1, 1, tzinfo=timezone.utc) + timedelta(days=i), *(round(3000 * x, 2) for x in c)) for i, c in enumerate(made)]
    for name, head, line in (('Nasdaq', 'Date,Close/Last,Volume,Open,High,Low', '{0:%m/%d/%Y},${4:.2f},1200,${1:.2f},${2:.2f},${3:.2f}'),
                             ('investing.com', '"Date","Price","Open","High","Low","Vol.","Change %"', '"{0:%m/%d/%Y}","{4:,.2f}","{1:,.2f}","{2:,.2f}","{3:,.2f}","1.2K","0.1%"')):
        with open(path, 'w') as file:  # the newest day comes first
            file.write('\n'.join([head] + [line.format(*day) for day in reversed(days)]))
        assert read_candles(path) == (days, 0), name
    for name, coding, head, line in (('AkShare', 'utf-8', '日期,股票代码,开盘,收盘,最高,最低,成交量', '{0:%Y-%m-%d},000001,{1:.2f},{4:.2f},{2:.2f},{3:.2f},1200'),
                                     ('AkShare, saved by Excel in China', 'gb18030', '日期,开盘,收盘,最高,最低', '{0:%Y/%m/%d},{1:.2f},{4:.2f},{2:.2f},{3:.2f}'),
                                     ('Tushare', 'utf-8', 'ts_code,trade_date,open,high,low,close,pre_close', '000001.SZ,{0:%Y%m%d},{1:.2f},{2:.2f},{3:.2f},{4:.2f},1'),
                                     ('BaoStock', 'utf-8', 'date,code,open,high,low,close,volume', '{0:%Y-%m-%d},sz.000001,{1:.2f},{2:.2f},{3:.2f},{4:.2f},1')):
        with open(path, 'wb') as file:
            file.write('\n'.join([head] + [line.format(*day) for day in days]).encode(coding))
        assert read_candles(path) == (days, 0), name
    with open(path, 'w') as file:
        file.write('time,open,high,low,close\n' + rows(lambda t: t.strftime('%Y-%m-%d %H:%M')) + '\n2026-01-01,1,0.5,2,1\n')
    assert read_candles(path)[1] == 1, 'a high below its low makes no candle'
    with open(path, 'w') as file:
        file.write('time,open,high,low,close\n' + rows(lambda t: t.strftime('%Y-%m-%d %H:%M') if t.hour > 2 else 'at night'))
    try:
        read_candles(path)
    except SystemExit as reason:
        assert '150 of 1200 rows could not be read' in str(reason) and 'at night' in str(reason), reason
    else:
        raise AssertionError('a file with holes must be refused')


def market(made):
    your_rule.prepare({'chart.csv': [(t, c, h, l, o) for t, (o, h, l, c) in enumerate(made)]})
    return your_rule.MARKET[0][0]


sides, moves, turned, _, step = market(made)
assert step == 1000 and all(not price % step for side in sides for price in side), 'the price step of the file is 0.00001'
assert all(not price % step for number in range(1, 5) for side in next(your_rule.market(number)) for price in side), 'coin-flip prices must keep to it'
same = your_rule.flipped(sides, moves, turned, [1] * len(moves[0]))
assert all(abs(a - b) <= 2 for one, other in zip(same, sides) for a, b in zip(one, other)), 'a coin that turns nothing must leave the chart alone'
for seed in range(4):
    price, high, low, opened = your_rule.flipped(sides, moves, turned, random.Random(seed).choices((-1, 1), k=len(moves[0])))
    assert all(l <= min(o, c) and max(o, c) <= h for c, h, l, o in zip(price, high, low, opened)), 'a turned candle is still a candle'


def breakout(price, high, low):
    return [(day, 1) for day in range(20, len(price)) if price[day] > max(high[day - 20:day])]


def top(price, high, low):
    '''A rule that finds a high with the four candles after it'''
    return [(day, -1) for day in range(20, len(price)) if high[day] == max(high[day - 20:day + 5])]


assert your_rule.wants(breakout) == [0, 1, 2] and your_rule.wants(lambda price, length=14: []) == [0] and your_rule.wants(lambda low, close: []) == [2, 0]
try:
    your_rule.wants(lambda price, volume: [])
except ValueError as problem:
    assert 'volume' in str(problem)
else:
    raise AssertionError('a rule that asks for volume must be told that there is none')
assert not your_rule.peeks(breakout, *sides[:3]) and your_rule.peeks(top, *sides[:3])

your_rule.rule, above = breakout, 0
for seed in range(12):  # charts that only luck moves, with a strong trend: buying breakouts must not look clever in them
    market(candles(100 + seed, 900, 0.002))
    _, right, wrong = your_rule.count(0)
    luck = sorted(r / (r + w) for _, r, w in map(your_rule.count, range(1, 41)) if r + w)
    above += right / (right + wrong) > luck[-1]
assert above <= 3, 'the trend was mistaken for skill in %d of 12 charts' % above

heikin = [(0, *made[0][:3], sum(made[0]) / 4)]
for t, (o, h, l, c) in enumerate(made[1:], 1):
    start, end = (heikin[-1][1] + heikin[-1][4]) / 2, (o + h + l + c) / 4
    heikin.append((t, start, max(h, start, end), min(l, start, end), end))
assert your_rule.heikin_ashi(heikin) and not your_rule.heikin_ashi([(t, *c) for t, c in enumerate(made)])
days = [(datetime(2020, 1, 1) + timedelta(days=t), *c) for t, c in enumerate(made)]
halved = days[:700] + [(t, *(x / 4 for x in c)) for t, *c in days[700:]]  # a stock split, four for one
assert your_rule.split(halved)[0] == days[700][0].date() and round(your_rule.split(halved)[1]) in (-76, -75, -74) and not your_rule.split(days)
your_rule.prepare({'split': [(t, c, h, l, o) for t, o, h, l, c in halved]})
with_split = your_rule.MARKET[0][0][2][0]
your_rule.prepare({'no split': [(t, c, h, l, o) for t, o, h, l, c in days]})
assert sum(abs(a - b) > 1e8 for a, b in zip(with_split, your_rule.MARKET[0][0][2][0])) == 1, 'a split must not change the trend'
print('All checks passed')
