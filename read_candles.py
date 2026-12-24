'''Reads candles from a CSV file as TradingView, MetaTrader 5, Dukascopy, Nasdaq and investing.com export them. Also takes files of
most other sources.'''
import csv
import re
import sys
from datetime import datetime, timedelta, timezone

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)
DAY_OR_MONTH = re.compile(r'(\d{1,2})[./-](\d{1,2})[./-](\d{4})(.*)', re.S)
YEAR_FIRST = re.compile(r'(\d{4})[./-](\d{1,2})[./-](\d{1,2})(.*)', re.S)
HOUR = re.compile(r'([ T]) *(\d{1,2})(:.*?) ?([AaPp]?)[Mm]?$', re.S)
THOUSANDS = re.compile(r'\d{1,3}(,\d{3})+(\.\d+)?$')
NAMES = {'price': 'close', 'close/last': 'close', 'zuletzt': 'close', 'eröffn.': 'open', 'hoch': 'high', 'tief': 'low', 'datum': 'date',  # investing.com, Nasdaq
         '开盘': 'open', '开盘价': 'open', '最高': 'high', '最高价': 'high', '最低': 'low', '最低价': 'low', '收盘': 'close', '收盘价': 'close',
         '日期': 'date', '时间': 'time', '交易日期': 'date'}  # AkShare and other Chinese sources


def clock(text):
    '''3:00 and 3:00:00 PM, as Excel writes them, with two digits for the hour'''
    found = HOUR.match(text)
    if not found:
        return text
    between, hour, rest, half = found.groups()
    return '%s%02d%s' % (between, int(hour) % 12 + 12 * (half in 'Pp') if half else int(hour), rest)


def read_time(text, day_first=True):
    '''A date, or seconds, milliseconds or microseconds since 1970 (negative before that). UTC unless the text names another time zone.'''
    text = re.sub(r' GMT([+-]\d\d)(\d\d)$', r'\1:\2', text.strip())  # Dukascopy, local time
    local = DAY_OR_MONTH.match(text)
    if local:  # 24.12.2026 or 12/24/2026
        one, two, year, rest = local.groups()
        text = '%s-%02d-%02d%s' % ((year, int(two), int(one), rest) if day_first else (year, int(one), int(two), rest))
    local = YEAR_FIRST.match(text)
    if local:  # 2026/1/5
        year, month, day, rest = local.groups()
        text = '%s-%02d-%02d%s' % (year, int(month), int(day), rest)
    if len(text) == 8 and text.isdigit() and text[:2] in ('19', '20') and text[6:] != '00':
        text = '-'.join((text[:4], text[4:6], text[6:]))
    try:
        number = float(text)
    except ValueError:
        text = text.replace('Z', '+00:00')
        when = datetime.fromisoformat(text[:10] + clock(text[10:]))
        return when.replace(tzinfo=timezone.utc) if when.tzinfo is None else when.astimezone(timezone.utc)
    while abs(number) > 1e11:
        number /= 1000
    return EPOCH + timedelta(seconds=number)


def read_candles(path):
    '''[(time, open, high, low, close)], oldest first, and the number of rows that make no candle'''
    try:
        with open(path, 'rb') as file:
            raw = file.read()
    except OSError as problem:
        sys.exit('%s could not be opened: %s' % (path, problem.strerror))
    try:
        text = raw.decode('utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig')
    except UnicodeDecodeError:
        text = raw.decode('gb18030', 'replace')  # Excel in China
        text = text if '收盘' in text[:500] else raw.decode('cp1252', 'replace')
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        sys.exit('%s is empty.' % path)
    separator = max('\t;,', key=lines[0].count)
    rows = list(csv.reader(lines, delimiter=separator))
    head = [cell.strip().strip('<>').lower() for cell in rows[0]]
    if 'close' not in head:
        head = [NAMES.get(name, name) for name in head]
    if all(name in head for name in ('open', 'high', 'low', 'close')):
        when = [head.index(name) for name in ('date', 'time') if name in head]
        when = when or [i for i, name in enumerate(head) if 'time' in name or 'date' in name][:1] or [0]
        places, rows = [head.index(name) for name in ('open', 'high', 'low', 'close')], rows[1:]
    else:  # no names: date, perhaps a time, then open, high, low, close
        when = [0, 1] if len(rows[0]) > 1 and ':' in rows[0][1] else [0]
        places = range(len(when), len(when) + 4)
    # 05/06/2026 is May in the United States and June elsewhere, 3,630 is a price of 3.63 or of 3630: the whole file decides
    days = [m for m in (DAY_OR_MONTH.match(row[when[0]].strip()) for row in rows if len(row) > when[0]) if m]
    day_first = not any(int(m.group(2)) > 12 for m in days) and (any(int(m.group(1)) > 12 for m in days) or not any('/' in m.group(0)[:3] for m in days))
    commas = [row[i].strip().lstrip('$') for row in rows for i in places if i < len(row) and ',' in row[i]]
    decimal_comma = any(not THOUSANDS.match(x) for x in commas) or separator != ',' and not any('.' in x for x in commas)

    def price(cell):
        cell = cell.strip().lstrip('$')
        return float(cell.replace('.', '').replace(',', '.') if decimal_comma and ',' in cell else cell.replace(',', ''))

    found, bad, first = {}, 0, ''
    for row in rows:
        try:
            t = read_time(' '.join(row[i].strip() for i in when), day_first)
            o, h, l, c = (price(row[i]) for i in places)
            if not 0 < l <= min(o, c) <= max(o, c) <= h < float('inf'):
                raise ValueError
            found[t] = (o, h, l, c)
        except (ValueError, IndexError, OverflowError):
            bad, first = bad + 1, first or separator.join(row)
    if len(found) < 300:
        sys.exit('%s: %d candles could be read and %d rows could not. At least 300 candles are needed.\n'
                 'Expected: a time column and open, high, low, close, as TradingView and MetaTrader 5 export them. First line: %s' % (
                     path, len(found), bad, lines[0][:120]))
    if bad > 0.05 * (bad + len(found)):
        sys.exit('%s: %d of %d rows could not be read, and without them every result would be wrong. The first of these rows: %s' % (
            path, bad, bad + len(found), first[:120]))
    return [(t,) + found[t] for t in sorted(found)], bad
