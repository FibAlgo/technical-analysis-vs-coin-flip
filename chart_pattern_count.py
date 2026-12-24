"""What did a currency do after a chart pattern breakout?

The count behind https://fibalgo.com/education/chart-patterns-cheat-sheet
It downloads the Federal Reserve's daily noon FX rates (H.10), builds causal zig-zag pivots
(no look-ahead), scans 14 chart pattern families, and compares the results with 2,000 markets
in which a single daily coin flip decides whether all currencies keep or reverse that day's move.
Runs on Python 3.8 or later with nothing to install.

    python chart_pattern_count.py                  main count (K=5 + flags, 2,000 coin markets)
    python chart_pattern_count.py k=3              smaller swings (K=3)
    python chart_pattern_count.py k=8              larger swings (K=8)
    python chart_pattern_count.py k=all            all three swing scales (K=3, 5, 8)
    python chart_pattern_count.py era=yes          also print 1974-1998 vs 1999-2026 splits
    python chart_pattern_count.py coins=200        quicker run with rougher coin ranges
    python chart_pattern_count.py to=2027-06-30    newer data; default stops on 18 December 2026
    python chart_pattern_count.py selftest         verifies every rule, mirror and zero look-ahead

These definitions were written down before the first count:
  Prices    Natural log of daily noon FX rates scaled by 10^9 and rounded to integers, so ties
            and exact mirror symmetries hold identically on every machine.
  Typical   Mean of the previous 250 absolute daily log changes, ending on day t. Days 0..249
            warm up the average and produce no pivots or signals.
  Pivots    Causal zig-zag: a candidate high is confirmed on day t when price falls by at least
            K typical days from it; a candidate low is confirmed when price rises by K typical
            days. Main scale K=5; sensitivity checks K=3 and K=8. No pivot is used before its
            confirmation day.
  Height h  Highest pivot minus lowest pivot in the pattern (for double top/bottom: the two
            peaks/troughs and the swing between them; for flags: pole size; for cup & handle:
            rim to cup bottom). "Flat" or "equal" means difference <= h / 5.
  Duration  D = last pivot index minus first pivot index. Breakouts must occur within
            [confirm, confirm + D]. Earlier cancellation beyond the opposite side voids the setup.
  Dedup     Two signals of the same currency, pattern and direction less than 5 trading days
            apart count once (for two-line breakout direction, regardless of direction).
  Questions (1) 20 trading days after the breakout close, is price in the signal direction?
            (2) Within 250 trading days, does a close reach the measured target (entry +/- h)
                before the stop (the last opposite pivot)? Unresolved cases are excluded.
            (3) For the six two-line patterns with a textbook bias, did price break out the
                expected way?

Rates: Board of Governors of the Federal Reserve System, Foreign Exchange Rates, H.10.
Calculations by FibAlgo.
"""
import io
import itertools
import math
import random
import re
import sys
import urllib.request
import zipfile

URL = "https://www.federalreserve.gov/releases/h10/data/FRB_h10_xml.zip"
FIRST = {
    "UK": ("GBPUSD", "1974-01-02"), "JA": ("USDJPY", "1974-01-02"), "SZ": ("USDCHF", "1974-01-02"),
    "CA": ("USDCAD", "1974-01-02"), "AL": ("AUDUSD", "1984-01-03"), "NZ": ("NZDUSD", "1985-04-01"),
    "SD": ("USDSEK", "1993-01-04"), "NO": ("USDNOK", "1993-01-04"), "EU": ("EURUSD", "1999-01-04"),
}
SCALE = 10**9
NAMES = [
    ("head_and_shoulders", "Head & shoulders (both)"),
    ("double_top_bottom", "Double top & bottom"),
    ("triple_top_bottom", "Triple top & bottom"),
    ("ascending_triangle", "Ascending triangle"),
    ("descending_triangle", "Descending triangle"),
    ("symmetrical_triangle", "Symmetrical triangle"),
    ("rectangle", "Rectangle"),
    ("rising_wedge", "Rising wedge"),
    ("falling_wedge", "Falling wedge"),
    ("rising_channel", "Rising channel"),
    ("falling_channel", "Falling channel"),
    ("broadening", "Broadening"),
    ("cup_and_handle", "Cup & handle (both)"),
    ("flag_pennant", "Flag & pennant (both)"),
]
NO_BIAS = {"rising_channel", "falling_channel", "broadening"}
BRK_NAMES = [
    ("ascending_triangle", "Ascending triangle (up)"),
    ("descending_triangle", "Descending triangle (down)"),
    ("symmetrical_triangle", "Symmetrical triangle (trend)"),
    ("rectangle", "Rectangle (trend)"),
    ("rising_wedge", "Rising wedge (down)"),
    ("falling_wedge", "Falling wedge (up)"),
]


