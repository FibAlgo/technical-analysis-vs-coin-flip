"""Do famous indicator signals beat a coin? Six textbook rules on central bank exchange rates.

The count behind https://fibalgo.com/education/does-technical-analysis-work
It downloads daily rates of nine currencies against the US dollar, follows six rules with their usual settings and
compares the result with markets in which a coin decides the direction of every day.
Runs on Python 3.8 or later with nothing to install. You may use, change and share it.

    python indicator_count.py                 the tables of the article, takes a few minutes
    python indicator_count.py source=ecb      European Central Bank rates since 1999 instead of the Federal Reserve's
    python indicator_count.py full=yes        also 5 and 60 days later, and up and down signals apart
    python indicator_count.py years=yes       also the four trend rules by period and year by year
    python indicator_count.py to=2027-06-30   with newer days; without a date the count stops on 18 December 2026
    python indicator_count.py markets=200     fewer coin-flip markets: quicker, but the ranges are rougher
    python indicator_count.py processes=2     how many run side by side, for a computer with little memory
    python indicator_count.py test            tries the rules on made-up rates and loads nothing

These definitions were written down before the first count (only the split into shorter periods, years=yes, came later):
  Signals   Known with the rate of the day, and measured from that same rate. The first 250 rates only warm up.
              golden cross     the 50-day average crosses the 200-day average: above is up, below is down
              200-day average  the rate crosses its own 200-day average, the same way
              MACD             12, 26, 9: the MACD line crosses its signal line, the same way
              RSI              14 days, Wilder's average: back above 30 is up, back below 70 is down
              Bollinger        20 days, 2 standard deviations: yesterday outside a band, today back inside;
                               from below is up, from above is down
              breakout         above all of the last 20 rates is up, below all of them is down; a new high does not
                               count again if there was one in the 20 days before, and the same for lows
  Right     20 trading days later, about a month, the rate has moved the way the signal says. Up and down together.
  Always in The four trend rules followed every day: long while they say up, short while they say down. The gain in
            percent a year is the average daily gain times 252, without costs and without interest.
  Coin      The daily moves keep their size. For every day a coin decides whether they stay as they were or turn the
            other way, for all currencies together. Then the same rules run again. The range that holds 95% of these
            markets is what luck allows.

With one rate a day there are no highs, lows or volume. Rates: Board of Governors of the Federal Reserve System,
Foreign Exchange Rates, H.10; European Central Bank, euro reference rates. Calculations by FibAlgo.
"""
import csv
import io
import math
import multiprocessing
import operator
import os
import random
import re
import statistics
import sys
import urllib.request
import zipfile
from bisect import bisect_left
from itertools import accumulate, groupby

FED = "https://www.federalreserve.gov/releases/h10/data/FRB_h10_xml.zip"
ECB = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip"
# Code at the Federal Reserve: the pair and the first day we use
FIRST = {"UK": ("GBPUSD", "1974-01-02"), "JA": ("USDJPY", "1974-01-02"), "SZ": ("USDCHF", "1974-01-02"),
         "CA": ("USDCAD", "1974-01-02"), "AL": ("AUDUSD", "1984-01-03"), "NZ": ("NZDUSD", "1985-04-01"),
         "SD": ("USDSEK", "1993-01-04"), "NO": ("USDNOK", "1993-01-04"), "EU": ("EURUSD", "1999-01-04")}
RULES = ("Golden cross", "200-day average", "MACD", "RSI", "Bollinger bands", "20-day breakout")
TREND = (0, 1, 2, 5)
WARM, AHEAD, MAIN = 250, (5, 20, 60), 20
LATER, PERIODS = "1999-01-01", ((None, "all years"), (False, "until 1998"), (True, "since 1999"))
SIDES = ((0, "both"), (1, "up"), (-1, "down"))
SPANS = {None: (0, 9999), False: (0, 1998), True: (1999, 9999)}
DECADES = ((1975, 1979), (1980, 1989), (1990, 1998), (1999, 2009), (2010, 2019), (2020, 2026),
           (1975, 1989), (1990, 2026), (1975, 1998), (1999, 2026))
