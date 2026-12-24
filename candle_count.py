"""What did a currency do after a candlestick pattern?

The count behind https://fibalgo.com/education/candlestick-patterns-cheat-sheet
It downloads the Federal Reserve's daily noon rates, makes weekly candles from them, looks for 15 patterns and
compares the result with markets in which a coin decides the direction of every day.
Runs on Python 3.8 or later with nothing to install.

    python candle_count.py                  the tables of the page, takes a few minutes
    python candle_count.py trend=no         without the rule about the move before (a doji then counts both ways)
    python candle_count.py open=previous    every candle opens at the last close, as on a chart without gaps
    python candle_count.py to=2027-06-30    with newer weeks; without a date the count stops on 18 December 2026
    python candle_count.py coins=200        fewer coin markets: quicker, but the ranges are rougher
    python candle_count.py selftest         tries the rules on made-up candles

These definitions were written down before the first count:
  Candles   One per week. It opens at the first daily rate of the week and closes at the last one. A week with fewer
            than three rates is left out. With one rate a day the real highs and lows are missing, so only bodies
            are used, and the patterns that need a wick are left out (hammer, shooting star, tweezers and others).
  Sizes     Average body = mean of the 10 candles before the pattern. Long = at least the average. Small = at most
            half of it. Doji = at most a tenth of it.
  Trend     After a fall = the last close before the pattern is below the average of the last 10 closes.
            After a rise = above it.
  Patterns  The bullish ones come after a fall. The bearish ones are the exact mirror, after a rise.
              engulfing      a falling candle, then a rising one whose body covers it
              harami         a long falling candle, then a rising one whose body stays inside it
              piercing       a long falling candle, then a rising one that opens at its close or lower and closes
                             above its middle, but below its open
              star           a long falling candle, a small body below its middle, then a rising candle that closes
                             above that middle
              soldiers       three rising candles, none of them small; each opens inside the body before it and
                             closes higher
              three_inside   a harami, then a close above the open of its first candle
              three_outside  an engulfing, then a close above the close of its second candle
              doji           read as a turn of the move before it
  Right     Four weeks after the last candle of the pattern, the rate has moved the way the pattern says.
  Coin      The daily moves keep their size. For every day a coin decides whether they stay as they were or turn the
            other way, for all currencies together. Then the same count runs again. The range that holds 95% of
            these markets is what luck allows.

Rates: Board of Governors of the Federal Reserve System, Foreign Exchange Rates, H.10. Calculations by FibAlgo.
"""
import datetime as dt
import io
import itertools
import math
import random
import re
import sys
import urllib.request
import zipfile

URL = "https://www.federalreserve.gov/releases/h10/data/FRB_h10_xml.zip"
# Code in the file: the pair and the first day we use
FIRST = {"UK": ("GBPUSD", "1974-01-02"), "JA": ("USDJPY", "1974-01-02"), "SZ": ("USDCHF", "1974-01-02"),
         "CA": ("USDCAD", "1974-01-02"), "AL": ("AUDUSD", "1984-01-03"), "NZ": ("NZDUSD", "1985-04-01"),
         "SD": ("USDSEK", "1993-01-04"), "NO": ("USDNOK", "1993-01-04"), "EU": ("EURUSD", "1999-01-04")}
# Both together, the bullish one, the bearish one
NAMES = {"engulfing": ("Engulfing", "Bullish engulfing", "Bearish engulfing"),
         "harami": ("Harami", "Bullish harami", "Bearish harami"),
         "piercing": ("Piercing line, dark cloud", "Piercing line", "Dark cloud cover"),
         "star": ("Morning, evening star", "Morning star", "Evening star"),
         "soldiers": ("Soldiers, crows", "Three white soldiers", "Three black crows"),
         "three_inside": ("Three inside", "Three inside up", "Three inside down"),
         "three_outside": ("Three outside", "Three outside up", "Three outside down"),
         "doji": ("Doji", "Doji after a fall", "Doji after a rise")}
KEYS = [(name, side) for name in NAMES for side in (1, -1)]
AHEAD = 4  # weeks


def load(to):
    """{pair: [(day, rate)]} from the Federal Reserve's own file"""
    ask = urllib.request.Request(URL, headers={"User-Agent": "candle_count.py (+https://fibalgo.com)"})
    with urllib.request.urlopen(ask, timeout=120) as answer:
        raw = zipfile.ZipFile(io.BytesIO(answer.read())).read("H10_data.xml").decode()
    rates = {}
    for block in re.split(r"<(?:\w+:)?Series\b", raw)[1:]:
        name = re.search(r'SERIES_NAME="RXI(?:\$US)?_N\.B\.(\w\w)"', block[:block.index(">")])
        if name and name.group(1) in FIRST:
            pair, first = FIRST[name.group(1)]
            days = [dict(re.findall(r'(\w+)="([^"]*)"', day)) for day in re.findall(r"<(?:\w+:)?Obs\b([^>]*)>", block)]
            rates[pair] = sorted((d["TIME_PERIOD"], float(d["OBS_VALUE"])) for d in days
                                 if d.get("OBS_STATUS") == "A" and first <= d["TIME_PERIOD"] <= to)
    return rates


