"""How often is a small "AI" right on days it has already seen, and on new ones?

    pip install numpy scipy
    python ai_seen_vs_new.py            the numbers in the guide, with 200 coin-flip markets (slow: about 8 seconds each)
    python ai_seen_vs_new.py 10         the same with 10 coin-flip markets

Data: daily exchange rates of nine currencies against the US dollar, Federal Reserve H.10, 1974 to 18 December 2026.
The program downloads them from FRED (fred.stlouisfed.org) into the folder "fred" the first time.

The model is "nearest neighbours": it finds the 8 past days that look most like today and follows what most of them did
4 days later. It looks at four numbers, all from closing rates: RSI 14, RSI 9, distance from the 20-day average in
standard deviations, and the change over 10 days divided by the volatility.

    seen   the model answers about days that are in its own memory
    new    for each day it may only use earlier days whose outcome was already known; the first 1,000 days only teach it
    coin   the same daily moves, with a coin deciding whether each day rises or falls (one coin a day for all currencies)

FibAlgo, December 2026. Use it, change it and share it. This is a test of a method, not trading advice.
"""
import os
for v in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ[v] = '1'
import csv, sys, urllib.request
from multiprocessing import Pool
import numpy as np
from scipy.signal import lfilter
from scipy.spatial import cKDTree

SERIES = {'GBP': ('DEXUSUK', '1974-01-02'), 'JPY': ('DEXJPUS', '1974-01-02'), 'CHF': ('DEXSZUS', '1974-01-02'),
          'CAD': ('DEXCAUS', '1974-01-02'), 'AUD': ('DEXUSAL', '1984-01-03'), 'NZD': ('DEXUSNZ', '1985-04-01'),
          'SEK': ('DEXSDUS', '1993-01-04'), 'NOK': ('DEXNOUS', '1993-01-04'), 'EUR': ('DEXUSEU', '1999-01-04')}
LAST = '2026-12-18'
WARM, LEARN, RULES = 60, 1000, 1000
SETTINGS = [(8, 4), (25, 4), (8, 1), (8, 10)]      # neighbours, days ahead; the first one is the main question
WEIGHTS = np.random.default_rng(7).standard_normal((4, RULES))


def load(folder='fred'):
    os.makedirs(folder, exist_ok=True)
    out = {}
    for c, (code, start) in SERIES.items():
        path = f'{folder}/{code}.csv'
        if not os.path.exists(path):
            url = f'https://fred.stlouisfed.org/graph/fredgraph.csv?id={code}&cosd=1971-01-04&coed={LAST}'
            with urllib.request.urlopen(url, timeout=60) as r, open(path, 'wb') as f:
                f.write(r.read())
        days, rates = [], []
        with open(path) as f:
            for row in list(csv.reader(f))[1:]:
                if row[0] >= start and row[1] not in ('', '.'):
                    days.append(row[0])
                    rates.append(float(row[1]))
        out[c] = (days, np.array(rates))
    return out


def setup(folder='fred'):
    global LOGS, CAL, PLACE
    data = load(folder)
    LOGS = {c: np.log(v) for c, (_, v) in data.items()}
    CAL = sorted({d for days, _ in data.values() for d in days})
    where = {d: i for i, d in enumerate(CAL)}
    PLACE = {c: np.array([where[d] for d in days]) for c, (days, _) in data.items()}


def rsi(p, n):
    d, a = np.diff(p, prepend=p[0]), 1 / n
    up, down = (lfilter([a], [1, a - 1], x, zi=[(1 - a) * x[0]])[0] for x in (np.maximum(d, 0), np.maximum(-d, 0)))
    return 100 * up / np.maximum(up + down, 1e-15)


def average(x, n):
    c = np.concatenate([[0.0], np.cumsum(x)])
    return np.concatenate([np.full(n - 1, np.nan), (c[n:] - c[:-n]) / n])


def looks(p):
    """The four numbers of each day, from closing rates up to that day"""
    q, r = p - p[0], np.diff(p, prepend=p[0])
    mean = average(q, 20)
    dev = np.sqrt(np.maximum(average(q * q, 20) - mean ** 2, 1e-12))
    vol = np.sqrt(np.maximum(average(r * r, 20), 1e-14))
    back = np.concatenate([np.full(10, np.nan), p[10:] - p[:-10]])
    return np.column_stack([(rsi(p, 14) - 50) / 15, (rsi(p, 9) - 50) / 18, (q - mean) / dev, back / (vol * 10 ** 0.5)])


