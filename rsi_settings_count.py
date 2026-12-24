"""Do any RSI settings beat a coin flip, and does the past winner hold up out of sample?

The count behind https://fibalgo.com/education/best-rsi-settings
Downloads daily rates of nine currencies against the US dollar (Federal Reserve H.10 or ECB),
tests 30 RSI period/threshold settings (plus RSI(2) 95/5, 200-day SMA filters, 40/60 trend bands
and Connors RSI(2) 5-SMA exits), checks whether in-sample winners stay ahead out of sample,
and records where actual 21-bar price peaks and troughs sit on the RSI(14) scale — all compared
with coin-flip markets that keep each day's move size and flip daily direction across currencies.

Runs on Python 3.8+ with standard library only. You may use, change and share it.

    python rsi_settings_count.py                 Fed H.10, 1,000 coin-flip markets
    python rsi_settings_count.py source=ecb      ECB rates since 1999 instead of Fed H.10
    python rsi_settings_count.py to=2027-06-30   end date (default 2026-12-18)
    python rsi_settings_count.py markets=200     fewer coin-flip markets (faster)
    python rsi_settings_count.py processes=4     parallel worker count
    python rsi_settings_count.py test            self-test fast vs slow reference on synthetic data

Rates: Board of Governors of the Federal Reserve System, H.10; European Central Bank, euro
reference rates. Calculations by FibAlgo.
"""
import csv
import io
import json
import math
import multiprocessing
import os
import random
import re
import sys
import urllib.request
import zipfile
from bisect import bisect_left
from collections import deque
from itertools import accumulate

FED = "https://www.federalreserve.gov/releases/h10/data/FRB_h10_xml.zip"
ECB = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-hist.zip"
FIRST = {
    "UK": ("GBPUSD", "1974-01-02"), "JA": ("USDJPY", "1974-01-02"),
    "SZ": ("USDCHF", "1974-01-02"), "CA": ("USDCAD", "1974-01-02"),
    "AL": ("AUDUSD", "1984-01-03"), "NZ": ("NZDUSD", "1985-04-01"),
    "SD": ("USDSEK", "1993-01-04"), "NO": ("USDNOK", "1993-01-04"),
    "EU": ("EURUSD", "1999-01-04"),
}
PAIR_ORDER = ["GBPUSD", "USDJPY", "USDCHF", "USDCAD", "AUDUSD", "NZDUSD", "USDSEK", "USDNOK", "EURUSD"]

PERIODS = (2, 7, 9, 14, 21, 28)
BANDS = ((65, 35), (70, 30), (75, 25), (80, 20), (90, 10))
GRID = tuple((L, H, B) for L in PERIODS for (H, B) in BANDS)
EXTRA = ((2, 95, 5),)
ALL_CFG = GRID + EXTRA
CFG_INDEX = {c: i for i, c in enumerate(ALL_CFG)}
TREND_CFGS = ((14, 70, 30), (14, 80, 20), (7, 70, 30), (7, 80, 20), (9, 70, 30), (9, 80, 20), (2, 90, 10), (2, 95, 5))
TREND_IDXS = {CFG_INDEX[c]: ti for ti, c in enumerate(TREND_CFGS)}

WARM = 250
HORIZONS = (1, 5, 20)
BLOCKS = ((1975, 1984), (1985, 1994), (1995, 2004), (2005, 2014), (2015, 2026))
SB_PRE99 = (0, 1, 2, 3)
SB_POST99 = (4, 5, 6, 7)
SB_PRE13 = (4, 5)
SB_POST13 = (6, 7)
SB_BLOCKS = ((1,), (2,), (3, 4), (5, 6), (7,))
BASE = None


def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "rsi_settings_count.py (+https://fibalgo.com)"})
    with urllib.request.urlopen(req, timeout=180) as ans:
        return zipfile.ZipFile(io.BytesIO(ans.read()))


def load_fed(to):
    raw, rates = fetch(FED).read("H10_data.xml").decode(), {}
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


def load_ecb(to):
    arch, rates = fetch(ECB), {pair: [] for pair, _ in FIRST.values()}
    with arch.open(arch.namelist()[0]) as stream:
        for row in csv.DictReader(io.TextIOWrapper(stream, "utf-8"), skipinitialspace=True):
            row["EUR"] = "1"
            for pair in rates:
                base, quote = row[pair[:3]], row[pair[3:]]
                if row["Date"] <= to and base not in ("", "N/A") and quote not in ("", "N/A"):
                    rates[pair].append((row["Date"], float(quote) / float(base)))
    return {pair: sorted(days) for pair, days in rates.items()}


def yr_to_sb(y):
    if y <= 1974: return 0
    if y <= 1984: return 1
    if y <= 1994: return 2
    if y <= 1998: return 3
    if y <= 2004: return 4
    if y <= 2012: return 5
    if y <= 2014: return 6
    return 7


def yr_to_blk(y):
    if 1975 <= y <= 1984: return 0
    if 1985 <= y <= 1994: return 1
    if 1995 <= y <= 2004: return 2
    if 2005 <= y <= 2014: return 3
    if 2015 <= y <= 2026: return 4
    return -1


def spearman(xs, ys):
    m = len(xs)
    if m < 3: return None
    def ranks(vals):
        order = sorted(range(m), key=lambda k: vals[k])
        rk = [0.0] * m
        i = 0
        while i < m:
            j = i
            while j + 1 < m and vals[order[j + 1]] == vals[order[i]]: j += 1
            avg = 0.5 * (i + j) + 1.0
            for t in range(i, j + 1): rk[order[t]] = avg
            i = j + 1
        return rk
    rx, ry = ranks(xs), ranks(ys)
    mx, my = sum(rx) / m, sum(ry) / m
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    dx = math.sqrt(sum((a - mx) ** 2 for a in rx))
    dy = math.sqrt(sum((b - my) ** 2 for b in ry))
    return None if (dx == 0.0 or dy == 0.0) else (num / (dx * dy))


def score_cell(c):
    seen, right, wrong, cases, msum = c
    res = right + wrong
    return ((100.0 * right / res) if res else None, (100.0 * msum / cases) if cases else None, res, seen)


def add_cell(dst, src):
    dst[0] += src[0]; dst[1] += src[1]; dst[2] += src[2]; dst[3] += src[3]; dst[4] += src[4]


def sum_sbs(sb_list, idxs):
    c = [0, 0, 0, 0, 0.0]
    for s in idxs:
        src = sb_list[s]
        c[0] += src[0]; c[1] += src[1]; c[2] += src[2]; c[3] += src[3]; c[4] += src[4]
    return c


def _empty_cells(k):
    return [[0, 0, 0, 0, 0.0] for _ in range(k)]


