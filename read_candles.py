'''Reads candles from a CSV file as TradingView and MetaTrader 5 export them. Also takes files of most other sources.'''
import csv
import sys
from datetime import datetime, timedelta, timezone

EPOCH = datetime(1970, 1, 1, tzinfo=timezone.utc)


def read_time(text):
    '''Seconds or milliseconds since 1970, or a date, in UTC unless the text names another time zone'''
    text = text.strip()
    if len(text) == 8 and text.isdigit() and text[:2] in ('19', '20'):
        text = '-'.join((text[:4], text[4:6], text[6:]))
    try:
        number = float(text)
    except ValueError:
        text = text.replace('Z', '+00:00')
        when = datetime.fromisoformat(text[:10].replace('.', '-').replace('/', '-') + text[10:])
        return when.replace(tzinfo=timezone.utc) if when.tzinfo is None else when.astimezone(timezone.utc)
    while number > 1e11:
        number /= 1000
    return EPOCH + timedelta(seconds=number)


def read_candles(path):
    '''[(time, open, high, low, close)], oldest first, and the number of rows that make no candle'''
    try:
        with open(path, 'rb') as file:
            raw = file.read()
    except OSError as problem:
        sys.exit('%s could not be opened: %s' % (path, problem.strerror))
    text = raw.decode('utf-16' if raw[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig', 'replace')
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        sys.exit('%s is empty.' % path)
    rows = list(csv.reader(lines, delimiter=max('\t;,', key=lines[0].count)))
    head = [cell.strip().strip('<>').lower() for cell in rows[0]]
    if all(name in head for name in ('open', 'high', 'low', 'close')):
        when = [head.index(name) for name in ('date', 'time') if name in head]
        when = when or [i for i, name in enumerate(head) if 'time' in name or 'date' in name][:1] or [0]
        places, rows = [head.index(name) for name in ('open', 'high', 'low', 'close')], rows[1:]
    else:  # no names: date, perhaps a time, then open, high, low, close
        when = [0, 1] if len(rows[0]) > 1 and ':' in rows[0][1] else [0]
        places = range(len(when), len(when) + 4)
    found, bad = {}, 0
    for row in rows:
        try:
            t = read_time(' '.join(row[i].strip() for i in when))
            o, h, l, c = (float(row[i].replace(',', '.')) for i in places)
            if not 0 < l <= min(o, c) <= max(o, c) <= h < float('inf'):
                raise ValueError
            found[t] = (o, h, l, c)
        except (ValueError, IndexError, OverflowError):
            bad += 1
    if len(found) < 300:
        sys.exit('%s: %d candles could be read and %d rows could not. At least 300 candles are needed.\n'
                 'Expected: a time column and open, high, low, close, as TradingView and MetaTrader 5 export them. First line: %s' % (
                     path, len(found), bad, lines[0][:120]))
    return [(t,) + found[t] for t in sorted(found)], bad
