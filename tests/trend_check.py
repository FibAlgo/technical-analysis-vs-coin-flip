'''Why do the coin-flip markets of your own file keep its trend?

This makes 160 charts in which a steady rise and luck are all there is. No candle says anything about the next one, so a rule should
leave the range of luck in only a few of them. This one buys every close above the last 20 highs. It is compared with coins that
keep the trend, as your_rule.py does it, and with coins that don't.

    python tests/trend_check.py    takes a few minutes
'''
import math
import os
import pathlib
import random
import sys
from multiprocessing import Pool

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import your_rule

CHARTS, CANDLES, COINS = 160, 1500, 120
RISE, SIZE = 0.0008, 0.01  # average rise per candle and usual size of a candle: 0.08% and 1%


def chart(seed):
    '''[(time, close, high, low, open)]'''
    rng, last, out = random.Random(seed), 100.0, []
    for time in range(CANDLES):
        walk = [last]
        for _ in range(4):
            walk.append(walk[-1] * math.exp(rng.gauss(RISE / 4, SIZE / 2)))
        out.append((time, walk[-1], max(walk), min(walk), walk[0]))
        last = walk[-1]
    return out


def breakout(price, high, low):
    return [(day, 1) for day in range(20, len(price)) if price[day] > max(high[day - 20:day])]


def above():
    '''Is the rule right more often than in 97.5% of the coin-flip markets?'''
    _, right, wrong = your_rule.count(0)
    luck = sorted(r / (r + w) for _, r, w in map(your_rule.count, range(1, COINS + 1)) if r + w)
    return right / (right + wrong) > luck[round(0.975 * (len(luck) - 1))]


def one(seed):
    your_rule.rule = breakout
    your_rule.prepare({'made up': chart(seed)})
    keeps = above()
    base, days = your_rule.MARKET
    plain = [(sides, moves, [[-m for m in moves[i]] for i in (0, 2, 1, 3)], place) for sides, moves, _, place in base]
    your_rule.MARKET = plain, days
    return keeps, above()


if __name__ == '__main__':
    with Pool(os.cpu_count() or 1) as pool:
        keeps, plain = map(sum, zip(*pool.map(one, range(CHARTS), 2)))
    print('%d made-up charts that only rise steadily and by luck. Buying breakouts was above the range of luck' % CHARTS)
    print('  in %d of them, compared with coins that keep the trend' % keeps)
    print('  in %d of them, compared with coins that do not' % plain)
