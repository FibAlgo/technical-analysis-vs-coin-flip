'''Do RSI, MACD, moving averages and candlestick patterns call the direction on your own chart better than a coin?

    python your_chart.py chart.csv         your candles, exported from TradingView or MetaTrader 5
    python your_chart.py a.csv b.csv       several charts, counted together
    python your_chart.py chart.csv 200     fewer coin-flip markets: quicker, but the ranges are rougher

Nothing to install, Python 3.8 or later. Your file is only read on your computer.
In the browser, without Python: https://fibalgo.github.io/technical-analysis-vs-coin-flip/

It follows the signals on your candles, and then in 1,000 made-up markets. Those have your candles and the trend of your chart, but
a coin decides the direction of every candle. They are the same markets as in your_rule.py, so RSI gets the same numbers there.

  Indicators   The six rules of indicator_count.py: right if price has moved the way of the signal 20 candles later. The first 250
               candles only warm up.
  Patterns     The 15 candlestick patterns of candle_count.py, bullish ones after a fall and bearish ones after a rise: right if
               price has moved the way of the pattern 4 candles after its last one. Your candles have wicks, so four more are counted:
                 hammer            after a fall: the lower wick is at least twice as long as the body, the upper one at most a tenth
                                   of the candle. Says up. Its mirror image after a rise is the shooting star, which says down.
                 inverted hammer   after a fall: the same candle upside down. Says up. Its mirror image after a rise is the hanging
                                   man, which says down.
'''
import os
import sys
from itertools import accumulate
from multiprocessing import Pool

import your_rule
from candle_count import AHEAD as SOON, find
from indicator_count import MAIN as LATER, signals

RULES = 'golden', 'average', 'macd', 'rsi', 'bollinger', 'breakout'  # as signals() numbers them
INDICATORS = [('golden', 'Golden and death cross'), ('average', 'Crossing the 200-candle average'), ('macd', 'MACD crosses its signal line'),
              ('rsi', 'RSI back above 30 or below 70'), ('rsi_up', '  only back above 30'), ('rsi_down', '  only back below 70'),
              ('bollinger', 'Back inside the Bollinger Bands'), ('breakout', '20-candle breakout')]
PATTERNS = [('engulfing', 'Engulfing'), ('harami', 'Harami'), ('piercing', 'Piercing line, dark cloud'), ('star', 'Morning star, evening star'),
            ('soldiers', 'Three soldiers, three crows'), ('three_inside', 'Three inside up or down'), ('three_outside', 'Three outside up or down'),
            ('doji', 'Doji after a fall or a rise'), ('hammer', 'Hammer, shooting star'), ('inverted', 'Inverted hammer, hanging man'),
            ('patterns', 'All these patterns together')]
NONE = 0, 0, 0
PARTS = [('%d candles after the signal' % LATER, INDICATORS), ('%d candles after the pattern' % SOON, PATTERNS)]


def wicks(o, h, l, c):
    '''[(pattern, candle, side)] of the four patterns that need a wick'''
    found, closes = [], [0, *accumulate(c)]
    for i in range(10, len(c)):
        tall, twice = h[i] - l[i], 2 * abs(c[i] - o[i])
        below, above = min(o[i], c[i]) - l[i], h[i] - max(o[i], c[i])
        rose = 10 * c[i - 1] - closes[i] + closes[i - 10]  # the last close is above or below the average of the last 10
        if tall and rose:
            side = -1 if rose > 0 else 1
            if below >= twice and 10 * above <= tall:
                found.append(('hammer' if side > 0 else 'inverted', i, side))
            elif above >= twice and 10 * below <= tall:
                found.append(('inverted' if side > 0 else 'hammer', i, side))
    return found


def events(price, high, low, opened):
    '''[(row, candle, side, candles until it is judged)]'''
    return [(RULES[rule], i, side, LATER) for rule, i, side in signals(price)[0]] + [
        (name, i, side, SOON) for name, i, side in find(opened, price) + wicks(opened, high, low, price)]


