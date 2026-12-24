"""Does the page in the browser say the same as the command line, and do your file and your rule stay where they are?

    pip install playwright && playwright install chromium
    python tests/test_page.py [folder for pictures]
"""
import os
import random
import struct
import subprocess
import sys
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread
from urllib.parse import urlsplit

from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXAMPLES = os.path.join(ROOT, 'examples')
SHOTS = sys.argv[1] if len(sys.argv) > 1 else None
ALLOWED = {'127.0.0.1', 'cdn.jsdelivr.net', 'registry.npmmirror.com'}


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *_):
        pass


def command_line(script, *arguments):
    run = [sys.executable, os.path.join(ROOT, script), *arguments]
    return subprocess.run(run, cwd=EXAMPLES, stdout=subprocess.PIPE, check=True, encoding='utf-8', env=dict(os.environ, PYTHONUTF8='1')).stdout.strip()


def open_page(browser, address, width, **more):
    page = browser.new_page(viewport={'width': width, 'height': 900}, **more)
    problems, asked = [], []
    page.on('pageerror', lambda e: problems.append(str(e)))
    page.on('console', lambda m: problems.append(m.text) if m.type == 'error' else None)
    page.on('request', lambda r: asked.append(r))
    page.goto(address)
    return page, problems, asked


def shot(page, name):
    if SHOTS:
        page.screenshot(path=os.path.join(SHOTS, name + '.png'), full_page=True)


def no_overflow(page):
    assert page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'the page is wider than the screen'


def clean(problems, asked):
    assert not problems, problems
    assert {urlsplit(r.url).hostname for r in asked if not r.url.startswith(('blob:', 'data:'))} <= ALLOWED, 'the page asks a place it should not know'
    assert all(r.method == 'GET' and not r.post_data for r in asked), 'the page sends something'


def compare(page, markets):
    """The page names its own command: run it and compare every line."""
    page.wait_for_selector('#out[data-markets="%d"]' % markets, timeout=600000)
    headline, copying = page.evaluate('[document.getElementById("headline").textContent, !document.getElementById("copy").hidden]')
    assert markets < 1000 or 'stands out from luck' in headline or 'above luck' in headline or '随机范围' in headline or '超出运气' in headline, headline
    assert (markets == 1000) == copying == (headline not in ('First look: the result can still change', '初步结果，还可能变化')), headline
    command, shown = page.text_content('#printed').split('\n', 1)
    assert shown.strip() == command_line(*command.split()[2:]), 'the page and the command line differ: ' + command
    no_overflow(page)
    return command


def count_rule(page, code=None, choose=None, markets=1000):
    """What the page says about a rule. A chosen one stands in the box as it is."""
    if choose:
        page.select_option('#rules', choose)
    if code:
        page.fill('#code', code)
    page.click('#run')
    page.wait_for_selector('#own[data-markets="%d"], #ruleState.error' % markets, timeout=600000)
    no_overflow(page)
    return page.text_content('#ruleState.error') if page.locator('#ruleState.error').count() else page.text_content('#ruleResult pre')


server = ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=ROOT))
Thread(target=server.serve_forever, daemon=True).start()
home = 'http://127.0.0.1:%d/' % server.server_port
if SHOTS:
    os.makedirs(SHOTS, exist_ok=True)

