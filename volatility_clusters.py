"""Do big moves come in groups? Volatility clustering in central bank exchange rates.

Counts what follows a big day in nine currencies against the US dollar and compares it with the same
days in random order. Then it tests which average of the daily moves best places a distance that the
next day passes one time in ten: lengths from 14 to 250 days and a GARCH(1,1) model.
Standard library only, Python 3.8 or later. You may use, change and share it.
Article: https://fibalgo.com/education/volatility-clustering

  python volatility_clusters.py until=2026-12-18
  python volatility_clusters.py until=2026-12-18 shuffles=1000

Options, every one optional:
  source    fed  noon rates in New York since 1974 (default)
            ecb  European Central Bank reference rates since 1999
  since     first day to use, YYYY-MM-DD
  until     last day to use; without it the newest rates count too
  shuffles  number of shuffled markets, default 0 (1000 take a few minutes)
  seed      of the shuffles, default 1
  test      true checks the program on made-up numbers and loads nothing

Words used below:
  move      change from one published rate to the next, as a logarithm; its size ignores the direction
  big day   its move is one of the 25 largest of the last 250, this day included
  big too   a later move is larger than the 25th largest of that same window
  ordinary  the median size of the window

Data: Board of Governors of the Federal Reserve System, H.10 Foreign Exchange Rates; European Central
Bank, euro foreign exchange reference rates. The figures printed here are our own calculations.
"""
import csv
import datetime
import io
import math
import random
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from bisect import bisect_left, bisect_right, insort
from itertools import accumulate

FED = "https://www.federalreserve.gov/releases/h10/data/FRB_h10_xml.zip"
ECB = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip"
# currency: series at the Fed, first day used
SERIES = {"GBP": ("RXI$US_N.B.UK", "1974-01-02"), "JPY": ("RXI_N.B.JA", "1974-01-02"), "CHF": ("RXI_N.B.SZ", "1974-01-02"),
          "CAD": ("RXI_N.B.CA", "1974-01-02"), "AUD": ("RXI$US_N.B.AL", "1984-01-03"), "NZD": ("RXI$US_N.B.NZ", "1985-04-01"),
          "SEK": ("RXI_N.B.SD", "1993-01-04"), "NOK": ("RXI_N.B.NO", "1993-01-04"), "EUR": ("RXI$US_N.B.EU", "1999-01-04")}
WINDOW, BIG, SHORT = 250, 25, 20
LATER = ((1, 1), (2, 20), (21, 60), (61, 120), (121, 250))
GROUPS = (0.75, 1.0, 1.25, 1.5)
# averages of the daily moves; those without "plain" are smoothed like the ATR on TradingView
LENGTHS = (14, 20, 30, 100)
YARDSTICKS = (*("%d days" % n for n in LENGTHS), "14 days, plain", "250 days, plain", "decay 0.94", "GARCH(1,1)")


# --- data

def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "volatility-clusters/1.0"})
    with urllib.request.urlopen(request, timeout=180) as response:
        return zipfile.ZipFile(io.BytesIO(response.read()))


def fed_rates():
    wanted, rates, code = {name: c for c, (name, _) in SERIES.items()}, {c: {} for c in SERIES}, None
    with fetch(FED) as archive, archive.open("H10_data.xml") as stream:
        for event, element in ET.iterparse(stream, events=("start", "end")):
            tag = element.tag.rsplit("}", 1)[-1]
            if tag == "Series":
                if event == "start":
                    code = wanted.get(element.get("SERIES_NAME"))
                else:
                    element.clear()
            elif tag == "Obs" and event == "end" and code and element.get("OBS_STATUS") == "A":
                rates[code][element.get("TIME_PERIOD")] = float(element.get("OBS_VALUE"))
    return rates