def vote(y):
    """What most neighbours did, nearest first. A tie is settled by leaving out the farthest one"""
    s = y.sum(1)
    for k in range(y.shape[1] - 1, 0, -1):
        s = np.where(s == 0, y[:, :k].sum(1), s)
    return np.sign(s)


def past(X, first, m, h, k):
    """For each day i from first to m-1: the k most similar days whose outcome was known on day i"""
    out, lo = np.empty((m - first, k), int), first
    while lo < m:
        hi = min(2 * lo, m)
        idx = cKDTree(X[:hi]).query(X[lo:hi], k=4 * k + 16)[1]
        ok = idx <= (np.arange(lo, hi) - h)[:, None]
        out[lo - first:hi - first] = np.take_along_axis(idx, np.argsort(~ok, axis=1, kind='stable')[:, :k], 1)
        for i in np.nonzero(ok.sum(1) < k)[0] + lo:
            out[i - first] = np.argsort(((X[:i - h + 1] - X[i]) ** 2).sum(1), kind='stable')[:k]
        lo = hi
    return out


def right(guess, y):
    return float(np.where((y == 0) | (guess == 0), 0.5, guess == y).sum())


def outcome(q, h):
    d = q[h:] - q[:-h]
    return np.sign(np.where(np.abs(d) < 1e-12, 0, d))


def market(logs):
    """Percent right, all nine currencies together"""
    s = {}
    for p in logs.values():
        X, q = looks(p)[WARM:], p[WARM:]
        for k, h in SETTINGS:
            y = outcome(q, h)
            m, t = len(y), y[LEARN:]
            seen, new = y[cKDTree(X[:m]).query(X[LEARN:m], k=k)[1]], y[past(X[:m], LEARN, m, h, k)]
            for name, hits in ((f'{k} neighbours, {h} days later, seen', right(vote(seen), t)), (f'{k} neighbours, {h} days later, new', right(vote(new), t))):
                s[name] = np.add(s.get(name, (0, 0)), (hits, len(t)))
            if (k, h) == SETTINGS[0]:
                s['1 neighbour, 4 days later, seen'] = np.add(s.get('1 neighbour, 4 days later, seen', (0, 0)), (right(seen[:, 0], t), len(t)))
        # A thousand random rules on the same four numbers: the best one of the first half, and what it did in the second
        y = outcome(q, 4)
        half = len(y) // 2
        win = np.where(y[:, None] == 0, 0.5, np.sign(X[:len(y)] @ WEIGHTS) == y[:, None])
        first, second = win[:half - 4].mean(0), win[half:].mean(0)
        b = first.argmax()
        s['best of 1,000 rules, first half'] = np.add(s.get('best of 1,000 rules, first half', (0, 0)), (first[b] * (half - 4), half - 4))
        s['best of 1,000 rules, second half'] = np.add(s.get('best of 1,000 rules, second half', (0, 0)), (second[b] * (len(y) - half), len(y) - half))
    return {name: (100 * a / n, int(n)) for name, (a, n) in s.items()}


def coin(seed):
    flips = np.random.default_rng(20261224 + seed).choice([1.0, -1.0], size=len(CAL))
    return market({c: np.concatenate([[p[0]], p[0] + np.cumsum(np.diff(p) * flips[PLACE[c][1:]])]) for c, p in LOGS.items()})


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    setup()
    print(f'{sum(map(len, LOGS.values())):,} daily rates, {CAL[0]} to {CAL[-1]}')
    real = market(LOGS)
    with Pool(initializer=setup) as pool:
        coins = pool.map(coin, range(n), chunksize=1) if n else []
    print(f'\n{"":44}{"days":>8}{"real":>9}{"coin":>9}   95% of {n} coin-flip markets')
    for name, (v, days) in real.items():
        c = np.array([x[name][0] for x in coins])
        print(f'{name:44}{days:>8,}{v:>8.2f}%' + (f'{c.mean():>8.2f}%   {np.percentile(c, 2.5):.2f}% to {np.percentile(c, 97.5):.2f}%' if n else ''))
