'use strict';
// Rules to start from. The names that the reader sees stand in text.js.
const AHEAD_LINE = 'AHEAD = 20  # candles from the signal to the one on which it is judged\n\n';
const RULES = {
  breakout: AHEAD_LINE + `def rule(price, high, low):
    # price holds the closes, oldest first. Return pairs: (candle, 1) says up, (candle, -1) says down
    signals = []
    for i in range(20, len(price)):
        if price[i] > max(high[i - 20:i]):
            signals.append((i, 1))
        if price[i] < min(low[i - 20:i]):
            signals.append((i, -1))
    return signals
`,
  rsi: AHEAD_LINE.trim() + `
LOW, HIGH = 30, 70  # LOW = 0 counts only the down signals, HIGH = 100 only the up signals

def rule(price):
    # price holds the closes, oldest first. Return pairs: (candle, 1) says up, (candle, -1) says down
    moves = [b - a for a, b in zip(price, price[1:])]
    up = sum(max(m, 0) for m in moves[:14]) / 14
    down = sum(max(-m, 0) for m in moves[:14]) / 14
    rsi = [50] * 15
    for m in moves[14:]:
        up = (13 * up + max(m, 0)) / 14
        down = (13 * down + max(-m, 0)) / 14
        rsi.append(100 * up / (up + down) if up + down else 50)
    signals = []
    for i in range(1, len(price)):
        if rsi[i - 1] <= LOW < rsi[i]:
            signals.append((i, 1))
        if rsi[i - 1] >= HIGH > rsi[i]:
            signals.append((i, -1))
    return signals
`,
  averages: AHEAD_LINE + `def rule(price):
    # price holds the closes, oldest first. Return pairs: (candle, 1) says up, (candle, -1) says down
    def average(i, n):
        return sum(price[i - n + 1:i + 1]) / n

    signals = []
    for i in range(50, len(price)):
        before = average(i - 1, 20) - average(i - 1, 50)
        now = average(i, 20) - average(i, 50)
        if before <= 0 < now:
            signals.append((i, 1))
        if before >= 0 > now:
            signals.append((i, -1))
    return signals
`,
  falls: AHEAD_LINE.replace('20 ', '5 ') + `def rule(price):
    # price holds the closes, oldest first. Return pairs: (candle, 1) says up, (candle, -1) says down
    signals = []
    for i in range(3, len(price)):
        if price[i] < price[i - 1] < price[i - 2] < price[i - 3]:
            signals.append((i, 1))   # three falls in a row: up
        if price[i] > price[i - 1] > price[i - 2] > price[i - 3]:
            signals.append((i, -1))  # three rises in a row: down
    return signals
`,
};
