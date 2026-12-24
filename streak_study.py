"""Do losing streaks cluster? An order test on central bank exchange rates.

Trades six textbook rules on daily exchange rates and compares the losing
streaks with those that a random order of the same wins and losses would give.
Standard library only, Python 3.8 or later. You may use, change and share it.
Article: https://fibalgo.com/education/losing-streaks-in-trading

  python streak_study.py until=2026-12-18
  python streak_study.py sample=other until=2026-12-18 sims=1000 seed=607

Options, every one optional:
  mode     study (default), table (streaks to plan for) or selftest
  sample   main   nine floating currencies since the euro began (default)
           other  eight more currencies, same years
           early  the main currencies without the euro, 1985 to 1998
           ecb    the main currencies, European Central Bank rates
  until    last day to use, YYYY-MM-DD; without it the newest rates count too
  cost_bp  round-trip cost in basis points, default 0
  sims     number of shuffled markets, default 0 (1000 take about four minutes,
           and no new one starts after 500 seconds)
  seed     default 1
  rows     true prints every rule and currency

Data: Board of Governors of the Federal Reserve System, H.10 Foreign Exchange
Rates; European Central Bank, euro foreign exchange reference rates. The
figures printed here are our own calculations.
"""
import csv
import io
import json
import math
import random
import sys
import time
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from functools import lru_cache
from itertools import accumulate, groupby, product

FED = "https://www.federalreserve.gov/releases/h10/data/FRB_h10_xml.zip"
ECB = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip"
MAIN = {"AUD": "RXI$US_N.B.AL", "CAD": "RXI_N.B.CA", "CHF": "RXI_N.B.SZ",
        "EUR": "RXI$US_N.B.EU", "GBP": "RXI$US_N.B.UK", "JPY": "RXI_N.B.JA",
        "NOK": "RXI_N.B.NO", "NZD": "RXI$US_N.B.NZ", "SEK": "RXI_N.B.SD"}
OTHER = {"BRL": "RXI_N.B.BZ", "INR": "RXI_N.B.IN", "KRW": "RXI_N.B.KO",
         "MXN": "RXI_N.B.MX", "SGD": "RXI_N.B.SI", "THB": "RXI_N.B.TH",
         "TWD": "RXI_N.B.TA", "ZAR": "RXI_N.B.SF"}
SAMPLES = {"main": (MAIN, "1999-01-04", "9999"),
           "other": (OTHER, "1999-01-04", "9999"),
           "early": ({c: s for c, s in MAIN.items() if c != "EUR"}, "1985-03-04", "1998-12-31")}
LENGTHS = (3, 5, 7, 10)


# --- data: log rates on the days when every chosen currency has a rate

def fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "streak-study/1.0"})
    with urllib.request.urlopen(request, timeout=180) as response:
        return zipfile.ZipFile(io.BytesIO(response.read()))


def aligned(rates):
    days = sorted(set.intersection(*(set(r) for r in rates.values())))
    return days, {c: [math.log(r[d] / r[days[0]]) for d in days] for c, r in rates.items()}


def fed_rates(names, start, end):
    wanted, rates, code = {series: c for c, series in names.items()}, {c: {} for c in names}, None
    with fetch(FED) as archive, archive.open("H10_data.xml") as stream:
        for event, element in ET.iterparse(stream, events=("start", "end")):
            tag = element.tag.rsplit("}", 1)[-1]
            if tag == "Series":
                if event == "start":
                    code = wanted.get(element.get("SERIES_NAME"))
                else:
                    element.clear()
            elif tag == "Obs" and event == "end" and code and element.get("OBS_STATUS") == "A":
                if start <= element.get("TIME_PERIOD") <= end:
                    rates[code][element.get("TIME_PERIOD")] = float(element.get("OBS_VALUE"))
    return aligned(rates)


def ecb_rates(end):
    """The ECB quotes every currency per euro; divide by the dollar rate to get dollar pairs."""
    rates = {c: {} for c in MAIN}
    with fetch(ECB) as archive, archive.open(archive.namelist()[0]) as stream:
        for row in csv.DictReader(io.TextIOWrapper(stream, "utf-8"), skipinitialspace=True):
            for code in MAIN:
                quote = "1" if code == "EUR" else row[code]
                if row["Date"] <= end and quote not in ("", "N/A") and row["USD"] not in ("", "N/A"):
                    rates[code][row["Date"]] = float(quote) / float(row["USD"])
    return aligned(rates)