def scan_period_bands(ch, n, L, store_arr):
    a = (L - 1.0) / L
    b = 1.0 / L
    u = sum(m for m in ch[:L] if m > 0) * b
    d = -sum(m for m in ch[:L] if m < 0) * b
    for k in range(L, WARM - 1):
        m = ch[k]
        if m > 0: u = u * a + m * b; d *= a
        elif m < 0: u *= a; d = d * a - m * b
        else: u *= a; d *= a

    s = u + d
    prev = 50.0 if s == 0.0 else (100.0 * u / s)
    arr = [50.0] * n if store_arr else None
    if store_arr: arr[WARM - 1] = prev

    a65, b65 = [], []
    a70, b70 = [], []
    a75, b75 = [], []
    a80, b80 = [], []
    a90, b90 = [], []
    a_ex, b_ex = [], []
    is_l2 = (L == 2)
    is_l14 = (L == 14)
    lo_cut = 40.0 if is_l14 else 35.0
    hi_cut = 60.0 if is_l14 else 65.0

    for i in range(WARM, n):
        m = ch[i - 1]
        if m > 0: u = u * a + m * b; d *= a
        elif m < 0: u *= a; d = d * a - m * b
        else: u *= a; d *= a
        s = u + d
        cur = 50.0 if s == 0.0 else (100.0 * u / s)
        if store_arr: arr[i] = cur

        if lo_cut < prev < hi_cut and lo_cut < cur < hi_cut:
            prev = cur
            continue

        if prev <= lo_cut or cur <= lo_cut:
            if is_l14 and prev <= 40.0 and cur > 40.0: a_ex.append((i, 1))
            if prev <= 35.0:
                if cur > 35.0: a65.append((i, 1))
            elif cur < 35.0: b65.append((i, 1))
            if prev == 35.0 and cur < 35.0: b65.append((i, 1))
            if prev <= 30.0 or cur <= 30.0:
                if prev <= 30.0:
                    if cur > 30.0: a70.append((i, 1))
                elif cur < 30.0: b70.append((i, 1))
                if prev == 30.0 and cur < 30.0: b70.append((i, 1))
                if prev <= 25.0 or cur <= 25.0:
                    if prev <= 25.0:
                        if cur > 25.0: a75.append((i, 1))
                    elif cur < 25.0: b75.append((i, 1))
                    if prev == 25.0 and cur < 25.0: b75.append((i, 1))
                    if prev <= 20.0 or cur <= 20.0:
                        if prev <= 20.0:
                            if cur > 20.0: a80.append((i, 1))
                        elif cur < 20.0: b80.append((i, 1))
                        if prev == 20.0 and cur < 20.0: b80.append((i, 1))
                        if prev <= 10.0 or cur <= 10.0:
                            if prev <= 10.0:
                                if cur > 10.0: a90.append((i, 1))
                            elif cur < 10.0: b90.append((i, 1))
                            if prev == 10.0 and cur < 10.0: b90.append((i, 1))
                            if is_l2 and (prev <= 5.0 or cur <= 5.0):
                                if prev <= 5.0:
                                    if cur > 5.0: a_ex.append((i, 1))
                                elif cur < 5.0: b_ex.append((i, 1))
                                if prev == 5.0 and cur < 5.0: b_ex.append((i, 1))

        if prev >= hi_cut or cur >= hi_cut:
            if is_l14 and prev >= 60.0 and cur < 60.0: a_ex.append((i, -1))
            if prev >= 65.0:
                if cur < 65.0: a65.append((i, -1))
            elif cur > 65.0: b65.append((i, -1))
            if prev == 65.0 and cur > 65.0: b65.append((i, -1))
            if prev >= 70.0 or cur >= 70.0:
                if prev >= 70.0:
                    if cur < 70.0: a70.append((i, -1))
                elif cur > 70.0: b70.append((i, -1))
                if prev == 70.0 and cur > 70.0: b70.append((i, -1))
                if prev >= 75.0 or cur >= 75.0:
                    if prev >= 75.0:
                        if cur < 75.0: a75.append((i, -1))
                    elif cur > 75.0: b75.append((i, -1))
                    if prev == 75.0 and cur > 75.0: b75.append((i, -1))
                    if prev >= 80.0 or cur >= 80.0:
                        if prev >= 80.0:
                            if cur < 80.0: a80.append((i, -1))
                        elif cur > 80.0: b80.append((i, -1))
                        if prev == 80.0 and cur > 80.0: b80.append((i, -1))
                        if prev >= 90.0 or cur >= 90.0:
                            if prev >= 90.0:
                                if cur < 90.0: a90.append((i, -1))
                            elif cur > 90.0: b90.append((i, -1))
                            if prev == 90.0 and cur > 90.0: b90.append((i, -1))
                            if is_l2 and (prev >= 95.0 or cur >= 95.0):
                                if prev >= 95.0:
                                    if cur < 95.0: a_ex.append((i, -1))
                                elif cur > 95.0: b_ex.append((i, -1))
                                if prev == 95.0 and cur > 95.0: b_ex.append((i, -1))
        prev = cur

    return [(a65, b65), (a70, b70), (a75, b75), (a80, b80), (a90, b90)], (a_ex, b_ex), arr