def ecb_rates():
    """The ECB quotes every currency per euro; divide by the dollar rate to get dollar pairs."""
    rates = {c: {} for c in SERIES}
    with fetch(ECB) as archive, archive.open(archive.namelist()[0]) as stream:
        for row in csv.DictReader(io.TextIOWrapper(stream, "utf-8"), skipinitialspace=True):
            for code in SERIES:
                own = "1" if code == "EUR" else row[code]
                if own not in ("", "N/A") and row["USD"] not in ("", "N/A"):
                    rates[code][row["Date"]] = float(own) / float(row["USD"])
    return rates


def moves_of(rates, since, until):
    """{currency: (days, moves)}. The day of a move is the day of its later rate."""
    out = {}
    for code, series in rates.items():
        days = sorted(d for d in series if max(SERIES[code][1], since) <= d <= until)
        if len(days) > WINDOW + 1:
            logs = [math.log(series[d]) for d in days]
            out[code] = days[1:], [b - a for a, b in zip(logs, logs[1:])]
    return out


# --- what follows a big day

def judged(moves):
    """(day, limit, ordinary) for every day with a full window behind it and a day after it."""
    size = [abs(m) for m in moves]
    window = sorted(size[:WINDOW])
    for t in range(WINDOW - 1, len(size) - 1):
        if t >= WINDOW:
            del window[bisect_left(window, size[t - WINDOW])]
            insort(window, size[t])
        yield t, window[-BIG], (window[WINDOW // 2 - 1] + window[WINDOW // 2]) / 2


def after_big_day(moves):
    """[big days, next day big too, next day below ordinary, both days have a direction, it is the same]"""
    n = [0] * 5
    for t, limit, ordinary in judged(moves):
        if abs(moves[t]) >= limit:
            after = moves[t + 1]
            n[0] += 1
            n[1] += abs(after) > limit
            n[2] += abs(after) < ordinary
            n[3] += moves[t] * after != 0
            n[4] += moves[t] * after > 0
    return n


def add(lists):
    return [sum(column) for column in zip(*lists)]


def later_days(moves):
    """For every span in LATER: cases and hits after a big day, cases and hits after any judged day."""
    size, out = [abs(m) for m in moves], [0] * (4 * len(LATER))
    for t, limit, _ in judged(moves):
        for i, (first, last) in enumerate(LATER):
            span = size[t + first:t + last + 1]
            hits = sum(1 for s in span if s > limit)
            out[4 * i + 2] += len(span)
            out[4 * i + 3] += hits
            if size[t] >= limit:
                out[4 * i] += len(span)
                out[4 * i + 1] += hits
    return out


def boxes(moves):
    """Cases and next days big too, for: big after busy, big after calm, not big after busy, not big after calm."""
    size, out = [abs(m) for m in moves], [0] * 8
    total = [0.0, *accumulate(size)]
    for t, limit, _ in judged(moves):
        busy = (total[t] - total[t - SHORT]) / SHORT >= (total[t + 1] - total[t + 1 - WINDOW]) / WINDOW
        i = 4 * (size[t] < limit) + 2 * (not busy)
        out[i] += 1
        out[i + 1] += size[t + 1] > limit
    return out


def shuffled_markets(markets, count, seed):
    """The same days in random order. All currencies get the same order, so the links between them stay."""
    calendar = sorted({d for days, _ in markets.values() for d in days})
    lines, rng = [dict(zip(days, moves)) for days, moves in markets.values()], random.Random(seed)
    for _ in range(count):
        rng.shuffle(calendar)
        yield [[line[d] for d in calendar if d in line] for line in lines]


def quantile(values, q):
    ordered = sorted(values)
    at = q * (len(ordered) - 1)
    low = int(at)
    return ordered[low] + (ordered[min(low + 1, len(ordered) - 1)] - ordered[low]) * (at - low)


def autocorrelation(values, lag):
    mean = sum(values) / len(values)
    gaps = [v - mean for v in values]
    return sum(a * b for a, b in zip(gaps, gaps[lag:])) / sum(g * g for g in gaps)


# --- GARCH(1,1): variance of the next move = base + newest * squared move + last * variance forecast before

def simplex(cost, start, steps=260):
    """Nelder and Mead's search for the lowest cost."""
    n = len(start)
    points = [list(start)] + [[v + (i == j) * 0.8 for j, v in enumerate(start)] for i in range(n)]
    costs = [cost(p) for p in points]
    for _ in range(steps):
        order = sorted(range(n + 1), key=costs.__getitem__)
        points, costs = [points[i] for i in order], [costs[i] for i in order]
        if costs[-1] - costs[0] < 1e-6:
            break
        middle = [sum(p[j] for p in points[:-1]) / n for j in range(n)]

        def along(k):
            p = [middle[j] + k * (points[-1][j] - middle[j]) for j in range(n)]
            return cost(p), p
        best = along(-1)
        if best[0] < costs[0]:
            best = min(best, along(-2))
        elif best[0] >= costs[-2]:
            best = along(0.5)
        if best[0] < costs[-1]:
            costs[-1], points[-1] = best
        else:
            points = [points[0]] + [[(a + b) / 2 for a, b in zip(points[0], p)] for p in points[1:]]
            costs = [costs[0]] + [cost(p) for p in points[1:]]
    return min(zip(costs, points))


def fit_garch(squares):
    """(base, newest, last) with the highest normal likelihood for these squared moves."""
    average = sum(squares) / len(squares)

    def weights(point):
        a, b, c = (max(-15.0, min(15.0, v)) for v in point)
        stays, share = 1 / (1 + math.exp(-a)), 1 / (1 + math.exp(-b))
        return average * math.exp(c / 3) * (1 - stays), stays * share, stays * (1 - share)

    def cost(point):
        base, newest, last = weights(point)
        variance, total = average, 0.0
        for square in squares:
            total += math.log(variance) + square / variance
            variance = base + newest * square + last * variance
        return total
    return weights(min(simplex(cost, (4.0, -3.0, 0.0)), simplex(cost, (2.5, -2.0, 0.0)))[1])


def garch_forecast(moves):
    """Size forecast for the day after each day, with weights fitted on the half of the history that day is not in."""
    squares, middle = [(100 * m) ** 2 for m in moves], len(moves) // 2
    fits, paths = (fit_garch(squares[middle:]), fit_garch(squares[:middle])), []
    for base, newest, last in fits:
        variance, path = sum(squares[:WINDOW]) / WINDOW, []
        for square in squares:
            variance = base + newest * square + last * variance
            path.append(math.sqrt(variance) / 100)
        paths.append(path)
    return [paths[t + 1 >= middle][t] for t in range(len(moves))]


# --- which average daily move places a distance best

def smoothed(size, n):
    """Wilder's average, the default of the ATR on TradingView: every day it moves 1/n of the way to the newest value."""
    level = sum(size[:n]) / n
    out = [0.0] * (n - 1) + [level]
    for s in size[n:]:
        level += (s - level) / n
        out.append(level)
    return out


def yardstick_rows(markets):
    """One row a day: half of the history, group (last 20 days / last 250), size of the next move, all yardsticks."""
    rows = []
    for moves in markets:
        size, forecast = [abs(m) for m in moves], garch_forecast(moves)
        smooth, total, level, decayed = [smoothed(size, n) for n in LENGTHS], [0.0, *accumulate(size)], moves[0] ** 2, []
        for m in moves:
            level = 0.94 * level + 0.06 * m * m
            decayed.append(math.sqrt(level))
        for t in range(WINDOW - 1, len(size) - 1):
            d14, d20, year = ((total[t + 1] - total[t + 1 - n]) / n for n in (14, SHORT, WINDOW))
            rows.append((t + 1 >= len(size) // 2, bisect_right(GROUPS, d20 / year), size[t + 1],
                         (*(s[t] for s in smooth), d14, year, decayed[t], forecast[t])))
    return rows


def compare_yardsticks(rows):
    """For each yardstick: the multiple that 1 next day in 10 passes, the share that passes it in each group, and the
    quantile loss with the multiple taken from the other half of the history."""
    out = []
    for i in range(len(YARDSTICKS)):
        ratios = [[size / sticks[i] for half, _, size, sticks in rows if half == h] for h in (False, True)]
        multiple, by_half = quantile(ratios[0] + ratios[1], 0.9), [quantile(r, 0.9) for r in ratios]
        cases, passed, loss = [0] * 5, [0] * 5, 0.0
        for half, group, size, sticks in rows:
            cases[group] += 1
            passed[group] += size > multiple * sticks[i]
            distance = by_half[not half] * sticks[i]
            loss += (size - distance) * (0.9 - (size < distance))
        out.append((multiple, [100 * p / c if c else float("nan") for p, c in zip(passed, cases)], loss))
    return out, cases


# --- EUR/USD in the chart of the article

def chart_weeks(series, first="2007-01-01", last="2010-12-27", widest=21):
    """[(Monday, width in percent)] and the widest ones. A week's width: ln(highest / lowest) of its daily rates and the
    last rate before it."""
    weeks, before = {}, None
    for day in sorted(series):
        date = datetime.date.fromisoformat(day)
        monday = (date - datetime.timedelta(days=date.weekday())).isoformat()
        weeks.setdefault(monday, [before] if before else []).append(series[day])
        before = series[day]
    width = [(m, 100 * math.log(max(v) / min(v))) for m, v in weeks.items() if first <= m <= last]
    return width, sorted(m for m, _ in sorted(width, key=lambda w: -w[1])[:widest])


# --- report

def selftest():
    rng = random.Random(3)
    for _ in range(4):
        moves = [rng.gauss(0, 1) * rng.choice((1, 1, 3)) for _ in range(700)]
        slow = [0] * 5
        for t in range(WINDOW - 1, len(moves) - 1):
            window = sorted((abs(m) for m in moves[t - WINDOW + 1:t + 1]), reverse=True)
            if abs(moves[t]) >= window[BIG - 1]:
                after = moves[t + 1]
                found = (True, abs(after) > window[BIG - 1], abs(after) < quantile(window, 0.5), True, moves[t] * after > 0)
                slow = [a + b for a, b in zip(slow, found)]
        assert after_big_day(moves) == slow, (after_big_day(moves), slow)
        assert later_days(moves)[:2] == slow[:2] and sum(boxes(moves)[:4:2]) == slow[0]
    variance, squares = 1.0, []
    for _ in range(20000):
        square = rng.gauss(0, 1) ** 2 * variance
        squares.append(square)
        variance = 0.02 + 0.05 * square + 0.93 * variance
    _, newest, last = fit_garch(squares)
    assert abs(newest - 0.05) < 0.015 and abs(last - 0.93) < 0.025, (newest, last)
    print("All checks passed. GARCH weights 0.050 and 0.930 were found as %.3f and %.3f." % (newest, last))


def report(options):
    began, source = time.time(), options.get("source", "fed")
    rates = ecb_rates() if source == "ecb" else fed_rates()
    markets = moves_of(rates, options.get("since", ""), options.get("until", "9999"))
    lists = [moves for _, moves in markets.values()]
    share = lambda part, whole: 100 * part / whole if whole else float("nan")
    real = add(after_big_day(m) for m in lists)
    first, last = min(d[0] for d, _ in markets.values()), max(d[-1] for d, _ in markets.values())
    print("%s, moves from %s to %s, %d currencies, %d days judged, %d big days" % (
        "ECB reference rates" if source == "ecb" else "Fed H.10", first, last, len(lists), sum(len(m) - WINDOW for m in lists), real[0]))

    print("\nThe day after a big day")
    names = (("is big too", 1, 0), ("is smaller than an ordinary day", 2, 0), ("moves in the same direction", 4, 3))
    runs = [add(after_big_day(m) for m in market) for market in shuffled_markets(markets, int(options.get("shuffles", 0)), int(options.get("seed", 1)))]
    for name, part, whole in names:
        line = "  %-34s %5.1f%% of %d" % (name, share(real[part], real[whole]), real[whole])
        if runs:
            seen = [share(r[part], r[whole]) for r in runs]
            line += "   random order, %d shuffles: %.1f%% (%.1f to %.1f)" % (len(seen), sum(seen) / len(seen), quantile(seen, 0.025), quantile(seen, 0.975))
        print(line)
    print("  big too, by currency: " + ", ".join("%s %.1f%%" % (c, share(n[1], n[0])) for c, n in ((c, after_big_day(m)) for c, (_, m) in markets.items())))

    print("\nIs one big day enough? Next day big too")
    n = add(boxes(m) for m in lists)
    for i, name in enumerate(("big day after a busy month", "big day after a calm month", "other day after a busy month", "other day after a calm month")):
        print("  %-34s %5.1f%% of %d" % (name, share(n[2 * i + 1], n[2 * i]), n[2 * i]))

    print("\nHow long does it last? Days that are big too")
    n = add(later_days(m) for m in lists)
    for i, (a, b) in enumerate(LATER):
        print("  %-10s after a big day %5.1f%%   after any day %5.1f%%" % ("%d to %d" % (a, b) if b > a else a, share(n[4 * i + 1], n[4 * i]), share(n[4 * i + 3], n[4 * i + 2])))

    print("\nWhich average move places the 1-in-10 distance? Percent of next days that go past it")
    result, cases = compare_yardsticks(yardstick_rows(lists))
    row = "  %-24s%7s%8s%8s%8s%10s%8s%8s"
    print(row % ("last 20 days / last 250", "", "<0.75", "0.75-1", "1-1.25", "1.25-1.5", "1.5+", "loss"))
    print(row % ("days", "", *cases, ""))
    for name, (multiple, passed, loss) in zip(YARDSTICKS, result):
        print(row % (name, "x %.2f" % multiple, *("%.1f" % p for p in passed), "%.3f" % (loss / result[len(LENGTHS) + 1][2])))
    print("  loss: quantile loss, each multiple and model taken from the other half of the history; 250 days, plain = 1")

    print("\nAutocorrelation, average of the currencies\n  days apart   with direction   size only")
    for lag in (1, 5, 20, 60, 120, 250):
        print("  %10d   %+14.3f   %+9.3f" % (lag, *(sum(autocorrelation(v, lag) for v in part) / len(part) for part in (lists, [[abs(m) for m in moves] for moves in lists]))))

    if "EUR" in markets:
        base, newest, before = fit_garch([(100 * m) ** 2 for m in markets["EUR"][1]])
        print("\nGARCH(1,1) on EUR/USD: long-run average %.1f%%, last forecast %.1f%%, newest squared move %.1f%%" % (100 * (1 - newest - before), 100 * before, 100 * newest))
    if "EUR" in markets and source == "fed":
        euro = {d: r for d, r in rates["EUR"].items() if d <= options.get("until", "9999")}
        days = sorted(euro)
        pips = smoothed([abs(euro[b] - euro[a]) * 10000 for a, b in zip(days, days[1:])], 20)
        recent = [(p, d) for p, d in zip(pips, days[1:]) if d >= "2025"]
        if recent:
            print("EUR/USD, 20-day average move since January 2025: lowest %.1f pips on %s, highest %.1f on %s" % (*min(recent), *max(recent)))
        width, widest = chart_weeks(euro)
        if width:
            print("EUR/USD, %d weeks from January 2007 to December 2010, the 21 widest start on %s" % (len(width), ", ".join(widest)))
    print("%.0f seconds" % (time.time() - began))


def main():
    options = dict((word.lstrip("-") + "=true").split("=")[:2] for word in sys.argv[1:])
    unknown = set(options) - {"source", "since", "until", "shuffles", "seed", "test", "help", "h"}
    if unknown or {"help", "h"} & set(options) or options.get("source", "fed") not in ("fed", "ecb"):
        print(("Unknown option: %s\n\n" % ", ".join(sorted(unknown)) if unknown else "") + __doc__)
    elif "test" in options:
        selftest()
    else:
        report(options)


if __name__ == "__main__":
    main()
