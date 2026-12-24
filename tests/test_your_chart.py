'''Tries your_chart.py on made-up candles.'''
import math
import pathlib
import random
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import your_chart
import your_rule


def candles(seed, size=900, rise=0.0, tick=5):
    '''[(open, high, low, close)]. Every candle opens at the last close.'''
    rng, last, out = random.Random(seed), 100.0, []
    for _ in range(size):
        walk = [last]
        for _ in range(6):
            walk.append(walk[-1] * math.exp(rng.gauss(rise / 6, 0.004)))
        o, h, l, c = (round(x, tick) for x in (walk[0], max(walk), min(walk), walk[-1]))
        out.append((o, max(h, o, c), min(l, o, c), c))
        last = c
    return out


def market(*charts):
    your_rule.prepare({'chart %d' % n: [(t, c, h, l, o) for t, (o, h, l, c) in enumerate(made)] for n, made in enumerate(charts)})


# RSI gets the numbers of your_rule.py, in the real market and in the made-up ones, and no signal looks ahead
market(candles(1, 1500), candles(2, 1500))
for number in range(5):
    counted = your_chart.count(number)
    assert counted['rsi'] == your_rule.count(number), 'RSI differs from your_rule.py'
    assert counted['rsi'] == tuple(map(sum, zip(counted['rsi_up'], counted['rsi_down'])))
compared, changed = your_chart.look_ahead()
assert compared > 5000 and not changed, 'a signal has changed after later candles were cut off'

# The patterns that need a wick, drawn by hand after a fall. Upside down they are the same ones after a rise
fall = [(120 - i, 120.5 - i, 118.5 - i, 119 - i) for i in range(12)]
YES = {'hammer': [(108, 108.55, 105.5, 108.5), (108.5, 108.6, 105.6, 108.1), (108, 108, 107, 108)],
       'inverted': [(105.5, 108.5, 105.45, 106), (106, 109, 105.8, 105.8)]}
NO = [(108, 108.55, 107.2, 108.5),  # the lower wick is shorter than twice the body
      (108, 109.2, 105.5, 108.5),   # too much of an upper wick
      (108, 108, 108, 108)]         # nothing happened


def upside_down(bars):
    return [(240 - o, 240 - l, 240 - h, 240 - c) for o, h, l, c in bars]


def found(bars):
    return your_chart.wicks(*map(list, zip(*bars)))


for name, shapes in YES.items():
    for shape in shapes:
        assert found(fall + [shape])[-1:] == [(name, 12, 1)], (name, shape)
        assert found(upside_down(fall + [shape]))[-1:] == [(name, 12, -1)], (name, shape, 'upside down')
for shape in NO:
    assert not [x for x in found(fall + [shape]) if x[1] == 12], shape

# A coin that turns a candle around swaps its wicks. The body is turned around the average move of the chart, which rises here
market(candles(3, 1500, 0.001))
sides, moves, turned = your_rule.MARKET[0][0][:3]
trend = sum(moves[0]) / len(moves[0])
for old, new in zip(zip(*moves), zip(*turned)):
    (c, h, l, o), (c2, h2, l2, o2) = old, new
    assert o2 == -o and (not c or abs(c + c2 - 2 * trend) <= 2) and l2 <= min(o2, c2) and max(o2, c2) <= h2
    assert h2 - max(o2, c2) == min(o, c) - l and min(o2, c2) - l2 == h - max(o, c), 'the wicks must change places'

# Charts that only luck moves, with a strong rise and big price steps. Nothing in the table should look clever more often than by luck
above = below = rows = 0
for seed in range(10):
    market(candles(200 + seed, 900, 0.0015, 1))
    real, luck = your_chart.count(0), [your_chart.count(n) for n in range(1, 41)]
    verdicts = [row[5] for row in your_chart.table(real, luck) if row[5] != 'too few']
    above, below, rows = above + verdicts.count('ABOVE'), below + verdicts.count('BELOW'), rows + len(verdicts)
assert rows > 80 and above <= 0.12 * rows and below <= 0.12 * rows, 'above %d and below %d of %d rows that only luck moves' % (above, below, rows)
print('All checks passed')