BASE = None  # what every process needs to make a market: rates, number of days, seed


# --- rates

def fetch(url):
    ask = urllib.request.Request(url, headers={"User-Agent": "indicator_count.py (+https://fibalgo.com)"})
    with urllib.request.urlopen(ask, timeout=180) as answer:
        return zipfile.ZipFile(io.BytesIO(answer.read()))


def fed(to):
    """{pair: [(day, rate)]}"""
    raw, rates = fetch(FED).read("H10_data.xml").decode(), {}
    for block in re.split(r"<(?:\w+:)?Series\b", raw)[1:]:
        name = re.search(r'SERIES_NAME="RXI(?:\$US)?_N\.B\.(\w\w)"', block[:block.index(">")])
        if name and name.group(1) in FIRST:
            pair, first = FIRST[name.group(1)]
            days = [dict(re.findall(r'(\w+)="([^"]*)"', day)) for day in re.findall(r"<(?:\w+:)?Obs\b([^>]*)>", block)]
            rates[pair] = sorted((d["TIME_PERIOD"], float(d["OBS_VALUE"])) for d in days
                                 if d.get("OBS_STATUS") == "A" and first <= d["TIME_PERIOD"] <= to)
    return rates


def ecb(to):
    """The same, from rates against the euro"""
    archive, rates = fetch(ECB), {pair: [] for pair, _ in FIRST.values()}
    with archive.open(archive.namelist()[0]) as stream:
        for row in csv.DictReader(io.TextIOWrapper(stream, "utf-8"), skipinitialspace=True):
            row["EUR"] = "1"
            for pair in rates:
                base, quote = row[pair[:3]], row[pair[3:]]
                if row["Date"] <= to and base not in ("", "N/A") and quote not in ("", "N/A"):
                    rates[pair].append((row["Date"], float(quote) / float(base)))
    return {pair: sorted(days) for pair, days in rates.items()}


# --- the six rules

def signals(price):
    """([(rule, day, side)], {trend rule: its side on every day}). Rates are whole numbers, so a tie stays a tie"""
    n, events, held = len(price), [], {}
    total, square = [0, *accumulate(price)], [0, *accumulate([x * x for x in price])]

    # How far the first line is above the second one, times 200 where both are averages
    fast = slow = price[0]
    line, macd = 0.0, []
    for x in price:
        fast += (x - fast) * 2 / 13
        slow += (x - slow) * 2 / 27
        line += (fast - slow - line) * 2 / 10
        macd.append(fast - slow - line)
    gaps = {0: [0] * 199 + [4 * (c - b) - (c - a) for a, b, c in zip(total, total[150:], total[200:])],
            1: [0] * 199 + [200 * x - (c - a) for x, a, c in zip(price[199:], total, total[200:])],
            2: macd}
    for rule, gap in gaps.items():
        for i, (before, now) in enumerate(zip(gap[WARM - 1:], gap[WARM:]), WARM):
            if now > 0 >= before:
                events.append((rule, i, 1))
            elif now < 0 <= before:
                events.append((rule, i, -1))
        side, sides = 0, []
        for g in gap:
            if g:
                side = 1 if g > 0 else -1
            sides.append(side)
        held[rule] = sides

    change = [b - a for a, b in zip(price, price[1:])]
    up, down = sum(m for m in change[:14] if m > 0) / 14, -sum(m for m in change[:14] if m < 0) / 14
    over30, under70 = 7 * up > 3 * down, 3 * up < 7 * down
    for i, m in enumerate(change[14:], 15):
        up, down = (13 * up + (m if m > 0 else 0)) / 14, (13 * down - (m if m < 0 else 0)) / 14
        was_over30, was_under70, over30, under70 = over30, under70, 7 * up > 3 * down, 3 * up < 7 * down
        if i >= WARM:
            if over30 and not was_over30:
                events.append((3, i, 1))
            if under70 and not was_under70:
                events.append((3, i, -1))

    outside = 0
    for i in range(WARM - 1, n):
        s = total[i + 1] - total[i - 19]
        far, was = 20 * price[i] - s, outside
        outside = 0 if far * far <= 4 * (20 * (square[i + 1] - square[i - 19]) - s * s) else 1 if far > 0 else -1
        if i >= WARM and was and not outside:
            events.append((4, i, -was))

    last, side, sides = {1: -99, -1: -99}, 0, [0] * 20
    for i in range(20, n):
        window, x = price[i - 20:i], price[i]
        new = 1 if x > max(window) else -1 if x < min(window) else 0
        if new:
            if i >= WARM and i - last[new] > 20:
                events.append((5, i, new))
            last[new], side = i, new
        sides.append(side)
    held[5] = sides
    return events, held