def load(to):
    req = urllib.request.Request(URL, headers={"User-Agent": "chart_pattern_count.py (+https://fibalgo.com)"})
    with urllib.request.urlopen(req, timeout=120) as answer:
        raw = zipfile.ZipFile(io.BytesIO(answer.read())).read("H10_data.xml").decode()
    rates = {}
    for block in re.split(r"<(?:\w+:)?Series\b", raw)[1:]:
        m = re.search(r'SERIES_NAME="RXI(?:\$US)?_N\.B\.(\w\w)"', block[:block.index(">")])
        if m and m.group(1) in FIRST:
            pair, first = FIRST[m.group(1)]
            days = [dict(re.findall(r'(\w+)="([^"]*)"', d)) for d in re.findall(r"<(?:\w+:)?Obs\b([^>]*)>", block)]
            rates[pair] = sorted(
                (d["TIME_PERIOD"], float(d["OBS_VALUE"]))
                for d in days
                if d.get("OBS_STATUS") == "A" and first <= d["TIME_PERIOD"] <= to
            )
    return rates


def typical_sums(y):
    n = len(y)
    d = [0] * n
    if n <= 250:
        return d
    s = sum(abs(y[j] - y[j - 1]) for j in range(1, 251))
    d[250] = s
    for j in range(251, n):
        s += abs(y[j] - y[j - 1]) - abs(y[j - 250] - y[j - 251])
        d[j] = s
    return d