# --- six textbook rules: +1 long, -1 short, 0 flat, decided on each day's rate

def ma_cross(x, fast, slow):
    """Long while the fast average is above the slow one, short otherwise."""
    c = [0.0, *accumulate(x)]
    return [None] * (slow - 1) + [
        1 if (c[t] - c[t - fast]) * slow > (c[t] - c[t - slow]) * fast else -1
        for t in range(slow, len(x) + 1)]


def channel(x, entry, leave):
    """A new `entry`-day extreme opens a trade, a `leave`-day extreme against it closes it."""
    out, position = [None] * entry, 0
    for t in range(entry, len(x)):
        window, rate = x[t - entry:t], x[t]
        if (position == 1 and rate < min(window[-leave:])) or (position == -1 and rate > max(window[-leave:])):
            position = 0
        if position == 0:
            position = 1 if rate > max(window) else -1 if rate < min(window) else 0
        out.append(position)
    return out


def fade(x, window=20, width=2.0):
    """Trade against a move beyond two standard deviations, leave at the average."""
    c, s = [0.0, *accumulate(x)], [0.0, *accumulate(v * v for v in x)]
    out, position = [None] * (window - 1), 0
    for t in range(window, len(x) + 1):
        mean = (c[t] - c[t - window]) / window
        spread = math.sqrt(max(0.0, (s[t] - s[t - window]) / window - mean * mean))
        gap = x[t - 1] - mean
        if (position == 1 and gap >= 0) or (position == -1 and gap <= 0):
            position = 0
        if position == 0 and abs(gap) > width * spread:
            position = -1 if gap > 0 else 1
        out.append(position)
    return out


RULES = {
    "MA 10/50": lambda x: ma_cross(x, 10, 50),
    "MA 20/100": lambda x: ma_cross(x, 20, 100),
    "MA 50/200": lambda x: ma_cross(x, 50, 200),
    "Channel 20/10": lambda x: channel(x, 20, 10),
    "Channel 55/20": lambda x: channel(x, 55, 20),
    "Fade 20 days, 2 sd": fade,
}


def trades(x, signal, cost=0.0):
    """(entry day, 1 if it lost) for each closed trade. Orders fill at the next day's rate.

    A position that is already open on the first day and one that is still open
    on the last day are left out.
    """
    out, entry, opened, side = [], None, 0, 0
    first = next(i for i, s in enumerate(signal) if s is not None)
    previous = signal[first]
    for t in range(first + 1, len(x) - 1):
        now = signal[t]
        if now != previous:
            if entry is not None:
                out.append((opened, int(side * (x[t + 1] - entry) <= cost)))
                entry = None
            if now:
                entry, opened, side = x[t + 1], t + 1, now
            previous = now
    return out


# --- streak arithmetic

def streaks(losses):
    """Length of every unbroken run of losses."""
    return [sum(run) for lost, run in groupby(losses) if lost]


