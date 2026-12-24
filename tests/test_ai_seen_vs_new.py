'''Tries ai_seen_vs_new.py on made-up rates. Above all: does the model stay away from the future?'''
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import numpy as np
import ai_seen_vs_new as ai

rng = np.random.default_rng(1)
p = np.cumsum(rng.normal(0, 0.006, 1500))

# What the model sees on a day must not change when later days are added
whole = ai.looks(p)
for end in (100, 700, 1499):
    assert np.allclose(whole[:end], ai.looks(p[:end]), equal_nan=True), 'a day changed when later days were added'

# RSI, step by step
up = down = 0.0
slow = [0.0]
for m in np.diff(p):
    up, down = up + (max(m, 0) - up) / 14, down + (max(-m, 0) - down) / 14
    slow.append(100 * up / (up + down))
assert np.allclose(ai.rsi(p, 14), slow), 'RSI differs from the slow count'

# On a new day only earlier days with a known outcome may answer: compared with a plain search through all of them
X = rng.normal(size=(900, 4))
for days_ahead in (1, 4, 10):
    quick = ai.past(X, 100, 900, days_ahead, 8)
    for i in range(100, 900):
        far = ((X[:i - days_ahead + 1] - X[i]) ** 2).sum(1)
        assert list(quick[i - 100]) == list(np.argsort(far)[:8]), 'wrong neighbours on day %d' % i

assert list(ai.vote(np.array([[1.0, -1.0], [-1.0, 1.0], [1.0, 1.0]]))) == [1, -1, 1], 'a tie goes to the nearest day'

# Nothing can be learned from random days, yet the model looks good on those it has seen
out = ai.market({name: np.cumsum(rng.normal(0, 0.006, 6000)) for name in 'abc'})
seen, new = (out['8 neighbours, 4 days later, ' + word][0] for word in ('seen', 'new'))
assert 63 < seen < 70 and 47 < new < 53, (seen, new)
print('All checks passed. On random days: %.1f%% right on seen days, %.1f%% on new ones' % (seen, new))
