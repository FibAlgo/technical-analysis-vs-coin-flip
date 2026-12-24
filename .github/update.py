'''Brings the scripts and charts of the guides on fibalgo.com here, and draws the two charts that only this repository has.

The guides stand on a dark page. Their charts get that background here, because on GitHub's light page their text would vanish.
'''
import pathlib
import re
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
SCRIPTS = 'indicator_count', 'candle_count', 'chart_pattern_count', 'streak_study', 'volatility_clusters', 'ai_seen_vs_new', 'rsi_settings_count'
CHARTS = {'ai-seen-vs-new': 'ai-seen-vs-new-days-en', 'trend-rules': 'trend-rules-since-1975',
          'candlestick-patterns': 'candlestick-patterns-vs-coin-flip', 'chart-patterns': 'chart-patterns-vs-coin-flip',
          'volatility': 'volatility-clustering-real-vs-shuffled', 'rsi-settings': 'rsi-settings-vs-luck'}
FONT = 'Inter, Arial, Helvetica, PingFang SC, Microsoft YaHei, Noto Sans CJK SC, sans-serif'
BACK, LINE, BAR, TEXT, SOFT, BLUE = '#121316', '#2c2e35', '#4b4f5a', '#ededed', '#bcbec5', '#5fb7e6'

# What it is, percent right, the range of 95% of the coin-flip markets, cases. All from results/
CALLS = [(('Golden and death cross', '金叉和死叉'), 49.3, 45.9, 54.4, 554),
         (('Crossing the 200-day average', '穿越 200 日均线'), 50.3, 48.8, 51.3, 3166),
         (('MACD crosses its signal line', 'MACD 穿越信号线'), 49.8, 48.9, 51.1, 7446),
         (('RSI back above 30 or below 70', 'RSI 回到 30 以上或 70 以下'), 48.6, 47.0, 53.2, 2937),
         (('Back inside the Bollinger Bands', '价格回到布林带之内'), 49.1, 47.8, 52.0, 5754),
         (('20-day breakout', '突破 20 日高点或低点'), 52.0, 47.8, 52.2, 2951),
         (('15 candlestick patterns', '15 种K线形态'), 48.8, 47.7, 52.3, 4040),
         (('14 chart pattern families', '14 类图表形态'), 52.0, 47.0, 52.8, 2194),
         (('Small AI model, new days', '小型 AI 模型（样本外）'), 50.3, 49.7, 50.4, 88876)]
# Losses in a row, how often they came up, the average if the same trades come in random order
STREAKS = [(3, 1537, 1555), (5, 518, 555), (7, 179, 208), (10, 38, 49)]


def load(path):
    ask = urllib.request.Request('https://fibalgo.com/images/' + path, headers={'User-Agent': 'github.com/FibAlgo/technical-analysis-vs-coin-flip'})
    with urllib.request.urlopen(ask, timeout=60) as answer:
        return answer.read()


def framed(svg):
    head = re.search(r'<svg[^>]*>', svg).group()
    x, y, w, h = map(float, re.search(r'viewBox=.([^\'"]+)', head).group(1).split())
    pad = w / 30
    box = x - pad, y - pad, w + 2 * pad, h + 2 * pad
    new = re.sub(r' (viewBox|width|height)=(\'[^\']*\'|"[^"]*")', '', head)[:-1]
    new += " viewBox='%g %g %g %g' width='%g' height='%g'>" % (*box, *box[2:])
    return svg.replace(head, new + "<rect x='%g' y='%g' width='%g' height='%g' rx='%g' fill='%s'/>" % (*box, w / 50, BACK))


def words(x, y, text, color=TEXT, weight=500, anchor='start'):
    return "<text x='%g' y='%g' fill='%s' font-weight='%d' text-anchor='%s'>%s</text>" % (x, y, color, weight, anchor, text)


def bar(x, y, width, height, color):
    return "<rect x='%g' y='%g' width='%g' height='%g' rx='%g' fill='%s'/>" % (x, y, width, height, min(height / 2, 7), color)


