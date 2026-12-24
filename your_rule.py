'''Does your own trading rule call the direction better than a coin?

Write it in rule() below and run this file. It follows the rule on the Federal Reserve's daily rates of nine currencies
since 1974, and then in 1,000 markets in which a coin decides the direction of every day.

    python your_rule.py        takes a few minutes; nothing to install, Python 3.8 or later
    python your_rule.py 200    fewer coin-flip markets: quicker, but the range is rougher

The example is the RSI rule of indicator_count.py, with the same coins, so both print the same numbers for it.
The rates are downloaded once and kept in rates.json. Delete that file to load them again.
'''
import json
import math
import os
import random
import sys
from itertools import accumulate
from multiprocessing import Pool

from indicator_count import WARM, fed

AHEAD = 20           # trading days from the signal to the day on which it is judged
LAST = '2026-12-18'  # last day to use
MARKET = None        # what every process needs to make a market


def rule(price):
    '''price holds the daily rates of one currency, oldest first. Return (day, side) pairs: side 1 says up, -1 down.

    A signal may use the rates up to its own day, price[:day + 1], and nothing later. The first 250 days only warm up.
    The rates are whole numbers (the rate times 100,000,000), so that equal rates stay equal.
    '''
    moves = [b - a for a, b in zip(price, price[1:])]
    up, down = sum(max(m, 0) for m in moves[:14]) / 14, sum(max(-m, 0) for m in moves[:14]) / 14
    rsi = [50.0] * 15
    for m in moves[14:]:
        up, down = (13 * up + max(m, 0)) / 14, (13 * down + max(-m, 0)) / 14
        rsi.append(100 * up / (up + down))
    back_up = [(day, 1) for day in range(1, len(price)) if rsi[day - 1] <= 30 < rsi[day]]
    back_down = [(day, -1) for day in range(1, len(price)) if rsi[day - 1] >= 70 > rsi[day]]
    return back_up + back_down


# --- nothing to change below

def load():
    '''{pair: [(day, rate)]}'''
    if not os.path.exists('rates.json'):
        rates = fed(LAST)
        with open('rates.json', 'w') as file:
            json.dump(rates, file)
    with open('rates.json') as file:
        return json.load(file)


def prepare(rates):
    global MARKET
    every = sorted({day for days in rates.values() for day, _ in days})
    place, base = {day: i for i, day in enumerate(every)}, []
    for days in rates.values():
        price = [round(1e8 * rate) for _, rate in days]
        moves = [round(1e12 * math.log(b / a)) for (_, a), (_, b) in zip(days, days[1:])]
        base.append((price, moves, [place[day] for day, _ in days[1:]]))
    MARKET = base, len(every)


def count(number):
    '''(signals, right, wrong). Number 0 is the real market. In every other one a coin decides the direction of each day,
    for all currencies together, and every move keeps its size.'''
    base, days = MARKET
    coin = random.Random('1/%d' % number).choices((-1, 1), k=days)
    seen = right = wrong = 0
    for price, moves, place in base:
        if number:
            path = accumulate([0, *(m * coin[i] for m, i in zip(moves, place))])
            price = [round(price[0] * math.exp(p / 1e12)) for p in path]
        for day, side in rule(price):
            if day >= WARM:
                seen += 1
                if day + AHEAD < len(price):
                    move = (price[day + AHEAD] - price[day]) * side
                    right += move > 0
                    wrong += move < 0
    return seen, right, wrong


def peeks(rule, price):
    '''Does the rule use later rates? Then it says something else about the past once those are cut off.'''
    signals = sorted(rule(price))
    days = sorted({day for day, _ in signals if WARM <= day < len(price)})
    ends = [day + 1 for day in days[::max(1, len(days) // 30)]] + list(range(WARM + 50, len(price), max(1, len(price) // 10)))
    return any(sorted(rule(price[:end])) != [s for s in signals if s[0] < end] for end in ends)


def main(wanted=1000):
    rates = load()
    prepare(rates)
    print('Fed H.10, %d currencies, %s daily rates up to %s' % (len(rates), format(sum(map(len, rates.values())), ','), LAST))
    if any(peeks(rule, price) for price, _, _ in MARKET[0]):
        print('CAREFUL: this rule uses rates from after the signal, so the numbers below mean nothing.')
    seen, right, wrong = count(0)
    if not right + wrong:
        print('No signals.')
        return
    with Pool(min(4, os.cpu_count() or 1), prepare, (rates,)) as pool:  # more of them need a lot of memory
        luck = pool.map(count, range(1, wanted + 1), 5)
    shares = sorted(100 * r / (r + w) for _, r, w in luck if r + w)
    real, low, high = 100 * right / (right + wrong), shares[round(0.025 * (len(shares) - 1))], shares[round(0.975 * (len(shares) - 1))]
    print('%s signals. %d trading days later %.1f%% of them were right.' % (format(seen, ','), AHEAD, real))
    print('In 95%% of %s coin-flip markets the same rule was right %.1f%% to %.1f%% of the time.' % (format(wanted, ','), low, high))
    if low <= real <= high:
        print('Inside that range: this cannot be told apart from luck.')
    else:
        print('%s that range. Luck gets there in about 1 of 40 tries, so check other years and markets before you believe it.' % (
            'Above' if real > high else 'Below'))


if __name__ == '__main__':
    main(*map(int, sys.argv[1:2]))
