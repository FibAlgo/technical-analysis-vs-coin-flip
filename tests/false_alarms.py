'''How often does your_chart.py take luck for a result?

It makes charts in which a steady trend and luck are all there is, and counts how often each row of the table leaves its range. Against 120
coin-flip markets, luck should put a row above its range in about 3 of 100 charts and below it in as many.

    python tests/false_alarms.py            240 charts without a trend
    python tests/false_alarms.py rising     the same with another kind of chart: rising, steep, falling, gaps, waves, ticks, few, steps
'''
import math
import os
import pathlib
import random
import sys
from collections import Counter
from multiprocessing import Pool

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import your_chart
import your_rule

CHARTS, CANDLES, COINS, SIZE = 240, 1500, 120, 0.01  # a usual candle moves 1%
# average rise per candle, smallest price step (prices start at 100, so a usual candle is about 1.5 high), usual gap between a close and the next open
KINDS = {'flat': (0, 0.001, 0), 'rising': (0.0008, 0.001, 0), 'steep': (0.002, 0.001, 0), 'falling': (-0.0008, 0.001, 0), 'gaps': (0.0008, 0.001, 0.003),
         'waves': (0.0008, 0.001, 0), 'ticks': (0.0008, 0.1, 0), 'few': (0.0008, 0.5, 0), 'steps': (0.0008, 1, 0)}
KIND = sys.argv[1] if len(sys.argv) > 1 else 'flat'


def chart(seed):
    '''[(time, close, high, low, open)]'''
    rise, step, gap = KINDS[KIND]
    rng, last, out = random.Random('%s/%d' % (KIND, seed)), 100.0, []
    for time in range(CANDLES):
        size = SIZE * (2 if KIND == 'waves' and time // 150 % 2 else 0.5 if KIND == 'waves' else 1)  # quiet and wild times
        walk = [last * math.exp(rng.gauss(0, gap))]
        for _ in range(6):
            walk.append(walk[-1] * math.exp(rng.gauss(rise / 6, size / math.sqrt(6))))
        c, h, l, o = (step * round(x / step) for x in (walk[-1], max(walk), min(walk), walk[0]))
        out.append((time, c, h, l, o))
        last = c if not gap else walk[-1]
    return out


def one(seed):
    your_rule.prepare({'made up': chart(seed)})
    luck = [your_chart.count(number) for number in range(1, COINS + 1)]
    return [(row[0], row[5]) for row in your_chart.table(your_chart.count(0), luck) if row[5] != 'too few']


if __name__ == '__main__':
    with Pool(os.cpu_count() or 1) as pool:
        found = Counter(pair for rows in pool.imap_unordered(one, range(CHARTS), 2) for pair in rows)
    print('%s: %d charts, %d candles each' % (KIND, CHARTS, CANDLES))
    total = Counter()
    for name, label in your_chart.INDICATORS + your_chart.PATTERNS:
        seen = {verdict: found[name, verdict] for verdict in ('ABOVE', 'BELOW', 'inside')}
        n = sum(seen.values())
        total.update(seen)
        if n:
            print('  %-34s %4d charts   above %4.1f%%   below %4.1f%%' % (label, n, 100 * seen['ABOVE'] / n, 100 * seen['BELOW'] / n))
    n = sum(total.values())
    print('  %-34s %4d         above %4.1f%%   below %4.1f%%' % ('every row', n, 100 * total['ABOVE'] / n, 100 * total['BELOW'] / n))