with sync_playwright() as p:
    browser = p.chromium.launch()
    for names, language, width in ((['random_tradingview.csv'], 'en', 1280), (['random_mt5.csv'], 'zh', 390), (['random_tradingview.csv', 'random_mt5.csv'], 'en', 390)):
        page, problems, asked = open_page(browser, home + '?lang=' + language, width)
        page.wait_for_selector('#fedTable .row >> nth=7')
        assert page.evaluate('[TEXT.en, TEXT.zh].every((x) => Object.keys(x.why).every((key) => x.rows[key] && x.share.rules[key]))'), 'a row has no name'
        no_overflow(page)
        page.set_input_files('#file', [os.path.join(EXAMPLES, name) for name in names])
        for markets in (200, 1000):
            print('As on the command line:', language, width, compare(page, markets))
        shot(page, '-'.join([language, str(width)] + names))
        with page.expect_download() as picture:
            page.click('#save')
        with open(picture.value.path(), 'rb') as file:
            size = struct.unpack('>II', file.read(24)[16:])
        assert size[0] == 1600 and size[1] > 1000, 'the picture is %d x %d' % size
        if SHOTS:
            picture.value.save_as(os.path.join(SHOTS, 'picture-%s-%d.png' % (language, len(names))))
        assert page.evaluate('T.enough') in page.text_content('#result') or 'above luck' in page.text_content('#headline'), 'how many candles are enough?'
        said = count_rule(page, choose='rsi')
        assert said == '\n'.join(command_line('your_rule.py', *names).splitlines()[len(names):]), 'the box and your_rule.py differ: ' + said
        print('The RSI rule in the box is the one of your_rule.py:', said.splitlines()[0])
        shot(page, '-'.join([language, str(width)] + names + ['rule']))
        clean(problems, asked)
        page.close()

    page, problems, asked = open_page(browser, home, 1280)  # no file: the made-up chart, and rules that go wrong
    said = count_rule(page)
    assert ' signals, ' in said and '20 candles later' in said and page.locator('#out[data-markets]').count(), said
    for code, wanted in (('def rule(price)\n    return []', 'line 1: SyntaxError'), ('def rule(price):\n    return [(i, 1) for i in rang(9)]', 'line 2: NameError'),
                         ('x = 1', 'Keep the name'), ('def rule(price, volume):\n    return []', 'Yours asks for: price, volume'),
                         ('def rule(price):\n    return [(i, 1) for i in range(len(price)) if price[i + 1] > 0]', 'a later candle'), ('import numpy', 'no numpy'), ('def rule(price):\n    return [300, 400]', 'must return pairs'), ('def rule(price):\n    return [(5, 1)]', 'no signal that can be judged'),
                         ('def rule(price):\n    while True:\n        pass', 'more than 30 seconds')):
        said = count_rule(page, code)
        assert wanted in said, (code, said)
    said = count_rule(page, 'def rule(price):\n    return [(i, 1) for i in (500, 1000, 1500) if i < len(price)]')
    assert said.startswith('3 signals') and 'about 30,000 candles' in page.text_content('#ruleResult'), said
    said = count_rule(page, 'AHEAD = 3\n\ndef rule(price):\n    return [(i, 1) for i in range(len(price) - 1) if price[i + 1] > price[i]]')
    assert said.startswith('CAREFUL') and '3 candles later' in said and 'Careful' in page.text_content('#ruleResult'), said
    assert 'You have tried 3 rules' in page.text_content('#ruleResult') and 'means nothing' in page.text_content('#ruleResult .rows')
    shot(page, 'rule-peeking')
    clean(problems, asked)
    page.close()
    print('Rules that cannot work say why, one that never ends is stopped, and one that looks ahead is named')

    page, problems, asked = open_page(browser, home, 390)  # a file that is too short, then a chart that rises, in the format of Dukascopy
    with tempfile.TemporaryDirectory() as folder:
        short, rising, price, rng = os.path.join(folder, 'short.csv'), os.path.join(folder, 'rising.csv'), 100, random.Random(4)
        with open(short, 'w') as file:
            file.write('time,open,high,low,close\n2026-01-05 10:00,1,2,1,2\n')
        with open(rising, 'w') as file:
            file.write('Gmt time,Open,High,Low,Close,Volume\n')
            for i in range(600):
                start, price = price, price + rng.gauss(.15, 1)
                file.write('%02d.%02d.2026 %02d:00:00.000,%.2f,%.2f,%.2f,%.2f,1\n' % (
                    1 + i // 24 % 28, 1 + i // 24 // 28, i % 24, start, max(start, price) + rng.random(), min(start, price) - rng.random(), price))
        page.set_input_files('#file', short)
        page.wait_for_selector('#chartState.error', timeout=120000)
        assert 'short.csv: 1 candles could be read' in page.inner_text('#chartState'), page.inner_text('#chartState')
        page.set_input_files('#file', rising)
        page.wait_for_selector('#out[data-markets="1000"]', timeout=300000)
    assert 'The price rose' in page.inner_text('#facts') and 'fewer than 30 cases' in page.inner_text('#result'), page.inner_text('#out')
    no_overflow(page)
    shot(page, 'rising')
    clean(problems, asked)
    page.close()

    page, problems, asked = open_page(browser, home + '?lang=zh', 1280, timezone_id='Asia/Shanghai')  # Python comes from the mirror, its library from us
    page.click('#example')
    page.wait_for_selector('#out[data-markets]', timeout=300000)
    clean(problems, asked)
    assert {urlsplit(r.url).hostname for r in asked if not r.url.startswith(('blob:', 'data:'))} == {'127.0.0.1', 'registry.npmmirror.com'}, 'the mirror was not enough'
    browser.close()
    print('In mainland China the page works without jsDelivr')
print('A file that is too short is refused, and the next one is counted')
print('Nothing was sent, and only this server and %s were asked' % ', '.join(sorted(ALLOWED - {'127.0.0.1'})))
