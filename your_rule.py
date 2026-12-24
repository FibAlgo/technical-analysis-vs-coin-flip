'''Does your own trading rule call the direction better than a coin?

Write it in rule() below and run this file. It follows the rule in the real market, and then in 1,000 markets in which a coin
decides the direction of every move.

    python your_rule.py                  daily rates of nine currencies since 1974, from the Federal Reserve
    python your_rule.py chart.csv        your own candles, exported from TradingView or MetaTrader 5
    python your_rule.py a.csv b.csv      several charts, counted together
    python your_rule.py chart.csv 200    fewer coin-flip markets: quicker, but the range is rougher

It takes a few minutes. Nothing to install, Python 3.8 or later. Your file is only read on your computer.
The example is the RSI rule of indicator_count.py, with the same coins, so both print the same numbers for it.
The rates are downloaded once and kept in rates.json. Delete that file to load them again.
'''
import json
import math
import os
import random
import sys
from datetime import timedelta
from inspect import signature
from itertools import accumulate
from multiprocessing import Pool

from indicator_count import WARM, fed
from read_candles import read_candles

AHEAD = 20           # days or candles from the signal to the one on which it is judged
LAST = '2026-12-18'  # last day of the Fed's rates to use
MARKET = None        # what every process needs to make a market


def rule(price):
    '''price holds the closes of one market, oldest first. Return (day, side) pairs: side 1 says up, -1 down.

    With a file of candles, a day is one candle. A signal may use the prices up to its own day, price[:day + 1], and nothing
    later. The first 250 days only warm up. The prices are whole numbers (the price times 100,000,000), so that equal prices
    stay equal.

    Does your rule need highs and lows? Write def rule(price, high, low) or def rule(price, high, low, opened) and give it a file:
    the Fed publishes only one rate a day.
    '''
    moves = [b - a for a, b in zip(price, price[1:])]
    up, down = sum(max(m, 0) for m in moves[:14]) / 14, sum(max(-m, 0) for m in moves[:14]) / 14
    rsi = [50.0] * 15
    for m in moves[14:]:
        up, down = (13 * up + max(m, 0)) / 14, (13 * down + max(-m, 0)) / 14
        rsi.append(100 * up / (up + down) if up + down else 50.0)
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


