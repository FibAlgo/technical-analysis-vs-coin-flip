'''Does your own trading rule call the direction better than a coin?

Write it in rule() below and run this file. It follows the rule in the real market, and then in 1,000 markets in which a coin
decides the direction of every move.

    python your_rule.py                  daily rates of nine currencies since 1974, from the Federal Reserve
    python your_rule.py chart.csv        your own candles, exported from TradingView or MetaTrader 5
    python your_rule.py a.csv b.csv      several charts, counted together
    python your_rule.py chart.csv 200    fewer coin-flip markets: quicker, but the range is rougher

It takes a few minutes. Nothing to install, Python 3.8 or later. Your file is only read on your computer.
The same in the browser, without Python: https://fibalgo.github.io/technical-analysis-vs-coin-flip/
The example is the RSI rule of indicator_count.py, with the same coins, so both print the same numbers for it.
The rates are downloaded once and kept in rates.json. Delete that file to load them again.
'''
import json
import math
import os
import random
import sys
import time
from datetime import timedelta
from inspect import signature
from itertools import accumulate
from multiprocessing import Pool

from indicator_count import WARM, fed
from read_candles import read_candles

AHEAD = 20           # days or candles from the signal to the one on which it is judged
LAST = '2026-12-18'  # last day of the Fed's rates to use
MARKET = None        # what every process needs to make a market
LISTS = {'price': 0, 'close': 0, 'high': 1, 'low': 2, 'opened': 3, 'open': 3}  # what a rule can ask for