def drawing(height, title, parts):
    return framed("<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 720 %d' role='img' font-family='%s' font-size='14.5'><title>%s</title>%s</svg>\n" % (
        height, FONT, title, ''.join(parts)))


def calls(zh):
    '''Many people pass on the picture alone, so it says itself what the dots and bars are.'''
    place = lambda percent: 270 + 30 * (percent - 45)
    title = '方向猜对了多少次？九种常见判断，1974 年以来的汇率' if zh else 'How often was the direction right? Nine popular calls, exchange rates since 1974'
    parts = ["<text x='0' y='10' fill='%s' font-weight='700' font-size='17'>%s</text>" % (TEXT, title)]
    parts += [words(place(p), 49, '%d%%' % p, SOFT, anchor='middle') for p in (46, 50, 54)]
    parts += [words(648, 49, '次数' if zh else 'Cases', SOFT, anchor='end'), words(720, 49, '准确率' if zh else 'Right', SOFT, anchor='end')]
    for n, (name, right, low, high, cases) in enumerate(CALLS):
        y = 62 + 31 * n
        parts += ["<path d='M0 %dH720' stroke='%s'/>" % (y, LINE), words(0, y + 20.5, name[zh], weight=600),
                  bar(place(low), y + 8.5, place(high) - place(low), 14, BAR),
                  "<path d='M%g %gv14' stroke='%s' stroke-width='1.6'/>" % (place(50), y + 8.5, BACK),
                  "<circle cx='%g' cy='%g' r='6' fill='%s' stroke='%s' stroke-width='1.6'/>" % (place(right), y + 15.5, BLUE, BACK),
                  words(648, y + 20.5, format(cases, ','), anchor='end'), words(720, y + 20.5, '%.1f%%' % right, weight=600, anchor='end')]
    end = 62 + 31 * len(CALLS)
    parts += ["<path d='M0 %dH720' stroke='%s'/>" % (end, LINE), "<circle cx='7' cy='%d' r='6' fill='%s'/>" % (end + 22, BLUE),
              words(20, end + 27, '蓝点：真实汇率' if zh else 'Blue dot: real exchange rates', SOFT), bar(260, end + 15, 34, 14, BAR),
              words(302, end + 27, '灰条：纯靠运气的结果，100 次里有 95 次落在这里' if zh else 'Grey bar: what pure luck gives, 95 times out of 100', SOFT)]
    return drawing(end + 34, title, parts)


def streaks(zh):
    parts = [bar(150, 3, 14, 14, BLUE), words(172, 15, '实际次数' if zh else 'Counted', SOFT),
             bar(290, 3, 14, 14, BAR), words(312, 15, '同样的交易打乱顺序后的平均次数' if zh else 'The same trades in random order, on average', SOFT)]
    for n, (length, counted, luck) in enumerate(STREAKS):
        y = 30 + 52 * n
        parts += ["<path d='M0 %dH720' stroke='%s'/>" % (y, LINE), words(0, y + 31, '连亏 %d 笔及以上' % length if zh else '%d or more losses' % length, weight=600)]
        for down, value, color in ((8, counted, BLUE), (28, luck, BAR)):
            parts += [bar(150, y + down, max(4, value * 0.32), 15, color), words(158 + max(4, value * 0.32), y + down + 12.5, format(value, ','))]
    title = '连续亏损出现的次数' if zh else 'How often losing streaks came up in 20,326 simulated trades'
    return drawing(30 + 52 * len(STREAKS), title, parts)


if __name__ == '__main__':
    (ROOT / 'charts').mkdir(exist_ok=True)
    for name in SCRIPTS:
        (ROOT / (name + '.py')).write_bytes(load('research/%s.py' % name))
    for name, source in CHARTS.items():
        (ROOT / 'charts' / (name + '.svg')).write_text(framed(load('education/%s.svg' % source).decode()), encoding='utf-8')
    for zh in (False, True):
        end = '.zh.svg' if zh else '.svg'
        (ROOT / 'charts' / ('overview' + end)).write_text(calls(zh), encoding='utf-8')
        (ROOT / 'charts' / ('losing-streaks' + end)).write_text(streaks(zh), encoding='utf-8')