def weeks(days):
    """[(index of the first rate, index of the last rate)] of every week with at least three rates"""
    out, start, key = [], 0, None
    for i, day in enumerate(days + ["9999-12-31"]):
        day = dt.date.fromisoformat(day)
        monday = day - dt.timedelta(days=day.weekday())
        if monday != key:
            if key is not None and i - start >= 3:
                out.append((start, i - 1))
            start, key = i, monday
    return out


def candles(price, frame, previous):
    """The opens and the closes"""
    c = [price[last] for _, last in frame]
    o = [price[first] for first, _ in frame]
    return ([o[0]] + c[:-1] if previous else o), c


def find(o, c, trend=True):
    """[(pattern, index of its last candle, side)]; side 1 is bullish, -1 is bearish"""
    found, n = [], len(o)
    body = [abs(x - y) for x, y in zip(o, c)]
    bodies, closes = [0.0, *itertools.accumulate(body)], [0.0, *itertools.accumulate(c)]
    for i in range(10, n):
        # Ten times the averages of the 10 candles before: whole numbers stay whole, so a tie stays a tie
        size, mean = bodies[i] - bodies[i - 10], closes[i] - closes[i - 10]
        for s in (1, -1):  # a bearish pattern is a bullish one upside down
            if trend and (10 * c[i - 1] - mean) * s >= 0:
                continue
            if 100 * body[i] <= size:
                found.append(("doji", i, s))
            if i + 1 >= n:
                continue
            o1, c1, o2, c2 = s * o[i], s * c[i], s * o[i + 1], s * c[i + 1]
            third = i + 2 < n
            if third:
                o3, c3 = s * o[i + 2], s * c[i + 2]
            if c1 < o1:
                long, middle = 10 * body[i] >= size, (o1 + c1) / 2
                if c2 > o2:
                    if o2 <= c1 and c2 >= o1 and body[i + 1] > body[i]:
                        found.append(("engulfing", i + 1, s))
                        if third and c3 > c2:
                            found.append(("three_outside", i + 2, s))
                    if long and o2 >= c1 and c2 <= o1 and body[i + 1] < body[i]:
                        found.append(("harami", i + 1, s))
                        if third and c3 > o1:
                            found.append(("three_inside", i + 2, s))
                    if long and o2 <= c1 and middle < c2 < o1:
                        found.append(("piercing", i + 1, s))
                if third and long and 20 * body[i + 1] <= size and max(o2, c2) < middle and c3 > o3 and c3 > middle:
                    found.append(("star", i + 2, s))
            elif c1 > o1 and third:
                if 20 * min(body[i:i + 3]) > size and o1 <= o2 <= c1 < c2 and o2 <= o3 <= c2 < c3:
                    found.append(("soldiers", i + 2, s))
    return found


def count(o, c, trend, table):
    """Adds to [seen, right, wrong]. Without a change, or with less than four weeks behind it, a case is only seen"""
    for name, i, s in find(o, c, trend):
        row = table[name, s]
        row[0] += 1
        if i + AHEAD < len(c):
            move = (c[i + AHEAD] - c[i]) * s
            if move:
                row[1 if move > 0 else 2] += 1


def study(q):
    previous, trend = q["open"] == "previous", q["trend"] != "no"
    rates = load(q["to"])
    frame = {pair: weeks([day for day, _ in v]) for pair, v in rates.items()}
    real, total = {k: [0, 0, 0] for k in KEYS}, 0
    for pair, v in rates.items():
        o, c = candles([round(x * 1e6) for _, x in v], frame[pair], previous)
        count(o, c, trend, real)
        total += len(c)

    every = sorted({day for v in rates.values() for day, _ in v})
    place = {day: i for i, day in enumerate(every)}
    # Whole numbers here too: a rate that falls as much as it rose is exactly back where it was, on every computer
    moves = {pair: [(round(1e12 * math.log(b / a)), place[day]) for (_, a), (day, b) in zip(v, v[1:])] for pair, v in rates.items()}
    ends = {pair: sorted({i for week in frame[pair] for i in week}) for pair in rates}
    rng, luck, wanted = random.Random(int(q["seed"])), [], int(q["coins"])
    for n in range(wanted):
        if sys.stderr.isatty():
            print(f"\r{n} of {wanted} coin markets", end="", file=sys.stderr)
        flip, table = [rng.choice((-1, 1)) for _ in every], {k: [0, 0, 0] for k in KEYS}
        for pair, list_ in moves.items():
            path = [0, *itertools.accumulate([x * flip[j] for x, j in list_])]
            count(*candles({i: math.exp(path[i] / 1e12) for i in ends[pair]}, frame[pair], previous), trend, table)
        luck.append(table)
    if sys.stderr.isatty():
        print("\r" + " " * 40 + "\r", end="", file=sys.stderr)

    def row(name, keys):
        """Prints one line and says for the real market and for every coin market whether it lies outside the range"""
        def share(table):
            right, wrong = (sum(table[k][j] for k in keys) for j in (1, 2))
            return 100 * right / (right + wrong) if right + wrong else None
        shares = [share(table) for table in [real, *luck]]
        coin = sorted(v for v in shares[1:] if v is not None)
        low, high = (coin[round(p * (len(coin) - 1))] for p in (0.025, 0.975))
        seen, right, wrong = (sum(real[k][j] for k in keys) for j in range(3))
        print(f"{name:<26}{seen:>7,}{right:>7,}{wrong:>7,}{shares[0]:>8.1f}%   {low:.1f}% to {high:.1f}%")
        return [v is not None and not low <= v <= high for v in shares]

    print(f"{total:,} weekly candles of {len(rates)} currencies until {every[-1]}, {wanted:,} coin markets\n")
    print(f"{'':<26}{'Cases':>7}{'Right':>7}{'Wrong':>7}{'Share':>9}   A coin (95%)")
    outside, *chance = map(sum, zip(*[row(NAMES[name][1 if side > 0 else 2], [(name, side)]) for name, side in KEYS]))
    print(f"\n{outside} of {len(KEYS)} outside the range of the coin. Luck puts {sum(chance) / wanted:.1f} there on average, "
          f"and at least one in {100 * sum(n > 0 for n in chance) / wanted:.0f}% of the coin markets.\n")
    for name in NAMES:
        row(NAMES[name][0], [(name, 1), (name, -1)])
    row("All together", KEYS)