def rule(price):
    '''price holds the closes of one market, oldest first. Return (day, side) pairs: side 1 says up, -1 down.

    With a file of candles, a day is one candle. A signal may use the prices up to its own day, price[:day + 1], and nothing
    later. The first 250 days only warm up. The prices are whole numbers (the price times 100,000,000), so that equal prices
    stay equal.

    Does your rule need highs and lows? Write def rule(price, high, low) or def rule(price, high, low, opened) and give it a file:
    the Fed publishes only one rate a day. The lists come by name, so ask for the ones you need.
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
        if split(candles):
            print('CAREFUL: on %s the price %s %.0f%% within one candle. If that is a stock split, export prices that are adjusted for it.' % (
                split(candles)[0], 'rose' if split(candles)[1] > 0 else 'fell', abs(split(candles)[1])))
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


def usual(moves):
    '''Without those of more than 20 times the usual size'''
    size = sorted(map(abs, moves))[len(moves) // 2] if moves else 0
    return [m for m in moves if abs(m) <= 20 * size]


def split(candles):
    '''(day, percent) of the first jump that looks like a stock split'''
    moves = [math.log(b[4] / a[4]) for a, b in zip(candles, candles[1:])]
    limit = max([abs(m) for m in usual([m for m in moves if m])] + [math.log(1.4)])
    return next(((b[0].date(), 100 * math.exp(m) - 100) for b, m in zip(candles[1:], moves) if abs(m) > limit), None)


def price_step(sides):
    '''The smallest difference between two prices of a file'''
    prices = sorted({price for side in sides for price in side})
    return min((b - a for a, b in zip(prices, prices[1:])), default=0)


def prepare(rates):
    '''For every market: its prices (closes, then highs, lows and opens if there are any), how far each of them is from the
    close before, the same after the coin has turned the candle around, its place in the calendar of all markets, and the price step.

    Your own file keeps its trend: a move is turned around the average move, not around zero. Otherwise a rule that only
    buys would look clever in every market that has risen. Jumps are left out of the average: a stock split is no trend.
    '''
    global MARKET
    every = sorted({row[0] for rows in rates.values() for row in rows})
    place, base = {day: i for i, day in enumerate(every)}, []
    for rows in rates.values():
        sides = [list(side) for side in zip(*rows)][1:]
        unit = 10 ** max(8, 6 - math.floor(math.log10(min(sides[0]))))  # more digits for coins that cost a fraction of a cent
        moves = [[round(1e12 * math.log(b / a)) for a, b in zip(sides[0], side[1:])] for side in sides]
        moved = usual([m for m in moves[0] if m])
        trend = round(sum(moved) / len(moved)) if len(sides) > 1 and moved else 0
        turned = [[2 * trend - m if m else 0 for m in moves[0]]]
        if len(sides) > 1:  # the upper wick becomes the lower one, and a candle that opened at the last close still does
            candles = list(zip(turned[0], *moves))
            turned.append([max(new, -o) + min(c, o) - l for new, c, h, l, o in candles])
            turned.append([min(new, -o) + max(c, o) - h for new, c, h, l, o in candles])
            turned.append([-o for o in moves[3]])
        step = round(unit * price_step(sides)) if len(sides) > 1 else 1
        base.append(([[round(unit * x) for x in side] for side in sides], moves, turned, [place[row[0]] for row in rows[1:]], step or 1))
    MARKET = base, len(every)


def wants(rule):
    '''The places of the lists that the rule asks for by name'''
    names = [name for name, p in signature(rule).parameters.items() if p.default is p.empty]
    if not names or any(name not in LISTS for name in names):
        raise ValueError('rule() gets its prices by name. It can ask for price, high, low and opened. Here it asks for: %s' % (', '.join(names) or 'nothing'))
    return [LISTS[name] for name in names]


def follow(rule, sides):
    '''The signals of the rule on these prices'''
    return rule(*(sides[place] for place in wants(rule)))


def flipped(sides, moves, turned, coins, step=1):
    '''The same market after a coin has decided the direction of every move. Its prices keep to the price step of the file, so that they
    are equal as often as the real ones.'''
    path = list(accumulate([0, *(a if c > 0 else b for a, b, c in zip(moves[0], turned[0], coins))]))
    first = sides[0][0]
    out = [[step * round(first * math.exp(p / 1e12) / step) for p in path]]
    for side, a, b in zip(sides[1:], moves[1:], turned[1:]):
        out.append(side[:1] + [step * round(first * math.exp((p + (x if c > 0 else y)) / 1e12) / step) for p, x, y, c in zip(path, a, b, coins)])
    return out


def market(number, lists=4):
    '''The prices of every chart: closes, and as many of highs, lows and opens as are wanted. Number 0 is the real market. In every
    other one a coin decides the direction of each day, for all charts together, and every move keeps its size.'''
    base, days = MARKET
    coin = random.Random('1/%d' % number).choices((-1, 1), k=days)
    for sides, moves, turned, place, step in base:
        yield flipped(sides[:lists], moves, turned, [coin[i] for i in place], step) if number else [list(side) for side in sides[:lists]]


def count(number):
    '''(signals, right, wrong) of the rule in this market'''
    seen = right = wrong = 0
    for sides in market(number, max(wants(rule)) + 1):
        price = list(sides[0])
        for day, side in follow(rule, sides):
            if day >= WARM:
                seen += 1
                if day + AHEAD < len(price):
                    move = (price[day + AHEAD] - price[day]) * side
                    right += move > 0
                    wrong += move < 0
    return seen, right, wrong


def peeks(rule, *sides, seconds=15):
    '''Does the rule use later prices? Then it says something else about the past once those are cut off. This cuts them off at some of its
    signals and at 300 other places, or as many as it gets to in this time.'''
    began, signals, size = time.time(), sorted(follow(rule, sides)), len(sides[0])
    days = sorted({day for day, _ in signals if WARM <= day < size})
    ends = [day + 1 for day in days[::max(1, len(days) // 30)]]
    ends += [WARM + 1 + (size - WARM - 1) * (89 * i % 300) // 300 for i in range(300)]  # not in order: a slow rule is tried everywhere too
    for end in ends:
        if sorted(follow(rule, [side[:end] for side in sides])) != [s for s in signals if s[0] < end]:
            return True
        if time.time() - began > seconds:
            break
    return False


def looks_ahead(seconds=20):
    return any(peeks(rule, *sides, seconds=seconds / len(MARKET[0])) for sides in market(0, max(wants(rule)) + 1))


def spread(shares):
    '''Where the middle 95% of them lie'''
    shares = sorted(shares)
    return shares[round(0.025 * (len(shares) - 1))], shares[round(0.975 * (len(shares) - 1))]


def report(peeking, found, luck, own):
    '''Says what the rule did in the real market and in the coin-flip markets.'''
    if peeking:
        print('CAREFUL: this rule uses prices from after the signal, so the numbers below mean nothing.')
    seen, right, wrong = found
    shares = [100 * r / (r + w) for _, r, w in luck if r + w]
    if not right + wrong or not shares:
        print('No signals.')
        return
    real, (low, high) = 100 * right / (right + wrong), spread(shares)
    judged = ', %s of them with a result' % format(right + wrong, ',') if own and right + wrong < seen else ''  # price has moved, and the chart is long enough
    print('%s signals%s. %d %s later %.1f%% of them were right.' % (format(seen, ','), judged, AHEAD, 'candles' if own else 'trading days', real))
    print('In 95%% of %s coin-flip markets%s the same rule was right %.1f%% to %.1f%% of the time.' % (
        format(len(luck), ','), ' with the same trend' if own else '', low, high))
    if right + wrong < 30:
        print('Only %d could be judged. That is too few to say anything.' % (right + wrong))
    elif low <= real <= high:
        print('Inside that range: this cannot be told apart from luck.')
    else:
        print('%s that range. Luck gets there in about 1 of 40 tries, so check other years and markets before you believe it.' % (
            'Above' if real > high else 'Below'))


def main(*words):
    files = [word for word in words if not word.isdigit()]
    wanted = next((int(word) for word in words if word.isdigit()), 1000)
    if max(wants(rule)) and not files:
        sys.exit('This rule needs highs and lows. Give it your own candles: python your_rule.py chart.csv')
    rates = load_files(files) if files else load()
    prepare(rates)
    if not files:
        print('Fed H.10, %d currencies, %s daily rates up to %s' % (len(rates), format(sum(map(len, rates.values())), ','), LAST))
    peeking, found, luck = looks_ahead(), count(0), []
    if found[1] + found[2]:
        with Pool(min(4, os.cpu_count() or 1), prepare, (rates,)) as pool:  # more of them need a lot of memory
            luck = pool.map(count, range(1, wanted + 1), 5)
    report(peeking, found, luck, bool(files))


if __name__ == '__main__':
    main(*sys.argv[1:])