@lru_cache(maxsize=None)
def shuffled_tail(n, lost):
    """P(longest losing streak >= k) for k = 0, 1, 2... when the same trades come in random order."""
    wins, total, tail = n - lost, math.comb(n, lost), [1.0]
    for k in range(1, lost + 1):
        below = sum((-1) ** j * math.comb(wins + 1, j) * math.comb(n - j * k, wins)
                    for j in range(min(wins + 1, lost // k) + 1))
        tail.append((total - below) / total)
        if tail[-1] < 1e-12:
            break
    return tail


@lru_cache(maxsize=None)
def shuffled_count(n, lost, k):
    """Expected number of losing streaks of k or more when the same trades come in random order."""
    wins = n - lost
    return (wins + 1) * math.comb(n - k, wins) / math.comb(n, wins) if k <= lost else 0.0


def coin_tail(n, q, k):
    """P(at least one run of k losses) in n independent trades that each lose with probability q."""
    if k > n:
        return 0.0
    p = [0.0] * (n + 1)
    for i in range(k, n + 1):
        p[i] = q ** k if i == k else p[i - 1] + (1 - p[i - k - 1]) * (1 - q) * q ** k
    return p[n]


def limit(n, q, level=0.05):
    """Shortest losing streak that the formula gives a chance of `level` or less."""
    return next(k for k in range(1, n + 2) if coin_tail(n, q, k) <= level)


# --- measurement

def measure(logs, middle, cost=0.0):
    """One row for every rule and currency that closed at least one trade."""
    rows = []
    for rule, signal in RULES.items():
        for code, x in logs.items():
            done = trades(x, signal(x), cost)
            if not done:
                continue
            losses, later = [loss for _, loss in done], [loss for day, loss in done if day >= middle]
            n, lost, runs, first = len(losses), sum(losses), streaks(losses), losses[:len(losses) - len(later)]
            tail, best = shuffled_tail(n, lost), max(runs, default=0)
            row = {"rule": rule, "currency": code, "trades": n, "losses": lost,
                   "longest": best, "longest_expected": sum(tail[1:]), "p": tail[best] if best < len(tail) else 0.0,
                   "after_loss": sum(losses[:-1]), "after_loss_expected": lost * (n - 1) / n,
                   "lost_again": sum(a and b for a, b in zip(losses, losses[1:])),
                   "lost_again_expected": lost * (lost - 1) / n}
            for k in LENGTHS:
                row[f"streaks_{k}"] = sum(run >= k for run in runs)
                row[f"streaks_{k}_expected"] = shuffled_count(n, lost, k)
            if first and later:
                q, q1, q2 = lost / n, sum(first) / len(first), sum(later) / len(later)
                noise = q * (1 - q) * (1 / len(first) + 1 / len(later))
                k = limit(len(later), q1)
                row["halves"] = {"first_trades": len(first), "first_rate": q1, "second_trades": len(later),
                                 "second_rate": q2, "drift": (q1 - q2) ** 2 / noise if noise else 0.0,
                                 "limit": k, "chance": coin_tail(len(later), q1, k),
                                 "longest": max(streaks(later), default=0)}
                row["halves"]["passed"] = row["halves"]["longest"] >= k
            rows.append(row)
    return rows


def totals(rows):
    """Add the rows up. Every *_expected field is the exact mean over all orders of the same trades."""
    add = lambda key: sum(r[key] for r in rows)
    halves = [r["halves"] for r in rows if "halves" in r]
    out = {"combinations": len(rows), "trades": add("trades"), "loss_rate": add("losses") / add("trades"),
           "longest": add("longest") / len(rows), "longest_expected": add("longest_expected") / len(rows),
           "loss_after_loss": add("lost_again") / add("after_loss"),
           "loss_after_loss_expected": add("lost_again_expected") / add("after_loss_expected"),
           "drift": sum(h["drift"] for h in halves) / len(halves),
           "limit_passed": sum(h["passed"] for h in halves), "limit_passed_expected": sum(h["chance"] for h in halves)}
    for k in LENGTHS:
        out[f"streaks_{k}"], out[f"streaks_{k}_expected"] = add(f"streaks_{k}"), add(f"streaks_{k}_expected")
    return out


def low_p(rows, level=0.05):
    """How many rows are at or below the level, and how many luck alone would give."""
    expected = sum(next((p for p in shuffled_tail(r["trades"], r["losses"]) if p <= level), 0.0) for r in rows)
    return {"seen": sum(r["p"] <= level for r in rows), "expected_by_luck": expected, "of": len(rows)}


def ratios(t):
    """The figures whose range is read from shuffled markets."""
    return {"longest_ratio": t["longest"] / t["longest_expected"],
            "loss_after_loss_gap": t["loss_after_loss"] - t["loss_after_loss_expected"],
            "drift": t["drift"], "limit_passed": t["limit_passed"],
            **{f"streaks_{k}_ratio": t[f"streaks_{k}"] / t[f"streaks_{k}_expected"] for k in LENGTHS}}


def shuffled_markets(logs, middle, sims, seed, cost, stop):
    """Same daily moves, same links between currencies, random order of days."""
    rng, codes, out = random.Random(seed), list(logs), []
    days = list(zip(*([b - a for a, b in zip(logs[c], logs[c][1:])] for c in codes)))
    while len(out) < sims and time.time() < stop:
        rng.shuffle(days)
        market = {c: [0.0, *accumulate(move)] for c, move in zip(codes, zip(*days))}
        out.append(ratios(totals(measure(market, middle, cost))))
    return out


def study(options):
    began, sample, until = time.time(), options.get("sample", "main"), options.get("until", "9999")
    if sample == "ecb":
        days, logs = ecb_rates(until)
    else:
        names, start, end = SAMPLES[sample]
        days, logs = fed_rates(names, start, min(end, until))
    middle, cost = len(days) // 2, options.get("cost_bp", 0) / 10000
    rows = measure(logs, middle, cost)
    out = {"sample": sample, "days": len(days), "first": days[0], "last": days[-1], "second_half_from": days[middle],
           "all": totals(rows), "low_p": low_p(rows),
           "by_rule": {rule: totals([r for r in rows if r["rule"] == rule]) for rule in RULES},
           "limit_passed_by": [{"rule": r["rule"], "currency": r["currency"], **r["halves"]}
                               for r in rows if r.get("halves", {}).get("passed")]}
    if options.get("rows"):
        out["rows"] = rows
    if options.get("sims"):
        sims = shuffled_markets(logs, middle, options["sims"], options.get("seed", 1), cost, began + 500)
        out["shuffled_markets"] = {"count": len(sims)}
        for key, real in ratios(out["all"]).items():
            ordered = sorted(s[key] for s in sims)
            out["shuffled_markets"][key] = {
                "real": real, "mean": sum(ordered) / len(ordered),
                "middle_95_percent": [ordered[int(0.025 * len(ordered))], ordered[int(0.975 * len(ordered))]],
                "share_at_or_above_real": sum(v >= real for v in ordered) / len(ordered)}
    out["seconds"] = round(time.time() - began, 1)
    return out


def table():
    """Longest losing streak to plan for: the even-odds one and the one-in-twenty one."""
    return [{"win_rate": win, "trades": n,
             "even_odds": max(k for k in range(n + 1) if k == 0 or coin_tail(n, 1 - win, k) >= 0.5),
             "one_in_twenty": limit(n, 1 - win)}
            for win in (0.3, 0.4, 0.5, 0.6, 0.7) for n in (50, 100, 250, 500, 1000)]


def selftest():
    """Compare the formulas with every possible sequence of up to 12 trades."""
    checked = 0
    for n in range(1, 13):
        sequences = [(sum(s), streaks(s)) for s in product((0, 1), repeat=n)]
        for lost in range(n + 1):
            chosen, tail = [runs for total, runs in sequences if total == lost], shuffled_tail(n, lost)
            for k in range(1, lost + 1):
                seen = sum(max(runs) >= k for runs in chosen) / len(chosen)
                count = sum(sum(run >= k for run in runs) for runs in chosen) / len(chosen)
                assert abs(tail[k] - seen) < 1e-12 and abs(shuffled_count(n, lost, k) - count) < 1e-12
                checked += 2
        for k in range(1, n + 1):
            for q in (0.3, 0.6):
                exact = sum(q ** total * (1 - q) ** (n - total) for total, runs in sequences if max(runs, default=0) >= k)
                assert abs(coin_tail(n, q, k) - exact) < 1e-12
                checked += 1
    return {"checked": checked, "seven_losses_in_100_at_60_percent": coin_tail(100, 0.6, 7)}


def rounded(value):
    if isinstance(value, float):
        return round(value, 4)
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    return [rounded(v) for v in value] if isinstance(value, (list, tuple)) else value


def read_options(words):
    """Turn key=value words into options: numbers and true are read as such, the rest is text."""
    options = {}
    for word in words:
        key, _, value = word.lstrip("-").partition("=")
        try:
            options[key] = json.loads(value)
        except ValueError:
            options[key] = value
    return options


if __name__ == "__main__":
    options = read_options(sys.argv[1:])
    mode = options.get("mode", "study")
    if "help" in options or "h" in options:
        print(__doc__)
    else:
        result = selftest() if mode == "selftest" else table() if mode == "table" else study(options)
        print(json.dumps(rounded(result), indent=1))
