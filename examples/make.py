"""Writes the two example files. They hold no real prices: two made-up markets that a random number generator moves, mostly together."""
import os
import random
from datetime import datetime, timedelta, timezone
from math import exp

HERE = os.path.dirname(os.path.abspath(__file__))
rnd = random.Random(2026)
times = [t for t in (datetime(2026, 1, 5, tzinfo=timezone.utc) + timedelta(hours=i) for i in range(4200)) if t.weekday() < 5]
price, files = [1.1, 1.3], ([], [])
for i, t in enumerate(times):
    size = 0.0002 * (2 if 7 <= t.hour < 17 else 1)  # busier during the day
    walks = [[p] for p in price]
    for _ in range(12):
        shared = rnd.gauss(0, 1)
        for walk in walks:
            walk.append(walk[-1] * exp(size * (0.85 * shared + 0.53 * rnd.gauss(0, 1))))
    for walk, rows in zip(walks, files):
        rows.append((t, walk[0], max(walk), min(walk), walk[-1]))
    price = [walk[-1] for walk in walks]
with open(os.path.join(HERE, 'random_tradingview.csv'), 'w', newline='\n') as file:
    file.write('time,open,high,low,close,Volume\n')
    for t, o, h, l, c in files[0]:
        file.write('%d,%.5f,%.5f,%.5f,%.5f,%d\n' % (t.timestamp(), o, h, l, c, 1000))
with open(os.path.join(HERE, 'random_mt5.csv'), 'w', newline='\n') as file:
    file.write('<DATE>\t<TIME>\t<OPEN>\t<HIGH>\t<LOW>\t<CLOSE>\t<TICKVOL>\t<VOL>\t<SPREAD>\n')
    for t, o, h, l, c in files[1]:
        file.write('%s\t%.5f\t%.5f\t%.5f\t%.5f\t1000\t0\t2\n' % (t.strftime('%Y.%m.%d\t%H:%M:%S'), o, h, l, c))