# --- one market, real or made with coins

def tally(market):
    """What the rules did in all currencies: {what: value}"""
    sums = {}
    for price, logs, cut, years in market:
        n = len(price)
        events, held = signals(price)
        for rule, i, side in events:
            for ahead in AHEAD:
                cell = sums.setdefault((rule, side, i >= cut, ahead), [0, 0, 0, 0, 0.0])
                cell[0] += 1
                if i + ahead < n:
                    move = (price[i + ahead] - price[i]) * side
                    cell[1] += move > 0
                    cell[2] += move < 0
                    cell[3] += 1
                    cell[4] += (logs[i + ahead] - logs[i]) * side
        day = [b - a for a, b in zip(logs, logs[1:])]
        for rule, side in held.items():
            for year, first, end in years:
                cell = sums.setdefault((rule, year), [0, 0, 0.0])
                cell[0] += end - first
                cell[1] += sum(map(operator.ne, side[first - 1:end - 1], side[first:end]))
                cell[2] += sum(map(operator.mul, side[first:end], day[first:end]))
    out, every = {}, sorted({key[1] for key in sums if len(key) == 2})
    for late, _ in PERIODS:
        parts = (False, True) if late is None else (late,)
        for rule in range(len(RULES)):
            for ahead in AHEAD:
                for side, _ in SIDES:
                    cells = [sums.get((rule, s, part, ahead)) for s in ((1, -1) if side == 0 else (side,)) for part in parts]
                    cells = [cell for cell in cells if cell]
                    if cells:
                        seen, right, wrong, cases, move = map(sum, zip(*cells))
                        key = rule, late, ahead, side
                        out["seen", key], out["cases", key] = seen, right + wrong
                        out["right", key] = 100 * right / (right + wrong) if right + wrong else None
                        out["move", key] = 100 * move / cases if cases else None

    def yearly(rule, first, last):
        """[percent a year, switches a year] of a trend rule, from the first to the last year"""
        cells = [sums[rule, year] for year in every if first <= year <= last]
        days, switches, gain = map(sum, zip(*cells)) if cells else (0, 0, 0)
        return [25200 * gain / days, 252 * switches / days] if days else [None, None]
    for late, span in SPANS.items():
        for rule in TREND:
            out["year", (rule, late)], out["switches", (rule, late)] = yearly(rule, *span)
    for span in DECADES:
        four = [yearly(rule, *span)[0] for rule in TREND]
        out.update(((("year", (rule, span)), gain) for rule, gain in zip(TREND, four)))
        out["mean", span] = None if None in four else sum(four) / 4
    total = 0
    for year in every:
        out["mean", year] = sum(yearly(rule, year, year)[0] for rule in TREND) / 4
        total += out["mean", year]
        out["total", year] = total
    return out


def prepare(rates, seed):
    global BASE
    every = sorted({day for days in rates.values() for day, _ in days})
    place, base = {day: i for i, day in enumerate(every)}, []
    for days in rates.values():
        price = [round(1e8 * rate) for _, rate in days]
        moves = [round(1e12 * math.log(b / a)) for (_, a), (_, b) in zip(days, days[1:])]
        years = [(int(year), *(lambda i: (i[0], i[-1] + 1))(list(group)))
                 for year, group in groupby(range(WARM, len(days) - 1), lambda i: days[i][0][:4])]
        base.append((price, moves, [place[day] for day, _ in days[1:]], bisect_left(days, (LATER,)), years))
    BASE = base, len(every), seed


