"""Runs your_chart.py and your_rule.py in the reader's browser. The page calls the functions below; texts go in and come out as JSON.

A browser has no processes, so the page shares the coin-flip markets out among several workers. Everything else, every number and
every printed line, comes from the same functions that run on the command line.
"""
import io
import json
import os
import sys
import traceback
from contextlib import redirect_stdout

sys.path.insert(0, '/')
os.makedirs('/charts', exist_ok=True)
os.chdir('/charts')
import your_chart  # noqa: E402
import your_rule  # noqa: E402

NOW = {}
NAME = 'your rule'
JUDGED = your_rule.AHEAD


def printed(function, *arguments):
    """What it prints"""
    text = io.StringIO()
    with redirect_stdout(text):
        function(*arguments)
    return text.getvalue().strip()


def line(found):
    if not found:
        return None
    key, n, real, low, high, verdict = found
    return {'key': key, 'n': n, 'real': real, 'low': low, 'high': high, 'verdict': verdict, 'text': ['%.1f%%' % x for x in (real, low, high)]}


# --- the table

def load(text):
    """Read the files. Every worker does this once."""
    def read():
        your_rule.prepare(your_rule.load_files(json.loads(text)))
    try:
        NOW['notes'] = printed(read)
    except SystemExit as reason:
        return json.dumps({'error': str(reason)})
    return json.dumps({'notes': NOW['notes'].splitlines()})


def count(_):
    """The real chart, and the look-ahead check"""
    NOW.update(real=your_chart.count(0), look=your_chart.look_ahead())
    return json.dumps(NOW['look'])


def coins(text):
    return json.dumps([your_chart.count(number) for number in json.loads(text)])


def result(text):
    """The table, and the whole text of the command line, for the coin-flip markets counted so far"""
    luck = json.loads(text)
    rows = your_chart.table(NOW['real'], luck)
    return json.dumps({'rows': [line(row) for row in rows], 'as_many': your_chart.as_many(rows, luck)[2],
                       'printed': NOW['notes'] + '\n' + printed(your_chart.report, NOW['real'], luck, NOW['look'])})


# --- the reader's own rule

def rule(text):
    """Learn the rule. It keeps its own names, so nothing it defines can change the scripts."""
    names = {'__name__': NAME}
    exec(compile(json.loads(text), NAME, 'exec'), names)
    if not callable(names.get('rule')):
        raise LookupError
    your_rule.wants(names['rule'])
    ahead = names.get('AHEAD', JUDGED)
    if type(ahead) is not int or ahead < 1:
        raise ValueError('AHEAD must be a whole number, 1 or more')
    your_rule.rule, your_rule.AHEAD = names['rule'], ahead
    return 'null'


def flips(text):
    return json.dumps([your_rule.count(number) for number in json.loads(text)])


def trial(text):
    """The rule on the real chart: does it run, what does it find, and does it look at later candles?"""
    try:
        rule(text)
        for sides in your_rule.market(0):
            for signal in your_rule.follow(your_rule.rule, sides):
                if not isinstance(signal, (tuple, list)) or len(signal) != 2 or type(signal[0]) is not int or not 0 <= signal[0] < len(sides[0]) or signal[1] not in (1, -1):
                    return json.dumps({'kind': 'pairs', 'error': repr(signal)[:80]})
        NOW.update(peeking=your_rule.looks_ahead(8), found=your_rule.count(0))
    except LookupError as problem:
        return json.dumps({'kind': 'name' if type(problem) is LookupError else 'python', 'error': where(problem)})
    except (Exception, SystemExit) as problem:
        return json.dumps({'kind': 'python', 'error': where(problem)})
    return json.dumps({'peeking': NOW['peeking'], 'judged': NOW['found'][1] + NOW['found'][2], 'ahead': your_rule.AHEAD})


def where(problem):
    """What went wrong, and in which line of the rule"""
    lines = [frame.lineno for frame in traceback.extract_tb(problem.__traceback__) if frame.filename == NAME]
    place = problem.lineno if isinstance(problem, SyntaxError) else lines[-1] if lines else None
    said = problem.msg if isinstance(problem, SyntaxError) else problem
    return (('line %d: ' % place) if place else '') + '%s: %s' % (type(problem).__name__, said)


def judge(text):
    luck = json.loads(text)
    return json.dumps({'row': line(your_chart.row('rule', NOW['found'], luck)),
                       'printed': printed(your_rule.report, NOW['peeking'], NOW['found'], luck, True)})