def count(number):
    '''{row: (signals, right, wrong)} of one market. Number 0 is the real one.'''
    table = {}
    for sides in your_rule.market(number):
        price = sides[0]
        for name, i, side, ahead in events(*sides):
            for row in (name, 'patterns') if ahead == SOON else (name, 'rsi_up' if side > 0 else 'rsi_down') if name == 'rsi' else (name,):
                cell = table.setdefault(row, [0, 0, 0])
                cell[0] += 1
                if i + ahead < len(price):
                    move = (price[i + ahead] - price[i]) * side
                    cell[1] += move > 0
                    cell[2] += move < 0
    return {row: tuple(cell) for row, cell in table.items()}


def look_ahead(cuts=5):
    '''Does a signal change once later candles are cut off? (signals compared, signals that changed)'''
    compared = changed = 0
    for sides in your_rule.market(0):
        size, whole = len(sides[0]), set(events(*sides))
        for cut in range(1, cuts + 1):
            end = size * cut // (cuts + 1)
            known = {event for event in whole if event[1] < end}
            compared, changed = compared + len(known), changed + len(known ^ set(events(*(side[:end] for side in sides))))
    return compared, changed


def row(name, found, luck):
    '''(name, cases, percent right, low, high, verdict). found is (signals, right, wrong) in the real market, luck has the same for every
    coin-flip market. A case is a signal with a result: price has moved, and the chart goes on long enough.'''
    _, right, wrong = found
    shares = [100 * r / (r + w) for _, r, w in luck if r + w]
    if not right + wrong or not shares:
        return None
    share, (low, high) = 100 * right / (right + wrong), your_rule.spread(shares)
    return name, right + wrong, share, low, high, 'too few' if right + wrong < 30 else 'inside' if low <= share <= high else 'ABOVE' if share > high else 'BELOW'


def table(real, luck):
    rows = [row(name, real.get(name, NONE), [one.get(name, NONE) for one in luck]) for name, _ in INDICATORS + PATTERNS]
    return [x for x in rows if x]


def as_many(rows, luck):
    '''How many of the rows lie outside their range, how many could be judged, and in how many percent of the coin-flip markets at
    least as many lie outside'''
    judged = [x for x in rows if x[5] != 'too few']

    def outside(one):
        cells = [(one.get(name, NONE), low, high) for name, _, _, low, high, _ in judged]
        return sum(not low <= 100 * r / (r + w) <= high for (_, r, w), low, high in cells if r + w)
    here = sum(x[5] != 'inside' for x in judged)
    return here, len(judged), 100 * sum(outside(one) >= here for one in luck) / len(luck)


def report(real, luck, look):
    print('Look-ahead check: the charts were cut off at five points and counted again, %s signals compared, %s.' % (
        format(look[0], ','), '%d CHANGED, so the numbers below mean nothing' % look[1] if look[1] else 'none changed'))
    print('%s coin-flip markets: your candles and the trend of your chart, a coin decides the direction of each candle.%s' % (
        format(len(luck), ','), ' So few of them give a rough range, 1,000 is better.' if len(luck) < 200 else ''))
    rows = table(real, luck)
    found = {x[0]: x for x in rows}
    for title, part in PARTS:
        print('\n%-36s %8s %7s   %s' % (title, 'cases', 'right', 'pure luck'))
        for name, label in part:
            if name in found:
                _, cases, share, low, high, verdict = found[name]
                print('  %-34s %8s %6.1f%%   %4.1f%% to %4.1f%%   %s' % (label, format(cases, ','), share, low, high, verdict))
    here, judged, percent = as_many(rows, luck)
    if not judged:
        print('\nToo few signals to say anything. Try a longer file.')
        return
    print('\n%d of %d rows outside the range of luck. In %.0f%% of the coin-flip markets at least as many are outside.' % (here, judged, percent))
    print('inside: can\'t be told apart from luck. ABOVE or BELOW: luck alone puts a row there about once in 20 times.\n'
          'No spreads, no fees, no advice.')


def main(*words):
    files = [word for word in words if not word.isdigit()]
    wanted = next((int(word) for word in words if word.isdigit()), 1000)
    if not files:
        sys.exit('Give it your own candles: python your_chart.py chart.csv')
    rates = your_rule.load_files(files)
    your_rule.prepare(rates)
    real, look = count(0), look_ahead()
    with Pool(min(4, os.cpu_count() or 1), your_rule.prepare, (rates,)) as pool:
        luck = pool.map(count, range(1, wanted + 1), 5)
    report(real, luck, look)


if __name__ == '__main__':
    main(*sys.argv[1:])