def market(number):
    """Number 0 is the real one. In every other one a coin decides the direction of each day"""
    base, days, seed = BASE
    out = []
    if number:
        coin = random.Random("%s/%d" % (seed, number)).choices((-1, 1), k=days)
    for price, moves, place, cut, years in base:
        if number:
            path = [0, *accumulate([m * coin[j] for m, j in zip(moves, place)])]
            price = [round(price[0] * math.exp(p / 1e12)) for p in path]
        else:
            path = [0, *accumulate(moves)]
        out.append((price, [p / 1e12 for p in path], cut, years))
    return tally(out)


# --- report

def report(q):
    rates = (ecb if q["source"] == "ecb" else fed)(q["to"])
    wanted, seed = int(q["markets"]), q["seed"]
    prepare(rates, seed)
    real, luck = market(0), []
    with multiprocessing.Pool(int(q["processes"]), prepare, (rates, seed)) as pool:
        for n, one in enumerate(pool.imap(market, range(1, wanted + 1), 5), 1):
            luck.append(one)
            if sys.stderr.isatty():
                print("\r%d of %d coin-flip markets" % (n, wanted), end="", file=sys.stderr)
    if sys.stderr.isatty():
        print("\r" + " " * 40 + "\r", end="", file=sys.stderr)

    def chance(what, key):
        """(average, low, high) of the coin-flip markets"""
        found = sorted(one[what, key] for one in luck if one.get((what, key)) is not None)
        return sum(found) / len(found), found[round(0.025 * (len(found) - 1))], found[round(0.975 * (len(found) - 1))]

    def cell(what, key, form):
        if real.get((what, key)) is None:
            return " " * 34
        mean, low, high = chance(what, key)
        mark = "+" if real[what, key] > high else "-" if real[what, key] < low else " "
        return ("%7" + form + "%s  coin %6" + form + " (%" + form + " to %" + form + ")") % (real[what, key], mark, mean, low, high)

    first, last = min(d[0][0] for d in rates.values()), max(d[-1][0] for d in rates.values())
    print("%s, %d currencies, %s days from %s to %s, %s coin-flip markets. + or - marks a result outside the coin-flip range.\n" % (
        "ECB" if q["source"] == "ecb" else "Fed H.10", len(rates), format(sum(map(len, rates.values())), ","), first, last, format(wanted, ",")))
    spans = [(late, name) for late, name in PERIODS if q["source"] == "fed" or late is None]
    for ahead in AHEAD if q["full"] == "yes" else (MAIN,):
        for late, name in spans:
            print("%d trading days after the signal, %s" % (ahead, name))
            for rule, title in enumerate(RULES):
                for side, word in SIDES if q["full"] == "yes" else SIDES[:1]:
                    key = rule, late, ahead, side
                    print("  %-16s%-5s%7s signals  right %s   average move %s" % (
                        title, word, format(real.get(("seen", key), 0), ","), cell("right", key, ".1f"), cell("move", key, ".2f")))
            print()
    for late, name in spans:
        print("Always in the market, %% a year before costs, %s" % name)
        for rule in TREND:
            print("  %-21s%s   %5.1f switches a year" % (RULES[rule], cell("year", (rule, late), ".2f"), real["switches", (rule, late)]))
        print()
    if q["years"] == "yes":
        print("The average of the four trend rules, % a year before costs, by period (chosen after the first count)")
        for span in DECADES:
            if real["mean", span] is not None:
                print("  %d to %d %s   %s" % (*span, cell("mean", span, ".2f"), "  ".join("%s %.2f" % (RULES[r], real["year", (r, span)]) for r in TREND)))
        print("\nThe same year by year, and added up since the start")
        years_all = sorted(key for what, key in real if what == "total")
        for year in years_all:
            print("  %d %6.2f   added up %s" % (year, real["mean", year], cell("total", year, ".1f")))
        if ("total", 1989) in real and years_all[-1] > 1989:
            last_y = years_all[-1]
            best89 = max(one["total", 1989] for one in luck)
            after89 = real["total", last_y] - real["total", 1989]
            beat = sum(one["total", last_y] - one["total", 1989] >= after89 for one in luck)
            print("  Best coin-flip market by 1989: %.1f%%. From 1990 to %d: real %.1f%%, matched or beaten by %d of %d coin-flip markets." % (best89, last_y, after89, beat, wanted))
        print()
    ranges = {rule: chance("right", (rule, None, MAIN, 0)) for rule in range(len(RULES))}
    outside = [sum(not ranges[rule][1] <= one["right", (rule, None, MAIN, 0)] <= ranges[rule][2] for rule in ranges) for one in [real, *luck]]
    print("%d of %d signals outside the coin-flip range after %d days. Luck puts at least one there in %.0f%% of the coin-flip markets." % (
        outside[0], len(RULES), MAIN, 100 * sum(n > 0 for n in outside[1:]) / wanted))