def thresholds(d_sum, k):
    return [(k * x + 249) // 250 if x > 0 else -1 for x in d_sum]


def find_pivots(y, thr):
    n = len(y)
    if n <= 250:
        return []
    pivs = []
    mode = 0
    hi_idx = lo_idx = ext_idx = 250
    hi_val = lo_val = ext_val = y[250]
    for t in range(251, n):
        yt = y[t]
        th = thr[t]
        if mode == 1:
            if yt > ext_val:
                ext_val, ext_idx = yt, t
            elif th >= 0 and ext_val - yt >= th:
                pivs.append((ext_idx, ext_val, 1, t))
                mode, ext_idx, ext_val = -1, t, yt
        elif mode == -1:
            if yt < ext_val:
                ext_val, ext_idx = yt, t
            elif th >= 0 and yt - ext_val >= th:
                pivs.append((ext_idx, ext_val, -1, t))
                mode, ext_idx, ext_val = 1, t, yt
        else:
            if yt > hi_val:
                hi_val, hi_idx = yt, t
            if yt < lo_val:
                lo_val, lo_idx = yt, t
            if th >= 0:
                dh = hi_val - yt
                dl = yt - lo_val
                if dh >= th and (dl < th or dh >= dl):
                    pivs.append((hi_idx, hi_val, 1, t))
                    mode, ext_idx, ext_val = -1, t, yt
                elif dl >= th:
                    pivs.append((lo_idx, lo_val, -1, t))
                    mode, ext_idx, ext_val = 1, t, yt
    return pivs


def scan_pivots(y, pivs):
    n, m = len(y), len(pivs)
    sigs, brks = [], []

    # 1. Head and shoulders / inverse head and shoulders
    for i in range(m - 4):
        q0, q1, q2, q3, q4 = pivs[i], pivs[i + 1], pivs[i + 2], pivs[i + 3], pivs[i + 4]
        sgn = q0[2]
        t1, p1 = q0[0], sgn * q0[1]
        tv1, v1 = q1[0], sgn * q1[1]
        t2, p2 = q2[0], sgn * q2[1]
        tv2, v2 = q3[0], sgn * q3[1]
        t3, p3, conf = q4[0], sgn * q4[1], q4[3]
        top = max(p1, p2, p3)
        bot = v1 if v1 <= v2 else v2
        h = top - bot
        if h <= 0 or 5 * (p2 - p1) < h or 5 * (p2 - p3) < h:
            continue
        if 4 * abs(p1 - p3) > h or 4 * abs(v1 - v2) > h:
            continue
        left, right = t2 - t1, t3 - t2
        if 2 * max(left, right) > 5 * min(left, right):
            continue
        if any(sgn * y[s] > p2 for s in range(t3 + 1, conf)):
            continue
        dt_v, dv = tv2 - tv1, v2 - v1
        for t in range(conf, min(conf + (t3 - t1) + 1, n)):
            yt = sgn * y[t]
            if yt > p2:
                break
            rhs = dv * (t - tv1)
            if (yt - v1) * dt_v < rhs and (p3 - v1) * dt_v > rhs:
                sigs.append(("head_and_shoulders", -sgn, t, h, q4[1], t1))
                break

    # 2. Double top / double bottom
    for i in range(m - 3):
        q0, q1, q2, q3 = pivs[i], pivs[i + 1], pivs[i + 2], pivs[i + 3]
        sgn = -q0[2]
        v0 = sgn * q0[1]
        t1, p1 = q1[0], sgn * q1[1]
        v1 = sgn * q2[1]
        t2, p2, conf = q3[0], sgn * q3[1], q3[3]
        top = p1 if p1 >= p2 else p2
        h = top - v1
        if h <= 0 or v0 > v1 or 5 * abs(p1 - p2) > h:
            continue
        if any(sgn * y[s] > top for s in range(t2 + 1, conf)):
            continue
        for t in range(conf, min(conf + (t2 - t1) + 1, n)):
            yt = sgn * y[t]
            if yt > top:
                break
            if yt < v1:
                sigs.append(("double_top_bottom", -sgn, t, h, q3[1], t1))
                break

    # 3. Triple top / triple bottom
    for i in range(m - 4):
        q0, q1, q2, q3, q4 = pivs[i], pivs[i + 1], pivs[i + 2], pivs[i + 3], pivs[i + 4]
        sgn = q0[2]
        t1, p1 = q0[0], sgn * q0[1]
        v1 = sgn * q1[1]
        p2 = sgn * q2[1]
        v2 = sgn * q3[1]
        t3, p3, conf = q4[0], sgn * q4[1], q4[3]
        top = max(p1, p2, p3)
        bot = v1 if v1 <= v2 else v2
        h = top - bot
        if h <= 0 or 5 * (top - min(p1, p2, p3)) > h or 5 * abs(v1 - v2) > h:
            continue
        if any(sgn * y[s] > top for s in range(t3 + 1, conf)):
            continue
        for t in range(conf, min(conf + (t3 - t1) + 1, n)):
            yt = sgn * y[t]
            if yt > top:
                break
            if yt < bot:
                sigs.append(("triple_top_bottom", -sgn, t, h, q4[1], t1))
                break

    # 4. Cup and handle / inverted cup and handle
    for i in range(m - 3):
        q0, q1, q2, q3 = pivs[i], pivs[i + 1], pivs[i + 2], pivs[i + 3]
        sgn = q0[2]
        t1, p1 = q0[0], sgn * q0[1]
        tv1, v1 = q1[0], sgn * q1[1]
        t2, p2 = q2[0], sgn * q2[1]
        tv2, v2, conf = q3[0], sgn * q3[1], q3[3]
        cup_len = t2 - t1
        if cup_len < 35 or not (cup_len <= 3 * (tv1 - t1) <= 2 * cup_len):
            continue
        top = p1 if p1 >= p2 else p2
        h = top - v1
        if h <= 0 or 5 * abs(p1 - p2) > h or 2 * (p2 - v2) > h:
            continue
        if any(sgn * y[s] < v2 for s in range(tv2 + 1, conf)):
            continue
        for t in range(conf, min(conf + (tv2 - t1) + 1, n)):
            yt = sgn * y[t]
            if yt < v2:
                break
            if yt > top:
                sigs.append(("cup_and_handle", sgn, t, h, q3[1], t1))
                break

    # 5. Two-line eight shapes
    for i in range(m - 3):
        q0, q1, q2, q3 = pivs[i], pivs[i + 1], pivs[i + 2], pivs[i + 3]
        P1, V1, P2, V2 = (q0, q1, q2, q3) if q0[2] == 1 else (q1, q0, q3, q2)
        t_start, t_end, conf = q0[0], q3[0], q3[3]
        p1v, p2v, v1v, v2v = P1[1], P2[1], V1[1], V2[1]
        h = max(p1v, p2v) - min(v1v, v2v)
        if h <= 0:
            continue
        du, dl = p2v - p1v, v2v - v1v
        u_dir = 1 if 5 * du > h else (-1 if -5 * du > h else 0)
        l_dir = 1 if 5 * dl > h else (-1 if -5 * dl > h else 0)
        if (u_dir == 1 and l_dir == 0) or (u_dir == 0 and l_dir == -1):
            continue
        p1t, v1t = P1[0], V1[0]
        dt_u, dt_l = P2[0] - p1t, V2[0] - v1t
        ws = (p1v * dt_u + du * (t_start - p1t)) * dt_l - (v1v * dt_l + dl * (t_start - v1t)) * dt_u
        we = (p1v * dt_u + du * (t_end - p1t)) * dt_l - (v1v * dt_l + dl * (t_end - v1t)) * dt_u
        if ws <= 0 or we <= 0:
            continue
        if u_dir == 1 and l_dir == -1:
            name, exp = "broadening", 0
        elif u_dir == 0 and l_dir == 0:
            if i == 0:
                continue
            name, exp = "rectangle", q0[2]
        elif u_dir == 0 and l_dir == 1:
            name, exp = "ascending_triangle", 1
        elif u_dir == -1 and l_dir == 0:
            name, exp = "descending_triangle", -1
        elif u_dir == -1 and l_dir == 1:
            if i == 0:
                continue
            name, exp = "symmetrical_triangle", q0[2]
        elif u_dir == 1 and l_dir == 1:
            if 3 * we <= 2 * ws:
                name, exp = "rising_wedge", -1
            elif 2 * we <= 3 * ws:
                name, exp = "rising_channel", 0
            else:
                continue
        else:
            if 3 * we <= 2 * ws:
                name, exp = "falling_wedge", 1
            elif 2 * we <= 3 * ws:
                name, exp = "falling_channel", 0
            else:
                continue
        for t in range(conf, min(conf + (t_end - t_start) + 1, n)):
            wt = (p1v * dt_u + du * (t - p1t)) * dt_l - (v1v * dt_l + dl * (t - v1t)) * dt_u
            if wt <= 0:
                break
            yt = y[t]
            above = (yt - p1v) * dt_u > du * (t - p1t)
            below = (yt - v1v) * dt_l < dl * (t - v1t)
            if above or below:
                brk = 1 if above else -1
                if exp != 0:
                    brks.append((name, exp, brk, t, t_start))
                    if brk == exp:
                        sigs.append((name, brk, t, h, V2[1] if brk == 1 else P2[1], t_start))
                else:
                    sigs.append((name, brk, t, h, V2[1] if brk == 1 else P2[1], t_start))
                break

    return sigs, brks


def scan_flags(y, thr8):
    n, sigs = len(y), []
    for p in range(250, n - 6):
        th = thr8[p]
        if th < 0:
            continue
        yp, yn = y[p], y[p + 1]
        if yn <= yp:
            win = y[p - 10:p]
            lo = min(win)
            pole = yp - lo
            if pole >= th:
                s_off = win.index(lo)
                if s_off == 9 or max(win[s_off + 1:]) <= yp:
                    min_f = yp
                    for k in range(p + 1, min(p + 17, n)):
                        yk = y[k]
                        if yk > yp:
                            if 5 <= k - 1 - p <= 15:
                                sigs.append(("flag_pennant", 1, k, pole, min_f, p - 10 + s_off))
                            break
                        if 2 * (yp - yk) > pole:
                            break
                        if yk < min_f:
                            min_f = yk
        if yn >= yp:
            win = y[p - 10:p]
            hi = max(win)
            pole = hi - yp
            if pole >= th:
                s_off = win.index(hi)
                if s_off == 9 or min(win[s_off + 1:]) >= yp:
                    max_f = yp
                    for k in range(p + 1, min(p + 17, n)):
                        yk = y[k]
                        if yk < yp:
                            if 5 <= k - 1 - p <= 15:
                                sigs.append(("flag_pennant", -1, k, pole, max_f, p - 10 + s_off))
                            break
                        if 2 * (yk - yp) > pole:
                            break
                        if yk > max_f:
                            max_f = yk
    return sigs


def score_pair(y, sigs, brks, cut_idx=None, rr_out=None):
    sigs.sort(key=lambda x: (x[0], x[1], x[2], x[5]))
    out_s, era_s, last = {}, [{}, {}], {}
    n = len(y)
    for name, side, t, h, stop_v, _ in sigs:
        key = (name, side)
        if key in last and t - last[key] < 5:
            continue
        last[key] = t
        st = out_s.setdefault(name, [0, 0, 0, 0, 0, 0, 0])
        st[0] += 1
        es = None
        if cut_idx is not None:
            es = era_s[0 if t < cut_idx else 1].setdefault(name, [0, 0, 0, 0, 0])
            es[0] += 1
        if t + 20 < n:
            mv = (y[t + 20] - y[t]) * side
            if mv > 0:
                st[1] += 1
                if es is not None:
                    es[1] += 1
            elif mv < 0:
                st[2] += 1
                if es is not None:
                    es[2] += 1
        entry = y[t]
        stop_dist = (entry - stop_v) * side
        if stop_dist > 0:
            if rr_out is not None:
                rr_out.setdefault(name, []).append(h / stop_dist)
            target = entry + side * h
            hit = 0
            for u in range(t + 1, min(t + 251, n)):
                yu = y[u]
                if (yu - target) * side >= 0:
                    hit = 1
                    break
                if (stop_v - yu) * side >= 0:
                    hit = -1
                    break
            if hit == 1:
                st[3] += 1
                if es is not None:
                    es[3] += 1
            elif hit == -1:
                st[4] += 1
                if es is not None:
                    es[4] += 1
            else:
                st[5] += 1
        else:
            st[6] += 1

    brks.sort(key=lambda x: (x[0], x[3], x[4]))
    out_b, last_b = {}, {}
    for name, exp, brk, t, _ in brks:
        if name in last_b and t - last_b[name] < 5:
            continue
        last_b[name] = t
        st = out_b.setdefault(name, [0, 0])
        st[0 if brk == exp else 1] += 1
    return out_s, out_b, era_s


def pct(a, b):
    return 100.0 * a / (a + b) if a + b else None


def band(values):
    clean = sorted(v for v in values if v is not None)
    return clean[round(0.025 * (len(clean) - 1))], clean[round(0.975 * (len(clean) - 1))]


def study(q):
    rates = load(q["to"])
    pairs = sorted(rates)
    ys = {p: [round(SCALE * math.log(v)) for _, v in rates[p]] for p in pairs}
    ds = {p: typical_sums(ys[p]) for p in pairs}
    ks = (3, 5, 8) if q["k"] == "all" else (int(q["k"]),)
    thrs = {k: {p: thresholds(ds[p], k) for p in pairs} for k in ks}
    thr8 = {p: thresholds(ds[p], 8) for p in pairs}
    want_era = q["era"] == "yes"
    cut_idx = {p: sum(1 for d, _ in rates[p] if d <= "1998-12-31") for p in pairs} if want_era else {}
    every = sorted({d for rows in rates.values() for d, _ in rows})
    place = {d: i for i, d in enumerate(every)}
    moves = {p: [(ys[p][i] - ys[p][i - 1], place[rates[p][i][0]]) for i in range(1, len(rates[p]))] for p in pairs}

    def run_market(y_dict, record_rr=False):
        out_s = {k: {} for k in ks}
        out_b = {k: {} for k in ks}
        out_e = {k: [{}, {}] for k in ks} if want_era else None
        rrs = {k: {} for k in ks} if record_rr else None
        for p in pairs:
            y = y_dict[p]
            f_sigs = scan_flags(y, thr8[p]) if 5 in ks else []
            for k in ks:
                sigs, brks = scan_pivots(y, find_pivots(y, thrs[k][p]))
                if k == 5:
                    sigs.extend(f_sigs)
                os_, ob_, oe_ = score_pair(y, sigs, brks, cut_idx[p] if want_era else None, rrs[k] if record_rr else None)
                for nm, v in os_.items():
                    cur = out_s[k].setdefault(nm, [0] * 7)
                    for j in range(7):
                        cur[j] += v[j]
                for nm, v in ob_.items():
                    cur = out_b[k].setdefault(nm, [0, 0])
                    cur[0] += v[0]
                    cur[1] += v[1]
                if want_era:
                    for era in (0, 1):
                        for nm, v in oe_[era].items():
                            cur = out_e[k][era].setdefault(nm, [0] * 5)
                            for j in range(5):
                                cur[j] += v[j]
        return out_s, out_b, out_e, rrs

    real_s, real_b, real_e, real_rr = run_market(ys, record_rr=True)
    wanted = int(q["coins"])
    rng = random.Random(int(q["seed"]))
    luck_s = {k: [] for k in ks}
    luck_b = {k: [] for k in ks}
    luck_e = {k: ([], []) for k in ks} if want_era else None
    for n_i in range(wanted):
        if sys.stderr.isatty():
            print(f"\r{n_i} of {wanted} coin markets", end="", file=sys.stderr)
        flip = [rng.choice((-1, 1)) for _ in every]
        y_coin = {p: [0, *itertools.accumulate(dx * flip[j] for dx, j in moves[p])] for p in pairs}
        cs, cb, ce, _ = run_market(y_coin)
        for k in ks:
            luck_s[k].append(cs[k])
            luck_b[k].append(cb[k])
            if want_era:
                luck_e[k][0].append(ce[k][0])
                luck_e[k][1].append(ce[k][1])
    if sys.stderr.isatty():
        print("\r" + " " * 40 + "\r", end="", file=sys.stderr)

    total_days = sum(len(v) for v in rates.values())
    print(f"{total_days:,} daily rates of {len(rates)} currencies until {every[-1]}, {wanted:,} coin markets\n")

    for k in ks:
        active = [(nm, lbl) for nm, lbl in NAMES if k == 5 or nm != "flag_pennant"]
        print(f"=== K = {k} ===")
        print(f"{'Pattern':<26}{'Cases':>6}  {'20d':>6} {'Coin (95%)':>14}   {'T/S':>6} {'Coin (95%)':>14}  {'h/stop':>6}")
        out20_c, outts_c = [0] * wanted, [0] * wanted
        out20_r = outts_r = 0
        for nm, lbl in active:
            v = real_s[k].get(nm, [0] * 7)
            p20, pts = pct(v[1], v[2]), pct(v[3], v[4])
            c20 = [pct(ls[nm][1], ls[nm][2]) if nm in ls else None for ls in luck_s[k]]
            cts = [pct(ls[nm][3], ls[nm][4]) if nm in ls else None for ls in luck_s[k]]
            lo20, hi20 = band(c20)
            lots, hits = band(cts)
            o20 = p20 is not None and not (lo20 <= p20 <= hi20)
            ots = pts is not None and not (lots <= pts <= hits)
            out20_r += int(o20)
            outts_r += int(ots)
            for i, x in enumerate(c20):
                if x is not None and not (lo20 <= x <= hi20):
                    out20_c[i] += 1
            for i, x in enumerate(cts):
                if x is not None and not (lots <= x <= hits):
                    outts_c[i] += 1
            rrs = sorted(real_rr[k].get(nm, []))
            med = f"{rrs[len(rrs) // 2]:.2f}x" if rrs else "n/a"
            print(f"{lbl:<26}{v[0]:>6,}  {p20:5.1f}% {lo20:5.1f}–{hi20:5.1f}%{'*' if o20 else ' '}  "
                  f"{pts:5.1f}% {lots:5.1f}–{hits:5.1f}%{'*' if ots else ' '}  {med:>6}")
        for lbl, nlist in [
            ("Expected-direction only", [nm for nm, _ in active if nm not in NO_BIAS]),
            ("All together", [nm for nm, _ in active]),
        ]:
            seen = sum(real_s[k].get(nm, [0] * 7)[0] for nm in nlist)
            r1 = sum(real_s[k].get(nm, [0] * 7)[1] for nm in nlist)
            w1 = sum(real_s[k].get(nm, [0] * 7)[2] for nm in nlist)
            r2 = sum(real_s[k].get(nm, [0] * 7)[3] for nm in nlist)
            w2 = sum(real_s[k].get(nm, [0] * 7)[4] for nm in nlist)
            p20, pts = pct(r1, w1), pct(r2, w2)
            lo20, hi20 = band(pct(sum(ls.get(nm, [0] * 7)[1] for nm in nlist), sum(ls.get(nm, [0] * 7)[2] for nm in nlist)) for ls in luck_s[k])
            lots, hits = band(pct(sum(ls.get(nm, [0] * 7)[3] for nm in nlist), sum(ls.get(nm, [0] * 7)[4] for nm in nlist)) for ls in luck_s[k])
            print(f"{lbl:<26}{seen:>6,}  {p20:5.1f}% {lo20:5.1f}–{hi20:5.1f}%{'*' if not (lo20 <= p20 <= hi20) else ' '}  "
                  f"{pts:5.1f}% {lots:5.1f}–{hits:5.1f}%{'*' if not (lots <= pts <= hits) else ' '}")
        print(f"Outside coin range: 20d {out20_r}/{len(active)} (coin avg {sum(out20_c) / wanted:.2f}), "
              f"T/S {outts_r}/{len(active)} (coin avg {sum(outts_c) / wanted:.2f})\n")

        print(f"Two-line breakouts (K = {k}):")
        for nm, lbl in BRK_NAMES:
            rv = real_b[k].get(nm, [0, 0])
            p = pct(rv[0], rv[1])
            lo, hi = band(pct(lb[nm][0], lb[nm][1]) if nm in lb else None for lb in luck_b[k])
            print(f"  {lbl:<30}{rv[0]:>4}/{rv[0] + rv[1]:<4}  {p:5.1f}%  Coin {lo:5.1f}–{hi:5.1f}%{'*' if not (lo <= p <= hi) else ''}")
        print()

        if want_era:
            print(f"Era split (K = {k}):")
            n_exp = [nm for nm, _ in active if nm not in NO_BIAS]
            n_all = [nm for nm, _ in active]
            for era_i, elbl in ((0, "1974-1998"), (1, "1999-2026")):
                for lbl, nlist in (("expected-dir", n_exp), ("all", n_all)):
                    seen = sum(real_e[k][era_i].get(nm, [0] * 5)[0] for nm in nlist)
                    p20 = pct(sum(real_e[k][era_i].get(nm, [0] * 5)[1] for nm in nlist), sum(real_e[k][era_i].get(nm, [0] * 5)[2] for nm in nlist))
                    pts = pct(sum(real_e[k][era_i].get(nm, [0] * 5)[3] for nm in nlist), sum(real_e[k][era_i].get(nm, [0] * 5)[4] for nm in nlist))
                    lo20, hi20 = band(pct(sum(le.get(nm, [0] * 5)[1] for nm in nlist), sum(le.get(nm, [0] * 5)[2] for nm in nlist)) for le in luck_e[k][era_i])
                    lots, hits = band(pct(sum(le.get(nm, [0] * 5)[3] for nm in nlist), sum(le.get(nm, [0] * 5)[4] for nm in nlist)) for le in luck_e[k][era_i])
                    print(f"  {elbl} {lbl:<13}{seen:>5,}  20d {p20:5.1f}% ({lo20:4.1f}–{hi20:4.1f}%)  T/S {pts:5.1f}% ({lots:4.1f}–{hits:4.1f}%)")
            print()


def selftest():
    def make_series(pts):
        y = [0]
        for i in range(1, 251):
            y.append(y[-1] + (10**7 if i % 2 == 1 else -10**7))
        cur_t, cur_v = 250, y[250]
        for nt, nv in pts:
            nv_i = int(round(nv * SCALE))
            steps = nt - cur_t
            for s in range(1, steps + 1):
                y.append(cur_v + (nv_i - cur_v) * s // steps)
            cur_t, cur_v = nt, nv_i
        return y

    def run_one(pts, k=5):
        y = make_series(pts)
        d = typical_sums(y)
        p = find_pivots(y, thresholds(d, k))
        s, b = scan_pivots(y, p)
        s.extend(scan_flags(y, thresholds(d, 8)))
        return y, p, s, b

    mirror = {
        "ascending_triangle": "descending_triangle", "descending_triangle": "ascending_triangle",
        "rising_wedge": "falling_wedge", "falling_wedge": "rising_wedge",
        "rising_channel": "falling_channel", "falling_channel": "rising_channel",
    }
    cases = [
        ("head_and_shoulders", -1, [(260, 0.10), (270, 0.00), (282, 0.18), (294, 0.01), (305, 0.10), (320, -0.05), (345, -0.10)]),
        ("double_top_bottom", -1, [(260, -0.08), (272, 0.10), (284, 0.00), (296, 0.10), (312, -0.05), (340, -0.12)]),
        ("triple_top_bottom", -1, [(260, 0.10), (270, 0.00), (280, 0.10), (290, 0.00), (300, 0.10), (315, -0.05), (340, -0.10)]),
        ("ascending_triangle", 1, [(260, 0.10), (270, -0.02), (280, 0.10), (290, 0.03), (302, 0.15), (330, 0.20)]),
        ("rising_wedge", -1, [(260, 0.10), (270, -0.06), (282, 0.16), (292, 0.06), (302, 0.14), (315, -0.05), (340, -0.10)]),
        ("rising_channel", 1, [(260, 0.10), (270, 0.00), (280, 0.20), (290, 0.10), (305, 0.35), (330, 0.40)]),
        ("rectangle", 1, [(260, -0.10), (270, 0.10), (280, 0.00), (290, 0.10), (300, 0.00), (315, 0.16), (340, 0.20)]),
        ("symmetrical_triangle", 1, [(260, -0.15), (270, 0.20), (280, -0.10), (290, 0.12), (300, -0.02), (312, 0.22), (340, 0.25)]),
        ("broadening", 1, [(260, 0.08), (270, -0.02), (280, 0.14), (290, -0.08), (305, 0.25), (330, 0.30)]),
        ("cup_and_handle", 1, [(260, 0.12), (285, -0.08), (310, 0.12), (320, 0.04), (335, 0.16), (360, 0.22)]),
        ("flag_pennant", 1, [(255, 0.10), (263, 0.07), (264, 0.12), (290, 0.15)]),
    ]
    failed = []
    for name, side, pts in cases:
        y, _, s, _ = run_one(pts)
        hit = [x[2] for x in s if x[0] == name and x[1] == side]
        ym = [-v for v in y]
        dm = typical_sums(ym)
        sm, _ = scan_pivots(ym, find_pivots(ym, thresholds(dm, 5)))
        sm.extend(scan_flags(ym, thresholds(dm, 8)))
        mhit = [x[2] for x in sm if x[0] == mirror.get(name, name) and x[1] == -side]
        if not hit or not mhit or hit[0] != mhit[0]:
            failed.append(f"{name} mirror")
        # Zero look-ahead: truncating right after the signal day keeps the exact same signal
        if hit:
            cut = hit[0] + 1
            yc = y[:cut]
            dc = typical_sums(yc)
            sc, _ = scan_pivots(yc, find_pivots(yc, thresholds(dc, 5)))
            sc.extend(scan_flags(yc, thresholds(dc, 8)))
            if hit[0] not in [x[2] for x in sc if x[0] == name and x[1] == side]:
                failed.append(f"{name} lookahead")

    # Near-miss: flag breaks in 3 days (< 5) -> must not count
    _, _, sf, _ = run_one([(255, 0.10), (258, 0.08), (259, 0.12), (285, 0.15)])
    if any(x[0] == "flag_pennant" for x in sf):
        failed.append("flag_too_short")
    # Near-miss: H&S cancelled by new high above head before neckline break
    _, _, sh, _ = run_one([(260, 0.10), (270, 0.00), (282, 0.18), (294, 0.01), (305, 0.10), (313, 0.22), (325, -0.05)])
    if any(x[0] == "head_and_shoulders" for x in sh):
        failed.append("hs_cancelled")
    return failed


def main(args):
    if args == ["selftest"]:
        failed = selftest()
        print("Failed: " + ", ".join(failed) if failed else "All checks passed")
        return 1 if failed else 0
    q = {"to": "2026-12-18", "coins": "2000", "seed": "1", "k": "5", "era": "no"}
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