def selftest():
    """The names of the checks that failed"""
    fall = [(120 - i, 119 - i) for i in range(10)]
    yes = {"engulfing": [(110, 109.5), (109.4, 110.2)], "three_outside": [(110, 109.5), (109.4, 110.2), (110.2, 111)],
           "harami": [(110, 108), (108.5, 109.5)], "three_inside": [(110, 108), (108.5, 109.5), (109.5, 110.5)],
           "piercing": [(110, 108), (107.8, 109.4)], "star": [(110, 108), (107.9, 107.7), (107.9, 109.5)],
           "soldiers": [(110, 111), (110.5, 111.8), (111.4, 112.6)], "doji": [(110, 110.05)]}
    no = {"engulfing": [(110, 109.5), (109.6, 110.2)], "three_outside": [(110, 109.5), (109.4, 110.2), (110.2, 110.1)],
          "harami": [(110, 109.5), (109.6, 109.8)], "three_inside": [(110, 108), (108.5, 109.5), (109.5, 109.9)],
          "piercing": [(110, 108), (107.8, 108.9)], "star": [(110, 108), (107.9, 107.3), (107.9, 109.5)],
          "soldiers": [(110, 111), (111.1, 111.8), (111.4, 112.6)], "doji": [(110, 110.2)]}
    upside_down = lambda bars: [(220 - a, 220 - b) for a, b in bars]
    names = lambda bars, trend=True: set(find([a for a, _ in bars], [b for _, b in bars], trend))
    ok = {}
    for name, bars in yes.items():
        last = 9 + len(bars)
        ok[f"{name} both ways"] = (name, last, 1) in names(fall + bars) and (name, last, -1) in names(upside_down(fall + bars))
        ok[f"{name} not after a rise"] = (name, last, 1) not in names(upside_down(fall) + bars) and (name, last, 1) in names(upside_down(fall) + bars, False)
        ok[f"{name} near miss"] = name not in {x[0] for x in names(fall + no[name])}
    ok["weeks"] = weeks(["2020-01-06", "2020-01-07", "2020-01-08", "2020-01-13", "2020-01-14", "2020-01-20", "2020-01-22", "2020-01-24"]) == [(0, 2), (5, 7)]
    ok["opens"] = candles([1, 2, 3, 4, 5, 6], [(0, 2), (3, 5)], False) == ([1, 4], [3, 6]) and candles([1, 2, 3, 4, 5, 6], [(0, 2), (3, 5)], True) == ([1, 3], [3, 6])
    for name, later, want in (("right", 112, [1, 1, 0]), ("wrong", 108, [1, 0, 1]), ("no change", 110.05, [1, 0, 0])):
        table = {k: [0, 0, 0] for k in KEYS}
        bars = fall + yes["doji"] + [(110.05, 110.05)] * 3 + [(110.05, later)]
        count([a for a, _ in bars], [b for _, b in bars], False, table)
        ok[name] = table["doji", 1][1:] == want[1:] if name != "no change" else table["doji", 1][1:] == [0, 0]
    return [name for name, passed in ok.items() if not passed]


def main(args):
    if args == ["selftest"]:
        failed = selftest()
        print("Failed: " + ", ".join(failed) if failed else "All checks passed")
        return 1 if failed else 0
    q = {"to": "2026-12-18", "coins": "2000", "seed": "1", "open": "first", "trend": "yes"}
    for arg in args:
        key, _, value = arg.partition("=")
        if key not in q or not value:
            print(f"Unknown: {arg}\n\n{__doc__}")
            return 2
        q[key] = value
    study(q)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