# --- the same rules, computed slowly and straight from the words

def slowly(price):
    n, found = len(price), set()
    average = lambda i, k: sum(price[i - k + 1:i + 1]) / k

    def smooth(values, k):
        out = [values[0]]
        for x in values[1:]:
            out.append(out[-1] * (k - 1) / (k + 1) + x * 2 / (k + 1))
        return out
    macd = [a - b for a, b in zip(smooth(price, 12), smooth(price, 26))]
    trigger, rsi, new = smooth(macd, 9), [50.0] * n, [0] * n
    up, down = ([max(s * (b - a), 0) for a, b in zip(price, price[1:])] for s in (1, -1))
    u, d = sum(up[:14]) / 14, sum(down[:14]) / 14
    for i in range(15, n):
        u, d = (13 * u + up[i - 1]) / 14, (13 * d + down[i - 1]) / 14
        rsi[i] = 100 * u / (u + d)
    for i in range(20, n):
        new[i] = (price[i] > max(price[i - 20:i])) - (price[i] < min(price[i - 20:i]))
    band = lambda i, k: average(i, 20) + 2 * k * statistics.pstdev(price[i - 19:i + 1])
    for i in range(WARM, n):
        for rule, a, b in ((0, lambda j: average(j, 50), lambda j: average(j, 200)), (1, lambda j: price[j], lambda j: average(j, 200)),
                           (2, lambda j: macd[j], lambda j: trigger[j])):
            if a(i) > b(i) and a(i - 1) <= b(i - 1):
                found.add((rule, i, 1))
            if a(i) < b(i) and a(i - 1) >= b(i - 1):
                found.add((rule, i, -1))
        if rsi[i] > 30 >= rsi[i - 1]:
            found.add((3, i, 1))
        if rsi[i] < 70 <= rsi[i - 1]:
            found.add((3, i, -1))
        for side in (1, -1):
            if (band(i - 1, -side) - price[i - 1]) * side > 0 and band(i, -1) <= price[i] <= band(i, 1):
                found.add((4, i, side))
            if new[i] == side and side not in new[i - 20:i]:
                found.add((5, i, side))
    return found


def test():
    for seed in range(8):
        rng = random.Random(seed)
        path = accumulate([rng.gauss(0, 0.006) for _ in range(1200)])
        price = [round(1e8 * math.exp(p)) for p in path]
        if set(signals(price)[0]) != slowly(price):
            return "The quick and the slow count differ in market %d" % seed
    logs = [0.0, *accumulate([0.001] * 400)]
    out = tally([([round(1e8 * math.exp(p)) for p in logs], logs, 300, [(1998, 250, 300), (1999, 300, 400)])])
    if any(abs(out["year", (0, late)] - 25.2) > 1e-6 for late in SPANS) or out["switches", (0, None)] or abs(out["total", 1999] - 50.4) > 1e-6:
        return "A market that rises 0.1% a day must earn 25.2% a year"
    return ""


def main(args):
    if args == ["test"]:
        problem = test()
        print(problem or "All checks passed")
        return 1 if problem else 0
    q = {"source": "fed", "to": "2026-12-18", "markets": "1000", "seed": "1", "full": "no", "years": "no", "processes": str(min(8, os.cpu_count() or 1))}
    for arg in args:
        key, _, value = arg.partition("=")
        if key not in q or not value:
            print("Unknown: %s\n\n%s" % (arg, __doc__))
            return 2
        q[key] = value
    report(q)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
