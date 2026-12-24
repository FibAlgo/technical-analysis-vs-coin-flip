'''Tries your_rule.py on made-up rates. The first check only fits the RSI example that comes with it.'''
import math
import pathlib
import random
import sys
from itertools import accumulate

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import indicator_count
import your_rule


def tomorrow(price):
    '''A rule that already knows the next day'''
    return [(day, 1 if price[day + 1] > price[day] else -1) for day in range(len(price) - 1)]


def middle(price):
    '''A rule that finds a low with the ten days after it'''
    return [(day, 1) for day in range(10, len(price) - 10) if price[day] == min(price[day - 10:day + 11])]


for seed in range(6):
    rng = random.Random(seed)
    price = [round(1e8 * math.exp(p)) for p in accumulate(rng.gauss(0, 0.006) for _ in range(1500))]
    ours = sorted(s for s in your_rule.rule(price) if s[0] >= indicator_count.WARM)
    assert ours == sorted((day, side) for which, day, side in indicator_count.signals(price)[0] if which == 3), 'RSI differs from indicator_count.py'
    assert not your_rule.peeks(your_rule.rule, price), 'an honest rule was called a peeking one'
    assert your_rule.peeks(tomorrow, price) and your_rule.peeks(middle, price), 'a peeking rule was not noticed'

your_rule.prepare({'MADEUP': [('%05d' % i, 1 + i / 1000) for i in range(400)]})
your_rule.rule = lambda price: [(day, 1) for day in range(300, 390)]
assert your_rule.count(0) == (90, 80, 0), 'in a market that only rises, up is always right'
seen, right, wrong = your_rule.count(1)
assert seen == 90 and right and wrong, 'a coin must turn some of the days around'
print('All checks passed')