def analyze_and_tally(mkt, is_fed, full_detail=False):
    gsb = [[[_empty_cells(8) for _ in range(2)] for _ in range(31)] for _ in range(2)]
    gh1 = [_empty_cells(31) for _ in range(2)]
    pc99 = [[[[_empty_cells(2) for _ in range(6)] for _ in range(2)] for _ in range(30)] for _ in range(2)] if is_fed else None
    pc13 = [[[[_empty_cells(2) for _ in range(9)] for _ in range(2)] for _ in range(30)] for _ in range(2)]
    tr99 = [[[_empty_cells(2) for _ in range(2)] for _ in range(len(TREND_CFGS))] for _ in range(2)]
    c4060 = [_empty_cells(2) for _ in range(2)]
    conn_stat = [[[0, 0, 0, 0.0, 0], [0, 0, 0, 0.0, 0]] for _ in range(2)]

    m1_pk_lt70 = [0, 0]; m1_tr_gt30 = [0, 0]
    m2_pk_lt70 = [0, 0]; m2_tr_gt30 = [0, 0]
    m1_pk_bins = [0] * 20; m1_tr_bins = [0] * 20
    m2_pk_bins = [0] * 20; m2_tr_bins = [0] * 20
    m1_pk_vals = []; m1_tr_vals = []; m2_pk_vals = []; m2_tr_vals = []
    piv_detail = {"pair": {}, "decade": {}} if full_detail else None

    for p_idx, (pair, price, logs, sb_arr, blk_arr, cut99) in enumerate(mkt):
        n = len(price)
        n1, n5, n20 = n - 1, n - 5, n - 20
        ch = [b - a for a, b in zip(price, price[1:])]
        total = [0, *accumulate(price)]

        sma200_dir = [0] * n
        for i in range(WARM, n):
            diff = 200 * price[i] - (total[i + 1] - total[i - 199])
            if diff > 0: sma200_dir[i] = 1
            elif diff < 0: sma200_dir[i] = -1

        rsi14 = None; rsi2 = None
        is_pre99_pair = (is_fed and p_idx < 6)

        for pi_L, L in enumerate(PERIODS):
            bands_out, (a_ex, b_ex), arr = scan_period_bands(ch, n, L, L == 14 or L == 2)
            if L == 14: rsi14 = arr
            elif L == 2: rsi2 = arr
            do_h1 = (L in (2, 7, 9))
            base_cfg = pi_L * 5

            jobs = [(base_cfg + bi_b, bands_out[bi_b][0], bands_out[bi_b][1]) for bi_b in range(5)]
            if L == 2:
                jobs.append((30, a_ex, b_ex))
            elif L == 14:
                for i, side in a_ex:
                    if sma200_dir[i] != side: continue
                    p99 = 1 if i >= cut99 else 0
                    c = c4060[0][p99]; c[0] += 1
                    if i < n5:
                        df = (price[i + 5] - price[i]) * side
                        if df > 0: c[1] += 1
                        elif df < 0: c[2] += 1
                        c[3] += 1; c[4] += (logs[i + 5] - logs[i]) * side
                    c = c4060[1][p99]; c[0] += 1
                    if i < n20:
                        df = (price[i + 20] - price[i]) * side
                        if df > 0: c[1] += 1
                        elif df < 0: c[2] += 1
                        c[3] += 1; c[4] += (logs[i + 20] - logs[i]) * side

            for cidx, evA, evB in jobs:
                ti = TREND_IDXS.get(cidx, -1)
                is_grid = (cidx < 30)
                for ab, evs in ((0, evA), (1, evB)):
                    loc5 = _empty_cells(8)
                    loc20 = _empty_cells(8)
                    tr5 = tr99[ab][ti][0] if ti >= 0 else None
                    tr20 = tr99[ab][ti][1] if ti >= 0 else None

                    if do_h1:
                        s1 = r1 = w1 = k1 = 0; m1 = 0.0
                        for i, side in evs:
                            s1 += 1
                            if i < n1:
                                df = (price[i + 1] - price[i]) * side
                                if df > 0: r1 += 1
                                elif df < 0: w1 += 1
                                k1 += 1; m1 += (logs[i + 1] - logs[i]) * side
                        c = gh1[ab][cidx]; c[0] += s1; c[1] += r1; c[2] += w1; c[3] += k1; c[4] += m1

                    if ti < 0:
                        for i, side in evs:
                            sb = sb_arr[i]; pi = price[i]; li = logs[i]
                            c = loc5[sb]; c[0] += 1
                            if i < n5:
                                df = (price[i + 5] - pi) * side
                                if df > 0: c[1] += 1
                                elif df < 0: c[2] += 1
                                c[3] += 1; c[4] += (logs[i + 5] - li) * side
                            c = loc20[sb]; c[0] += 1
                            if i < n20:
                                df = (price[i + 20] - pi) * side
                                if df > 0: c[1] += 1
                                elif df < 0: c[2] += 1
                                c[3] += 1; c[4] += (logs[i + 20] - li) * side
                    else:
                        for i, side in evs:
                            sb = sb_arr[i]; pi = price[i]; li = logs[i]
                            t_ok = (sma200_dir[i] == side)
                            p99 = 1 if sb >= 4 else 0
                            c = loc5[sb]; c[0] += 1
                            if i < n5:
                                df = (price[i + 5] - pi) * side
                                rk = 1 if df > 0 else 0; wk = 1 if df < 0 else 0
                                lm = (logs[i + 5] - li) * side
                                c[1] += rk; c[2] += wk; c[3] += 1; c[4] += lm
                                if t_ok:
                                    ct = tr5[p99]; ct[0] += 1; ct[1] += rk; ct[2] += wk; ct[3] += 1; ct[4] += lm
                            elif t_ok:
                                tr5[p99][0] += 1
                            c = loc20[sb]; c[0] += 1
                            if i < n20:
                                df = (price[i + 20] - pi) * side
                                rk = 1 if df > 0 else 0; wk = 1 if df < 0 else 0
                                lm = (logs[i + 20] - li) * side
                                c[1] += rk; c[2] += wk; c[3] += 1; c[4] += lm
                                if t_ok:
                                    ct = tr20[p99]; ct[0] += 1; ct[1] += rk; ct[2] += wk; ct[3] += 1; ct[4] += lm
                            elif t_ok:
                                tr20[p99][0] += 1

                    g5, g20 = gsb[ab][cidx][0], gsb[ab][cidx][1]
                    for sb in range(8):
                        if loc5[sb][0]: add_cell(g5[sb], loc5[sb])
                        if loc20[sb][0]: add_cell(g20[sb], loc20[sb])
                    if is_grid:
                        if is_pre99_pair:
                            pc99[ab][cidx][0][p_idx][0] = sum_sbs(loc5, SB_PRE99)
                            pc99[ab][cidx][0][p_idx][1] = sum_sbs(loc5, SB_POST99)
                            pc99[ab][cidx][1][p_idx][0] = sum_sbs(loc20, SB_PRE99)
                            pc99[ab][cidx][1][p_idx][1] = sum_sbs(loc20, SB_POST99)
                        pc13[ab][cidx][0][p_idx][0] = sum_sbs(loc5, SB_PRE13)
                        pc13[ab][cidx][0][p_idx][1] = sum_sbs(loc5, SB_POST13)
                        pc13[ab][cidx][1][p_idx][0] = sum_sbs(loc20, SB_PRE13)
                        pc13[ab][cidx][1][p_idx][1] = sum_sbs(loc20, SB_POST13)

        for ti_c, thresh in enumerate((10, 5)):
            hi_t = 100 - thresh
            pos = 0; ei = 0
            cs = conn_stat[ti_c]
            for i in range(WARM, n):
                if pos == 0:
                    sd = sma200_dir[i]
                    if sd == 1 and rsi2[i] < thresh: pos = 1; ei = i
                    elif sd == -1 and rsi2[i] > hi_t: pos = -1; ei = i
                else:
                    s5 = total[i + 1] - total[i - 4]
                    if pos == 1 and 5 * price[i] > s5:
                        mv = price[i] - price[ei]
                        c = cs[1 if ei >= cut99 else 0]
                        c[0] += 1; c[1] += (1 if mv > 0 else 0); c[2] += (1 if mv < 0 else 0)
                        c[3] += logs[i] - logs[ei]; c[4] += i - ei
                        pos = 0
                    elif pos == -1 and 5 * price[i] < s5:
                        mv = price[ei] - price[i]
                        c = cs[1 if ei >= cut99 else 0]
                        c[0] += 1; c[1] += (1 if mv > 0 else 0); c[2] += (1 if mv < 0 else 0)
                        c[3] += logs[ei] - logs[i]; c[4] += i - ei
                        pos = 0

        dq_hi = deque(); dq_lo = deque()
        state = 0; ext_val = 0; ext_idx = 0
        pd = None
        if full_detail:
            pd = piv_detail["pair"].setdefault(pair, {"pk": [0] * 20, "tr": [0] * 20, "pk_lt70": [0, 0], "tr_gt30": [0, 0]})

        for j, x in enumerate(price):
            while dq_hi and price[dq_hi[-1]] < x: dq_hi.pop()
            dq_hi.append(j)
            if dq_hi[0] <= j - 21: dq_hi.popleft()
            while dq_lo and price[dq_lo[-1]] > x: dq_lo.pop()
            dq_lo.append(j)
            if dq_lo[0] <= j - 21: dq_lo.popleft()

            if j >= WARM:
                hi = (x == price[dq_hi[0]])
                lo = (x == price[dq_lo[0]])
                if state == 0:
                    if hi and not lo: state, ext_val, ext_idx = 1, x, j
                    elif lo and not hi: state, ext_val, ext_idx = -1, x, j
                elif state == 1:
                    if lo and not hi:
                        val = rsi14[ext_idx]
                        m1_pk_lt70[1] += 1
                        if val < 70.0: m1_pk_lt70[0] += 1
                        b = min(19, max(0, int(val // 5)))
                        m1_pk_bins[b] += 1; m1_pk_vals.append(val)
                        if full_detail:
                            pd["pk"][b] += 1; pd["pk_lt70"][1] += 1
                            if val < 70.0: pd["pk_lt70"][0] += 1
                            bi = blk_arr[ext_idx]
                            if bi >= 0:
                                dd = piv_detail["decade"].setdefault(bi, {"pk": [0] * 20, "tr": [0] * 20, "pk_lt70": [0, 0], "tr_gt30": [0, 0]})
                                dd["pk"][b] += 1; dd["pk_lt70"][1] += 1
                                if val < 70.0: dd["pk_lt70"][0] += 1
                        state, ext_val, ext_idx = -1, x, j
                    elif hi and x >= ext_val:
                        ext_val, ext_idx = x, j
                else:
                    if hi and not lo:
                        val = rsi14[ext_idx]
                        m1_tr_gt30[1] += 1
                        if val > 30.0: m1_tr_gt30[0] += 1
                        b = min(19, max(0, int(val // 5)))
                        m1_tr_bins[b] += 1; m1_tr_vals.append(val)
                        if full_detail:
                            pd["tr"][b] += 1; pd["tr_gt30"][1] += 1
                            if val > 30.0: pd["tr_gt30"][0] += 1
                            bi = blk_arr[ext_idx]
                            if bi >= 0:
                                dd = piv_detail["decade"].setdefault(bi, {"pk": [0] * 20, "tr": [0] * 20, "pk_lt70": [0, 0], "tr_gt30": [0, 0]})
                                dd["tr"][b] += 1; dd["tr_gt30"][1] += 1
                                if val > 30.0: dd["tr_gt30"][0] += 1
                        state, ext_val, ext_idx = 1, x, j
                    elif lo and x <= ext_val:
                        ext_val, ext_idx = x, j

            ic = j - 10
            if ic >= WARM:
                pic = price[ic]
                if pic == price[dq_hi[0]]:
                    w = price[ic - 10:ic + 11]
                    if w.count(pic) == 1:
                        val = rsi14[ic]
                        m2_pk_lt70[1] += 1
                        if val < 70.0: m2_pk_lt70[0] += 1
                        m2_pk_bins[min(19, max(0, int(val // 5)))] += 1; m2_pk_vals.append(val)
                if pic == price[dq_lo[0]]:
                    w = price[ic - 10:ic + 11]
                    if w.count(pic) == 1:
                        val = rsi14[ic]
                        m2_tr_gt30[1] += 1
                        if val > 30.0: m2_tr_gt30[0] += 1
                        m2_tr_bins[min(19, max(0, int(val // 5)))] += 1; m2_tr_vals.append(val)

    out = {}
    spans_to_calc = (None, 0, 1) if is_fed else (None,)
    span_sbs = {None: (0, 1, 2, 3, 4, 5, 6, 7), 0: SB_PRE99, 1: SB_POST99}

    def combine2(pair_cells, sp):
        if sp is None:
            c = [0, 0, 0, 0, 0.0]
            add_cell(c, pair_cells[0]); add_cell(c, pair_cells[1])
            return c
        return pair_cells[sp]

    for ab, rab in ((0, "A"), (1, "B")):
        for cidx in range(31):
            if ALL_CFG[cidx][0] in (2, 7, 9):
                hit, mv, res, seen = score_cell(gh1[ab][cidx])
                if full_detail:
                    out[("cfg", rab, cidx, 1, None, "seen")] = seen
                    out[("cfg", rab, cidx, 1, None, "res")] = res
                out[("cfg", rab, cidx, 1, None, "hit")] = hit
                out[("cfg", rab, cidx, 1, None, "mv")] = mv
        for hi2, h in ((0, 5), (1, 20)):
            for sp in spans_to_calc:
                sbs = span_sbs[sp]
                best_hit = best_hit_cfg = best_mv = best_mv_cfg = None
                for cidx in range(31):
                    hit, mv, res, seen = score_cell(sum_sbs(gsb[ab][cidx][hi2], sbs))
                    if full_detail:
                        out[("cfg", rab, cidx, h, sp, "seen")] = seen
                        out[("cfg", rab, cidx, h, sp, "res")] = res
                    if sp is None or cidx == CFG_INDEX[(14, 70, 30)]:
                        out[("cfg", rab, cidx, h, sp, "hit")] = hit
                        out[("cfg", rab, cidx, h, sp, "mv")] = mv
                    if cidx < 30 and res >= 100:
                        if best_hit is None or hit > best_hit: best_hit, best_hit_cfg = hit, cidx
                        if best_mv is None or mv > best_mv: best_mv, best_mv_cfg = mv, cidx
                out[("best30_hit", rab, h, sp)] = best_hit
                out[("best30_mv", rab, h, sp)] = best_mv
                if full_detail:
                    out[("best30_hit_cfg", rab, h, sp)] = best_hit_cfg
                    out[("best30_mv_cfg", rab, h, sp)] = best_mv_cfg

    is_sbs, os_sbs = (SB_PRE99, SB_POST99) if is_fed else (SB_PRE13, SB_POST13)
    for ab, rab in ((0, "A"), (1, "B")):
        for hi2, h in ((0, 5), (1, 20)):
            elig = []
            for cidx in range(30):
                h_is, m_is, r_is, _ = score_cell(sum_sbs(gsb[ab][cidx][hi2], is_sbs))
                h_os, m_os, r_os, _ = score_cell(sum_sbs(gsb[ab][cidx][hi2], os_sbs))
                if r_is >= 100 and r_os >= 1:
                    elig.append((cidx, h_is, m_is, r_is, h_os, m_os, r_os))
            if elig:
                wh = max(elig, key=lambda x: x[1]); wm = max(elig, key=lambda x: x[2])
                out[("split_win_hit_os", rab, h)] = wh[4]; out[("split_win_hit_os_mv", rab, h)] = wh[5]
                out[("split_win_mv_os", rab, h)] = wm[5]; out[("split_win_mv_os_hit", rab, h)] = wm[4]
                out[("split_rho_hit", rab, h)] = spearman([x[1] for x in elig], [x[4] for x in elig])
                out[("split_rho_mv", rab, h)] = spearman([x[2] for x in elig], [x[5] for x in elig])
                if full_detail:
                    out[("split_win_hit_cfg", rab, h)] = wh[0]; out[("split_win_hit_is", rab, h)] = wh[1]
                    out[("split_win_hit_rank", rab, h)] = 1 + sum(1 for x in elig if x[4] > wh[4])
                    out[("split_elig_n", rab, h)] = len(elig)
                    out[("split_win_mv_cfg", rab, h)] = wm[0]; out[("split_win_mv_is", rab, h)] = wm[2]
                    out[("split_win_mv_rank", rab, h)] = 1 + sum(1 for x in elig if x[5] > wm[5])
                    oh = sorted(x[4] for x in elig); om = sorted(x[5] for x in elig)
                    out[("split_oos_med_hit", rab, h)] = oh[len(elig) // 2]
                    out[("split_oos_med_mv", rab, h)] = om[len(elig) // 2]

    if is_fed:
        for ab, rab in ((0, "A"), (1, "B")):
            for hi2, h in ((0, 5), (1, 20)):
                wf_h = [0, 0, 0, 0, 0.0]; wf_m = [0, 0, 0, 0, 0.0]
                rhos_h, rhos_m, wf_steps = [], [], []
                for bi in range(4):
                    eb = []
                    for cidx in range(30):
                        h0, m0, r0, _ = score_cell(sum_sbs(gsb[ab][cidx][hi2], SB_BLOCKS[bi]))
                        c1 = sum_sbs(gsb[ab][cidx][hi2], SB_BLOCKS[bi + 1])
                        h1, m1, r1, _ = score_cell(c1)
                        if r0 >= 50 and r1 >= 1: eb.append((cidx, h0, m0, c1, h1, m1))
                    if eb:
                        wh = max(eb, key=lambda x: x[1]); wm = max(eb, key=lambda x: x[2])
                        add_cell(wf_h, wh[3]); add_cell(wf_m, wm[3])
                        rh = spearman([x[1] for x in eb], [x[4] for x in eb])
                        rm = spearman([x[2] for x in eb], [x[5] for x in eb])
                        if rh is not None: rhos_h.append(rh)
                        if rm is not None: rhos_m.append(rm)
                        if full_detail:
                            rkh = 1 + sum(1 for x in eb if x[4] > wh[4])
                            rkm = 1 + sum(1 for x in eb if x[5] > wm[5])
                            wf_steps.append((bi, len(eb), wh[0], wh[1], wh[4], rkh, wm[0], wm[2], wm[5], rkm, rh, rm))
                wh_hit, wh_mv, wh_res, _ = score_cell(wf_h)
                wm_hit, wm_mv, wm_res, _ = score_cell(wf_m)
                out[("wf_hit_oos_hit", rab, h)] = wh_hit; out[("wf_hit_oos_mv", rab, h)] = wh_mv
                out[("wf_mv_oos_hit", rab, h)] = wm_hit; out[("wf_mv_oos_mv", rab, h)] = wm_mv
                out[("wf_mean_rho_hit", rab, h)] = sum(rhos_h) / len(rhos_h) if rhos_h else None
                out[("wf_mean_rho_mv", rab, h)] = sum(rhos_m) / len(rhos_m) if rhos_m else None
                if full_detail:
                    out[("wf_hit_oos_res", rab, h)] = wh_res; out[("wf_mv_oos_res", rab, h)] = wm_res
                    out[("wf_steps", rab, h)] = wf_steps

    pc_jobs = (("pc99", pc99, 6), ("pc13", pc13, 9)) if is_fed else (("pc13", pc13, 9),)
    for lbl, arr, npairs in pc_jobs:
        for ab, rab in ((0, "A"), (1, "B")):
            for hi2, h in ((0, 5), (1, 20)):
                ah = [0, 0, 0, 0, 0.0]; am = [0, 0, 0, 0, 0.0]
                for pi_p in range(npairs):
                    el = []
                    for cidx in range(30):
                        h0, m0, r0, _ = score_cell(arr[ab][cidx][hi2][pi_p][0])
                        c1 = arr[ab][cidx][hi2][pi_p][1]
                        h1, m1, r1, _ = score_cell(c1)
                        if r0 >= 30 and r1 >= 1: el.append((cidx, h0, m0, c1))
                    if el:
                        add_cell(ah, max(el, key=lambda x: x[1])[3])
                        add_cell(am, max(el, key=lambda x: x[2])[3])
                hh, hm, hr, _ = score_cell(ah); mh, mm, mr, _ = score_cell(am)
                out[(lbl, "hit_oos_hit", rab, h)] = hh; out[(lbl, "hit_oos_mv", rab, h)] = hm
                out[(lbl, "mv_oos_hit", rab, h)] = mh; out[(lbl, "mv_oos_mv", rab, h)] = mm
                if full_detail:
                    out[(lbl, "hit_oos_res", rab, h)] = hr; out[(lbl, "mv_oos_res", rab, h)] = mr

    for ab, rab in ((0, "A"), (1, "B")):
        for ti, cfg in enumerate(TREND_CFGS):
            for hi2, h in ((0, 5), (1, 20)):
                for sp in spans_to_calc:
                    hit, mv, _, seen = score_cell(combine2(tr99[ab][ti][hi2], sp))
                    if full_detail: out[("tr", rab, cfg, h, sp, "seen")] = seen
                    out[("tr", rab, cfg, h, sp, "hit")] = hit; out[("tr", rab, cfg, h, sp, "mv")] = mv
    for hi2, h in ((0, 5), (1, 20)):
        for sp in spans_to_calc:
            hit, mv, _, seen = score_cell(combine2(c4060[hi2], sp))
            if full_detail: out[("c4060", h, sp, "seen")] = seen
            out[("c4060", h, sp, "hit")] = hit; out[("c4060", h, sp, "mv")] = mv
    for ti_c, thresh in enumerate((10, 5)):
        for sp in spans_to_calc:
            c = [conn_stat[ti_c][0][k] + conn_stat[ti_c][1][k] for k in range(5)] if sp is None else conn_stat[ti_c][sp]
            tn, rok, wok, msum, hsum = c
            res = rok + wok
            if full_detail:
                out[("connors", thresh, sp, "n")] = tn
                out[("connors", thresh, sp, "hold")] = (hsum / tn) if tn else None
            out[("connors", thresh, sp, "hit")] = (100.0 * rok / res) if res else None
            out[("connors", thresh, sp, "mv")] = (100.0 * msum / tn) if tn else None

    for k, arr in (("m1_pk_lt70", m1_pk_lt70), ("m1_tr_gt30", m1_tr_gt30), ("m2_pk_lt70", m2_pk_lt70), ("m2_tr_gt30", m2_tr_gt30)):
        if full_detail: out[("piv", k + "_n")] = arr[1]
        out[("piv", k + "_pct")] = (100.0 * arr[0] / arr[1]) if arr[1] else None
    for name, vals in (("m1_pk_med", m1_pk_vals), ("m1_tr_med", m1_tr_vals), ("m2_pk_med", m2_pk_vals), ("m2_tr_med", m2_tr_vals)):
        if vals: vals.sort(); out[("piv", name)] = vals[len(vals) // 2]
        else: out[("piv", name)] = None
    for bk, bins in (("m1_pk_bins", m1_pk_bins), ("m1_tr_bins", m1_tr_bins), ("m2_pk_bins", m2_pk_bins), ("m2_tr_bins", m2_tr_bins)):
        tot = sum(bins)
        for b in range(20): out[("piv", bk, b)] = (100.0 * bins[b] / tot) if tot else 0.0
    if full_detail:
        out[("piv", "raw_bins")] = {"m1_pk_bins": m1_pk_bins, "m1_tr_bins": m1_tr_bins, "m2_pk_bins": m2_pk_bins, "m2_tr_bins": m2_tr_bins}
        out[("piv", "detail")] = piv_detail
    return out


def prepare(rates, seed, is_fed):
    global BASE
    every = sorted({day for days in rates.values() for day, _ in days})
    place = {day: i for i, day in enumerate(every)}
    base = []
    for pair in PAIR_ORDER:
        days = rates[pair]
        price = [round(1e8 * rate) for _, rate in days]
        moves = [round(1e12 * math.log(b / a)) for (_, a), (_, b) in zip(days, days[1:])]
        sb_arr = [yr_to_sb(int(d[:4])) for d, _ in days]
        blk_arr = [yr_to_blk(int(d[:4])) for d, _ in days]
        cut99 = bisect_left(days, ("1999-01-01",))
        base.append((pair, price, moves, [place[day] for day, _ in days[1:]], sb_arr, blk_arr, cut99))
    BASE = (base, len(every), seed, is_fed)


def run_market(number):
    base, days, seed, is_fed = BASE
    mkt = []
    if number:
        coin = random.Random("%s/%d" % (seed, number)).choices((-1, 1), k=days)
    for pair, price, moves, place, sb_arr, blk_arr, cut99 in base:
        if number:
            path = [0, *accumulate([m * coin[j] for m, j in zip(moves, place)])]
            p_cur = [round(price[0] * math.exp(p / 1e12)) for p in path]
        else:
            path = [0, *accumulate(moves)]
            p_cur = price
        mkt.append((pair, p_cur, [p / 1e12 for p in path], sb_arr, blk_arr, cut99))
    return analyze_and_tally(mkt, is_fed, full_detail=(number == 0))


def cfg_str(cfg):
    return "RSI(%d) %d/%d" % cfg


def report(q):
    is_fed = (q["source"] != "ecb")
    rates = (load_fed if is_fed else load_ecb)(q["to"])
    wanted = int(q["markets"])
    seed = q["seed"]
    procs = int(q["processes"])
    prepare(rates, seed, is_fed)
    real = run_market(0)
    luck = []
    with multiprocessing.Pool(procs, prepare, (rates, seed, is_fed)) as pool:
        for one in pool.imap(run_market, range(1, wanted + 1), 8):
            luck.append(one)

    def chance(key):
        vals = sorted(one[key] for one in luck if one.get(key) is not None)
        if not vals: return None, None, None
        return sum(vals) / len(vals), vals[round(0.025 * (len(vals) - 1))], vals[round(0.975 * (len(vals) - 1))]

    def fmt(key, form=".1f"):
        v = real.get(key)
        if v is None: return "n/a"
        mean, lo, hi = chance(key)
        if lo is None: return ("%6" + form) % v
        mark = "+" if v > hi else "-" if v < lo else " "
        return ("%6" + form + "%s (coin %5" + form + " [%5" + form + " to %5" + form + "])") % (v, mark, mean, lo, hi)

    first = min(d[0][0] for d in rates.values())
    last = max(d[-1][0] for d in rates.values())
    total_days = sum(len(d) for d in rates.values())
    pair_years = sum((len(d) - WARM) / 252.0 for d in rates.values())
    print("%s, %d currencies, %s days (%s to %s), %s coin-flip markets (seed=%s). + or - outside 95%% coin range.\n" % (
        "Fed H.10" if is_fed else "ECB", len(rates), format(total_days, ","), first, last, format(wanted, ","), seed
    ))

    for rab, rname in (("A", "Rule A (cross back from zone)"), ("B", "Rule B (enter zone)")):
        for h in (5, 20):
            print("=== %s | %d trading days ahead | All years ===" % (rname, h))
            out_cnt = 0; elig_idxs = []
            for idx, cfg in enumerate(ALL_CFG):
                seen = real[("cfg", rab, idx, h, None, "seen")]
                res = real[("cfg", rab, idx, h, None, "res")]
                hk = ("cfg", rab, idx, h, None, "hit")
                mk = ("cfg", rab, idx, h, None, "mv")
                if idx < 30 and res >= 100:
                    elig_idxs.append(idx)
                    _, lo, hi = chance(hk)
                    if lo is not None and not (lo <= real[hk] <= hi): out_cnt += 1
                print("  %-14s %6s sig (%4.1f/yr) | right %s | move %s" % (
                    cfg_str(cfg), format(seen, ","), seen / pair_years, fmt(hk, ".1f"), fmt(mk, ".2f")
                ))
            ranges = {idx: chance(("cfg", rab, idx, h, None, "hit")) for idx in elig_idxs}
            luck_out = [
                sum(1 for idx in elig_idxs if one.get(("cfg", rab, idx, h, None, "hit")) is not None
                    and not (ranges[idx][1] <= one[("cfg", rab, idx, h, None, "hit")] <= ranges[idx][2]))
                for one in luck
            ]
            pct_ge = 100.0 * sum(x >= max(1, out_cnt) for x in luck_out) / wanted
            pct_any = 100.0 * sum(x >= 1 for x in luck_out) / wanted
            bh_cfg = real[("best30_hit_cfg", rab, h, None)]
            bm_cfg = real[("best30_mv_cfg", rab, h, None)]
            print("  -- Multiple-testing (%d eligible >=100 sig): %d outside individual 95%% range (luck >=1 in %.0f%%, >=%d in %.0f%%)" % (
                len(elig_idxs), out_cnt, pct_any, max(1, out_cnt), pct_ge
            ))
            print("  -- Best-of-30 hit rate: %-14s %s" % (cfg_str(ALL_CFG[bh_cfg]), fmt(("best30_hit", rab, h, None), ".1f")))
            print("  -- Best-of-30 avg move: %-14s %s\n" % (cfg_str(ALL_CFG[bm_cfg]), fmt(("best30_mv", rab, h, None), ".2f")))

    print("=== Fast settings (L=2,7,9) | 1 trading day ahead | All years ===")
    for rab in ("A", "B"):
        print("  Rule %s:" % rab)
        for idx, cfg in enumerate(ALL_CFG):
            if cfg[0] in (2, 7, 9):
                seen = real[("cfg", rab, idx, 1, None, "seen")]
                print("    %-14s %6s sig | right %s | move %s" % (
                    cfg_str(cfg), format(seen, ","),
                    fmt(("cfg", rab, idx, 1, None, "hit"), ".1f"), fmt(("cfg", rab, idx, 1, None, "mv"), ".2f"),
                ))
    print()

    if is_fed:
        print("=== Era comparison (Fed: until 1998 vs since 1999) | Best-of-30 & RSI(14) 70/30 ===")
        idx14 = CFG_INDEX[(14, 70, 30)]
        for rab in ("A", "B"):
            for h in (5, 20):
                for sp, sname in ((0, "1974-1998"), (1, "1999-2026")):
                    bh = real[("best30_hit_cfg", rab, h, sp)]
                    bm = real[("best30_mv_cfg", rab, h, sp)]
                    print("  Rule %s %2dd %-9s | RSI(14)70/30 hit %s | Best hit %-14s %s | Best mv %-14s %s" % (
                        rab, h, sname, fmt(("cfg", rab, idx14, h, sp, "hit"), ".1f"),
                        cfg_str(ALL_CFG[bh]) if bh is not None else "n/a", fmt(("best30_hit", rab, h, sp), ".1f"),
                        cfg_str(ALL_CFG[bm]) if bm is not None else "n/a", fmt(("best30_mv", rab, h, sp), ".2f"),
                    ))
        print()

    split_name = "1974-1998 -> 1999-2026" if is_fed else "1999-2012 -> 2013-2026"
    print("=== Fixed In-Sample -> Out-of-Sample (%s) ===" % split_name)
    for rab in ("A", "B"):
        for h in (5, 20):
            n_el = real.get(("split_elig_n", rab, h), 0)
            wh = real[("split_win_hit_cfg", rab, h)]; wm = real[("split_win_mv_cfg", rab, h)]
            print("  Rule %s | %2dd (%d eligible settings):" % (rab, h, n_el))
            print("    IS #1 by HIT : %-14s IS %.1f%% -> OOS hit %s (rank %d/%d, OOS med %.1f%%) | OOS mv %s" % (
                cfg_str(ALL_CFG[wh]), real[("split_win_hit_is", rab, h)],
                fmt(("split_win_hit_os", rab, h), ".1f"),
                real[("split_win_hit_rank", rab, h)], n_el, real[("split_oos_med_hit", rab, h)],
                fmt(("split_win_hit_os_mv", rab, h), ".2f"),
            ))
            print("    IS #1 by MOVE: %-14s IS %.2f%% -> OOS mv  %s (rank %d/%d, OOS med %.2f%%) | OOS hit %s" % (
                cfg_str(ALL_CFG[wm]), real[("split_win_mv_is", rab, h)],
                fmt(("split_win_mv_os", rab, h), ".2f"),
                real[("split_win_mv_rank", rab, h)], n_el, real[("split_oos_med_mv", rab, h)],
                fmt(("split_win_mv_os_hit", rab, h), ".1f"),
            ))
            print("    Spearman rho : hit %s | move %s" % (
                fmt(("split_rho_hit", rab, h), ".2f"), fmt(("split_rho_mv", rab, h), ".2f")
            ))
    print()

    if is_fed:
        print("=== 5-Block Walk-Forward (Fed: 1975-84 -> 85-94 -> 95-04 -> 05-14 -> 15-26) ===")
        for rab in ("A", "B"):
            for h in (5, 20):
                print("  Rule %s | %2dd:" % (rab, h))
                for (bi, nel, wh, h0, h1, rkh, wm, m0, m1, rkm, rh, rm) in real[("wf_steps", rab, h)]:
                    b0 = "%d-%d" % BLOCKS[bi]; b1 = "%d-%d" % BLOCKS[bi + 1]
                    print("    %s -> %s (%2d el): Hit#1 %-14s %.1f%%->%.1f%% (rk %2d, rho %+.2f) | Mv#1 %-14s %+.2f%%->%+.2f%% (rk %2d, rho %+.2f)" % (
                        b0, b1, nel, cfg_str(ALL_CFG[wh]), h0, h1, rkh, rh or 0.0,
                        cfg_str(ALL_CFG[wm]), m0, m1, rkm, rm or 0.0
                    ))
                print("    AGG OOS (pick prev hit #1, %d sig): hit %s | mv %s | mean rho %s" % (
                    real[("wf_hit_oos_res", rab, h)], fmt(("wf_hit_oos_hit", rab, h), ".1f"),
                    fmt(("wf_hit_oos_mv", rab, h), ".2f"), fmt(("wf_mean_rho_hit", rab, h), ".2f"),
                ))
                print("    AGG OOS (pick prev mv  #1, %d sig): hit %s | mv %s | mean rho %s" % (
                    real[("wf_mv_oos_res", rab, h)], fmt(("wf_mv_oos_hit", rab, h), ".1f"),
                    fmt(("wf_mv_oos_mv", rab, h), ".2f"), fmt(("wf_mean_rho_mv", rab, h), ".2f"),
                ))
        print()

    print("=== Per-Currency Optimization Out-of-Sample ===")
    pc_labels = (("pc99", "6 pairs: 1974-1998 -> 1999-2026"), ("pc13", "9 pairs: 1999-2012 -> 2013-2026")) if is_fed else (("pc13", "9 pairs: 1999-2012 -> 2013-2026"),)
    for lbl, title in pc_labels:
        print("  %s:" % title)
        for rab in ("A", "B"):
            for h in (5, 20):
                print("    Rule %s %2dd | by HIT (%4d sig): hit %s | mv %s" % (
                    rab, h, real[(lbl, "hit_oos_res", rab, h)],
                    fmt((lbl, "hit_oos_hit", rab, h), ".1f"), fmt((lbl, "hit_oos_mv", rab, h), ".2f"),
                ))
                print("    Rule %s %2dd | by MV  (%4d sig): hit %s | mv %s" % (
                    rab, h, real[(lbl, "mv_oos_res", rab, h)],
                    fmt((lbl, "mv_oos_hit", rab, h), ".1f"), fmt((lbl, "mv_oos_mv", rab, h), ".2f"),
                ))
    print()

    print("=== Rule C: 200-SMA Trend Filter, 40/60 Trend Bands & Connors RSI(2) ===")
    for sp, sname in (((None, "All years"), (0, "1974-1998"), (1, "1999-2026")) if is_fed else ((None, "All years"),)):
        print("  --- %s ---" % sname)
        for rab in ("A", "B"):
            for h in (5, 20):
                for cfg in TREND_CFGS:
                    seen = real[("tr", rab, cfg, h, sp, "seen")]
                    print("    200SMA+Rule %s %-14s %2dd (%5s sig): hit %s | mv %s" % (
                        rab, cfg_str(cfg), h, format(seen, ","),
                        fmt(("tr", rab, cfg, h, sp, "hit"), ".1f"), fmt(("tr", rab, cfg, h, sp, "mv"), ".2f"),
                    ))
        for h in (5, 20):
            seen = real[("c4060", h, sp, "seen")]
            print("    200SMA+RSI(14) 40/60        %2dd (%5s sig): hit %s | mv %s" % (
                h, format(seen, ","), fmt(("c4060", h, sp, "hit"), ".1f"), fmt(("c4060", h, sp, "mv"), ".2f")
            ))
        for thresh in (10, 5):
            tn = real[("connors", thresh, sp, "n")]
            hd = real[("connors", thresh, sp, "hold")]
            print("    Connors RSI(2) <%2d +5SMA exit (%5s tr, avg %.1fd): hit %s | mv %s" % (
                thresh, format(tn, ","), hd or 0.0,
                fmt(("connors", thresh, sp, "hit"), ".1f"), fmt(("connors", thresh, sp, "mv"), ".2f"),
            ))
    print()

    print("=== Where Price Peaks and Troughs Sit on RSI(14) (Descriptive) ===")
    for mkey, mname in (("m1", "Method 1: 21-bar alternating trailing close pivot"), ("m2", "Method 2: +-10-day symmetric local swing")):
        print("  %s:" % mname)
        print("    Peaks   (n=%s): below RSI 70 = %s | median RSI = %s" % (
            format(real[("piv", mkey + "_pk_lt70_n")], ","),
            fmt(("piv", mkey + "_pk_lt70_pct"), ".1f"), fmt(("piv", mkey + "_pk_med"), ".1f"),
        ))
        print("    Troughs (n=%s): above RSI 30 = %s | median RSI = %s" % (
            format(real[("piv", mkey + "_tr_gt30_n")], ","),
            fmt(("piv", mkey + "_tr_gt30_pct"), ".1f"), fmt(("piv", mkey + "_tr_med"), ".1f"),
        ))
        raw_pk = real[("piv", "raw_bins")][mkey + "_pk_bins"]
        raw_tr = real[("piv", "raw_bins")][mkey + "_tr_bins"]
        print("    5-point RSI(14) buckets (share %% | coin mean %%):")
        for b in range(20):
            pk_r = real[("piv", mkey + "_pk_bins", b)]
            tr_r = real[("piv", mkey + "_tr_bins", b)]
            if pk_r >= 0.5 or tr_r >= 0.5:
                pk_c, pk_lo, pk_hi = chance(("piv", mkey + "_pk_bins", b))
                tr_c, tr_lo, tr_hi = chance(("piv", mkey + "_tr_bins", b))
                print("      %2d-%3d: Peaks %5.1f%% (%4d, coin %4.1f%% [%4.1f-%4.1f]) | Troughs %5.1f%% (%4d, coin %4.1f%% [%4.1f-%4.1f])" % (
                    5 * b, 5 * (b + 1), pk_r, raw_pk[b], pk_c, pk_lo, pk_hi,
                    tr_r, raw_tr[b], tr_c, tr_lo, tr_hi
                ))

    det = real[("piv", "detail")]
    print("\n  Method 1 modal 5-point RSI(14) bucket by currency:")
    for pair in PAIR_ORDER:
        d = det["pair"][pair]
        pb = max(range(20), key=lambda b: d["pk"][b])
        tb = max(range(20), key=lambda b: d["tr"][b])
        ptot, ttot = sum(d["pk"]), sum(d["tr"])
        print("    %-7s Peaks mode %2d-%2d (%4.1f%%, <70: %4.1f%%, n=%3d) | Troughs mode %2d-%2d (%4.1f%%, >30: %4.1f%%, n=%3d)" % (
            pair, 5 * pb, 5 * (pb + 1), 100.0 * d["pk"][pb] / ptot, 100.0 * d["pk_lt70"][0] / d["pk_lt70"][1], ptot,
            5 * tb, 5 * (tb + 1), 100.0 * d["tr"][tb] / ttot, 100.0 * d["tr_gt30"][0] / d["tr_gt30"][1], ttot
        ))
    if is_fed:
        print("\n  Method 1 modal 5-point RSI(14) bucket by decade:")
        for bi, (y0, y1) in enumerate(BLOCKS):
            d = det["decade"][bi]
            pb = max(range(20), key=lambda b: d["pk"][b])
            tb = max(range(20), key=lambda b: d["tr"][b])
            ptot, ttot = sum(d["pk"]), sum(d["tr"])
            print("    %d-%d Peaks mode %2d-%2d (%4.1f%%, <70: %4.1f%%, n=%3d) | Troughs mode %2d-%2d (%4.1f%%, >30: %4.1f%%, n=%3d)" % (
                y0, y1, 5 * pb, 5 * (pb + 1), 100.0 * d["pk"][pb] / ptot, 100.0 * d["pk_lt70"][0] / d["pk_lt70"][1], ptot,
                5 * tb, 5 * (tb + 1), 100.0 * d["tr"][tb] / ttot, 100.0 * d["tr_gt30"][0] / d["tr_gt30"][1], ttot
            ))


def slowly_market(mkt):
    def sma(price, i, k): return sum(price[i - k + 1:i + 1]) / k
    def wilder(price, L):
        n = len(price)
        gains = [max(price[k] - price[k - 1], 0) for k in range(1, n)]
        losses = [max(price[k - 1] - price[k], 0) for k in range(1, n)]
        u = sum(gains[:L]) / L; d = sum(losses[:L]) / L
        out = [50.0] * n
        out[L] = 50.0 if (u + d == 0) else 100.0 * u / (u + d)
        for i in range(L + 1, n):
            u = ((L - 1) * u + gains[i - 1]) / L
            d = ((L - 1) * d + losses[i - 1]) / L
            out[i] = 50.0 if (u + d == 0) else 100.0 * u / (u + d)
        return out
    ref = {}
    m1p_lt = [0, 0]; m1t_gt = [0, 0]; m2p_lt = [0, 0]; m2t_gt = [0, 0]
    conn = {10: [0, 0, 0], 5: [0, 0, 0]}
    c40 = {5: [0, 0, 0], 20: [0, 0, 0]}
    for pair, price, logs, sb_arr, blk_arr, cut99 in mkt:
        n = len(price)
        rsis = {L: wilder(price, L) for L in PERIODS}
        for cidx, (L, H, B) in enumerate(ALL_CFG):
            r = rsis[L]
            hs = HORIZONS if L in (2, 7, 9) else (5, 20)
            for i in range(WARM, n):
                for rab, cu, cd in (("A", r[i] > B and r[i - 1] <= B, r[i] < H and r[i - 1] >= H),
                                    ("B", r[i] < B and r[i - 1] >= B, r[i] > H and r[i - 1] <= H)):
                    for cond, side in ((cu, 1), (cd, -1)):
                        if not cond: continue
                        for h in hs:
                            c = ref.setdefault((rab, cidx, h), [0, 0, 0])
                            c[0] += 1
                            if i + h < n:
                                df = (price[i + h] - price[i]) * side
                                c[1] += (1 if df > 0 else 0); c[2] += (1 if df < 0 else 0)
        r14 = rsis[14]
        for i in range(WARM, n):
            m200 = sma(price, i, 200)
            for cond, side in ((price[i] > m200 and r14[i] > 40 and r14[i - 1] <= 40, 1),
                               (price[i] < m200 and r14[i] < 60 and r14[i - 1] >= 60, -1)):
                if cond:
                    for h in (5, 20):
                        c40[h][0] += 1
                        if i + h < n:
                            df = (price[i + h] - price[i]) * side
                            c40[h][1] += (1 if df > 0 else 0); c40[h][2] += (1 if df < 0 else 0)
        r2 = rsis[2]
        for thresh in (10, 5):
            pos, ei = 0, 0
            for i in range(WARM, n):
                m200, m5 = sma(price, i, 200), sma(price, i, 5)
                if pos == 0:
                    if price[i] > m200 and r2[i] < thresh: pos, ei = 1, i
                    elif price[i] < m200 and r2[i] > 100 - thresh: pos, ei = -1, i
                elif pos == 1 and price[i] > m5:
                    conn[thresh][0] += 1; conn[thresh][1] += (price[i] > price[ei]); conn[thresh][2] += (price[i] < price[ei]); pos = 0
                elif pos == -1 and price[i] < m5:
                    conn[thresh][0] += 1; conn[thresh][1] += (price[i] < price[ei]); conn[thresh][2] += (price[i] > price[ei]); pos = 0
        st, ev, ei = 0, 0, 0
        for i in range(WARM, n):
            w = price[i - 20:i + 1]
            hi, lo = (price[i] == max(w)), (price[i] == min(w))
            if st == 0:
                if hi and not lo: st, ev, ei = 1, price[i], i
                elif lo and not hi: st, ev, ei = -1, price[i], i
            elif st == 1:
                if lo and not hi: m1p_lt[1] += 1; m1p_lt[0] += (r14[ei] < 70.0); st, ev, ei = -1, price[i], i
                elif hi and price[i] >= ev: ev, ei = price[i], i
            else:
                if hi and not lo: m1t_gt[1] += 1; m1t_gt[0] += (r14[ei] > 30.0); st, ev, ei = 1, price[i], i
                elif lo and price[i] <= ev: ev, ei = price[i], i
        for i in range(WARM, n - 10):
            w = price[i - 10:i + 11]
            if price[i] == max(w) and w.count(price[i]) == 1: m2p_lt[1] += 1; m2p_lt[0] += (r14[i] < 70.0)
            if price[i] == min(w) and w.count(price[i]) == 1: m2t_gt[1] += 1; m2t_gt[0] += (r14[i] > 30.0)
    return ref, c40, conn, m1p_lt, m1t_gt, m2p_lt, m2t_gt


def self_test():
    for seed in range(4):
        rng = random.Random(seed)
        mkt = []
        for pi_p in range(2):
            logs = [0.0, *accumulate([rng.gauss(0, 0.006) for _ in range(1199)])]
            price = [round(1e8 * math.exp(p)) for p in logs]
            sb_arr = [1 if k < 600 else 5 if k < 900 else 7 for k in range(len(price))]
            blk_arr = [0 if k < 600 else 3 if k < 900 else 4 for k in range(len(price))]
            mkt.append((PAIR_ORDER[pi_p], price, logs, sb_arr, blk_arr, 600))
        fast = analyze_and_tally(mkt, True, full_detail=True)
        ref, c40, conn, m1p, m1t, m2p, m2t = slowly_market(mkt)
        for rab in ("A", "B"):
            for cidx in range(31):
                hs = HORIZONS if ALL_CFG[cidx][0] in (2, 7, 9) else (5, 20)
                for h in hs:
                    seen, rok, wok = ref.get((rab, cidx, h), [0, 0, 0])
                    if fast[("cfg", rab, cidx, h, None, "seen")] != seen:
                        return "Seen mismatch %s cfg=%d h=%d seed=%d" % (rab, cidx, h, seed)
                    if rok + wok and abs(fast[("cfg", rab, cidx, h, None, "hit")] - 100.0 * rok / (rok + wok)) > 1e-9:
                        return "Hit mismatch %s cfg=%d h=%d seed=%d" % (rab, cidx, h, seed)
        for h in (5, 20):
            if fast[("c4060", h, None, "seen")] != c40[h][0]: return "40/60 mismatch h=%d" % h
        for th in (10, 5):
            if fast[("connors", th, None, "n")] != conn[th][0]: return "Connors mismatch th=%d" % th
        for name, arr in (("m1_pk_lt70", m1p), ("m1_tr_gt30", m1t), ("m2_pk_lt70", m2p), ("m2_tr_gt30", m2t)):
            if fast[("piv", name + "_n")] != arr[1]: return "Pivot count mismatch %s" % name
    if abs(spearman([1, 2, 3, 4], [10, 20, 30, 40]) - 1.0) > 1e-9: return "Spearman +1 failed"
    if abs(spearman([1, 2, 3, 4], [40, 30, 20, 10]) + 1.0) > 1e-9: return "Spearman -1 failed"
    return ""


def main():
    raw_in = sys.stdin.read().strip() if not sys.stdin.isatty() else ""
    args = sys.argv[1:]
    q = {"source": "fed", "to": "2026-12-18", "markets": "1000", "seed": "rsi-settings-2026", "processes": str(min(4, os.cpu_count() or 1)), "test": "no"}
    if raw_in:
        try:
            j = json.loads(raw_in)
            if isinstance(j, dict):
                for k, v in j.items(): q[str(k)] = str(v)
        except Exception:
            for tok in raw_in.split():
                if tok == "test": q["test"] = "yes"
                elif "=" in tok:
                    k, _, v = tok.partition("="); q[k] = v
    for tok in args:
        if tok == "test": q["test"] = "yes"
        elif "=" in tok:
            k, _, v = tok.partition("="); q[k] = v
    if q["test"] == "yes":
        err = self_test()
        print(err or "All checks passed")
        return 1 if err else 0
    report(q)
    return 0


if __name__ == "__main__":
    sys.exit(main())