def load_files(paths):
    '''{path: [(time, close, high, low, open)]}, and a line about each file'''
    out = {}
    for path in paths:
        candles, bad = read_candles(path)
        first, last = candles[0][4], candles[-1][4]
        print('%s: %s candles from %s to %s%s. The price %s %.1f%%.' % (
            os.path.basename(path), format(len(candles), ','), candles[0][0].date(), candles[-1][0].date(),
            ', %d unreadable rows left out' % bad if bad else '', 'rose' if last >= first else 'fell', abs(100 * last / first - 100)))
        if heikin_ashi(candles):
            print('CAREFUL: these look like Heikin Ashi candles. Their prices are averages that nobody traded at. Export normal candles.')
        gaps = sorted(b[0] - a[0] for a, b in zip(candles, candles[1:]))
        if len(paths) > 1 and gaps[len(gaps) // 2] >= timedelta(hours=23):  # exchanges stamp the same day with different hours
            candles = [((c[0] + timedelta(hours=3)).replace(hour=0, minute=0, second=0, microsecond=0), *c[1:]) for c in candles]
        out[path] = [(t, c, h, l, o) for t, o, h, l, c in candles]
    return out


def heikin_ashi(candles):
    '''Does nearly every candle open in the middle of the body before it?'''
    size = sum(h - l for _, _, h, l, _ in candles) / len(candles)
    middle = sum(abs(b[1] - (a[1] + a[4]) / 2) <= 0.02 * size for a, b in zip(candles, candles[1:]))
    return middle > 0.95 * (len(candles) - 1)


def prepare(rates):
    '''For every market: its prices (closes, then highs, lows and opens if there are any), how far each of them is from the
    close before, the same after the coin has turned the candle around, and its place in the calendar of all markets.

    Your own file keeps its trend: a candle is turned around the average move, not around zero. Otherwise a rule that only
    buys would look clever in every market that has risen.
    '''
    global MARKET
    every = sorted({row[0] for rows in rates.values() for row in rows})
    place, base = {day: i for i, day in enumerate(every)}, []
    for rows in rates.values():
        sides = [list(side) for side in zip(*rows)][1:]
        unit = 10 ** max(8, 6 - math.floor(math.log10(min(sides[0]))))  # more digits for coins that cost a fraction of a cent
        moves = [[round(1e12 * math.log(b / a)) for a, b in zip(sides[0], side[1:])] for side in sides]
        moved = [m for m in moves[0] if m]
        trend = round(sum(moved) / len(moved)) if len(sides) > 1 and moved else 0
        twice = [2 * trend if m else 0 for m in moves[0]]
        mirror = [moves[i] for i in (0, 2, 1, 3)] if len(sides) > 1 else moves  # what was the high becomes the low
        turned = [[t - m for t, m in zip(twice, side)] for side in mirror]
        base.append(([[round(unit * x) for x in side] for side in sides], moves, turned, [place[row[0]] for row in rows[1:]]))
    MARKET = base, len(every)


def needs(rule):
    '''How many lists of prices the rule asks for'''
    return sum(p.default is p.empty for p in signature(rule).parameters.values())


def flipped(sides, moves, turned, coins):
    '''The same market after a coin has decided the direction of every move'''
    path = list(accumulate([0, *(a if c > 0 else b for a, b, c in zip(moves[0], turned[0], coins))]))
    first = sides[0][0]
    out = [[round(first * math.exp(p / 1e12)) for p in path]]
    for side, a, b in zip(sides[1:], moves[1:], turned[1:]):
        out.append(side[:1] + [round(first * math.exp((p + (x if c > 0 else y)) / 1e12)) for p, x, y, c in zip(path, a, b, coins)])
    return out


def count(number):
    '''(signals, right, wrong). Number 0 is the real market. In every other one a coin decides the direction of each day,
    for all markets together, and every move keeps its size.'''
    base, days = MARKET
    coin = random.Random('1/%d' % number).choices((-1, 1), k=days)
    n = needs(rule)
    seen = right = wrong = 0
    for sides, moves, turned, place in base:
        sides = flipped(sides[:n], moves, turned, [coin[i] for i in place]) if number else sides[:n]
        price = sides[0]
        for day, side in rule(*sides):
            if day >= WARM:
                seen += 1
                if day + AHEAD < len(price):
                    move = (price[day + AHEAD] - price[day]) * side
                    right += move > 0
                    wrong += move < 0
    return seen, right, wrong


def peeks(rule, *sides):
    '''Does the rule use later prices? Then it says something else about the past once those are cut off.'''
    signals, size = sorted(rule(*sides)), len(sides[0])
    days = sorted({day for day, _ in signals if WARM <= day < size})
    ends = [day + 1 for day in days[::max(1, len(days) // 30)]] + list(range(WARM + 50, size, max(1, size // 10)))
    return any(sorted(rule(*(side[:end] for side in sides))) != [s for s in signals if s[0] < end] for end in ends)


def main(*words):
    files = [word for word in words if not word.isdigit()]
    wanted = next((int(word) for word in words if word.isdigit()), 1000)
    if needs(rule) > 1 and not files:
        sys.exit('This rule needs highs and lows. Give it your own candles: python your_rule.py chart.csv')
    rates, step = (load_files(files), 'candles') if files else (load(), 'trading days')
    prepare(rates)
    if not files:
        print('Fed H.10, %d currencies, %s daily rates up to %s' % (len(rates), format(sum(map(len, rates.values())), ','), LAST))
    if any(peeks(rule, *sides[:needs(rule)]) for sides, _, _, _ in MARKET[0]):
        print('CAREFUL: this rule uses prices from after the signal, so the numbers below mean nothing.')
    seen, right, wrong = count(0)
    if not right + wrong:
        print('No signals.')
        return
    with Pool(min(4, os.cpu_count() or 1), prepare, (rates,)) as pool:  # more of them need a lot of memory
        luck = pool.map(count, range(1, wanted + 1), 5)
    shares = sorted(100 * r / (r + w) for _, r, w in luck if r + w)
    real, low, high = 100 * right / (right + wrong), shares[round(0.025 * (len(shares) - 1))], shares[round(0.975 * (len(shares) - 1))]
    print('%s signals. %d %s later %.1f%% of them were right.' % (format(seen, ','), AHEAD, step, real))
    print('In 95%% of %s coin-flip markets%s the same rule was right %.1f%% to %.1f%% of the time.' % (
        format(wanted, ','), ' with the same trend' if files else '', low, high))
    if right + wrong < 30:
        print('Only %d could be judged. That is too few to say anything.' % (right + wrong))
    elif low <= real <= high:
        print('Inside that range: this cannot be told apart from luck.')
    else:
        print('%s that range. Luck gets there in about 1 of 40 tries, so check other years and markets before you believe it.' % (
            'Above' if real > high else 'Below'))


if __name__ == '__main__':
    main(*sys.argv[1:])
