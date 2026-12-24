'use strict';
// The picture that readers save and share: their own result as the headline, every rule next to luck, and where to test a chart.
// A phone shows it about 360 pixels wide. No text is smaller than 50 of its 1600 pixels, so it still has 11 there. It grows with every row.

const FILE_NAMES = [
  /^(?:[A-Z0-9]+_)*([^_, ]+), ?[0-9A-Za-z]+(?:_[0-9a-z]+)?$/, // TradingView: OANDA_XAUUSD, 60
  /^(.+?)_(?:M[0-9]+|H[0-9]+|D1|W1|MN1|Daily|Weekly|Monthly)(?:_|$)/, // MetaTrader 5: XAUUSD_H1_202601050000_202606262300
  /^([A-Z]{6}[a-z.]*)(?:1|5|15|30|60|240|1440|10080|43200)$/, // MetaTrader 4: XAUUSD60
  /^(.+?)_Candlestick_/, // Dukascopy: XAUUSD_Candlestick_1_Hour_BID_01.01.2026-30.06.2026
  /^([A-Za-z0-9]+)-(?:[0-9]+[a-zA-Z]+|[mhd][0-9]+)(?:-|$)/, // Binance: BTCUSDT-1h-2026-01
  /^([A-Z]+_[A-Z]+) Historical Data$/, // investing.com: XAU_USD Historical Data
];

/** The symbol that a file is named after. A name that none of these programs has given stays as it is. */
function symbolOf(file) {
  const name = file.replace(/[.][^.]*$/, '').replace(/ ?[(][0-9]+[)]$/, ''); // (1): downloaded twice
  const found = FILE_NAMES.map((pattern) => name.match(pattern)).find(Boolean);
  if (!found) return name;
  return name.endsWith(' Historical Data') ? found[1].replace('_', '/') : /^[a-z0-9]+$/.test(found[1]) ? found[1].toUpperCase() : found[1];
}

/**
 * Draws on a new canvas and gives it back. Everything that is written comes from p:
 *   tag       '' or a warning in an orange box, such as MADE-UP CHART
 *   about     [chart, candles, months]: when they don't fit into one line, the second one goes first, then the third
 *   hit, of   the large number, '1' and ' of 11'; found: true makes it orange
 *   lines     the two lines beside it. after: true puts the number behind them, as Chinese reads
 *   scale     the words above the column of luck: left of it, in it, right of it
 *   heads     the words above the two columns of numbers
 *   groups    [{ title, when, rows: [{ name, real, low, high, verdict, text: ['36.5%', '33.6%', '39.4%'] }] }]. The title stands in a band above
 *             its rows, with when at the right end of it, such as 20 candles later. Both may be left out
 *   few       what a row says that has too few cases
 *   notes     two lines below the table
 *   invite, address
 */
function drawPicture(p) {
  const W = 1600, LEFT = 64, RIGHT = 1536, SMALL = 50, NUMBER = 1215;
  const BLUE = '#5fb7e6', ORANGE = '#ffb259', ROSE = '#ff8b94', WHITE = '#ffffff', LIGHT = '#d2d5dc', FAINT = '#989ca7';
  const canvas = document.createElement('canvas');
  const g = canvas.getContext('2d');
  const font = (size, weight) => { g.font = weight + ' ' + size + "px Inter, system-ui, -apple-system, 'Segoe UI', Roboto, 'PingFang SC', 'Microsoft YaHei', 'Noto Sans SC', sans-serif"; };
  const width = (text, size, weight) => { font(size, weight); return g.measureText(text).width; };
  const write = (text, x, y, color, { size = SMALL, weight = 500, align = 'left', room = RIGHT - LEFT } = {}) => {
    while (text.length > 2 && width(text, size, weight) > room) text = text.replace(/.…?$/u, '…');
    font(size, weight);
    g.fillStyle = color;
    g.textAlign = align;
    g.fillText(text, x, y);
  };
  const box = (x, y, w, h, r, color) => { g.fillStyle = color; g.beginPath(); g.roundRect(x, y, w, h, r); g.fill(); };

  // how large it gets
  const rows = p.groups.flatMap(({ title, when, rows }) => (title ? [{ title, when }, ...rows] : rows));
  const side = /[\u4e00-\u9fff]/.test(p.lines[1]) ? .38 : .43; // Chinese characters stand taller than Latin letters
  const rest = p.after ? side : 1;
  const number = (size) => width(p.hit, size, 800) + width(p.of, rest * size, 800);
  const words = (size) => Math.max(...p.lines.map((text) => width(text, side * size, 800)));
  const big = Math.min(300, 300 * (RIGHT - LEFT) / (number(300) + words(300) + 39));
  const base = 158 + .727 * big;
  const top = base + 138;
  const pitch = rows.length > 10 ? 72 : rows.length > 8 ? 76 : 84;
  const end = top + pitch * rows.length;
  const foot = end + 184;
  canvas.width = W;
  canvas.height = Math.round(foot + 188);
  box(0, 0, W, canvas.height, 0, '#121316');

  // which chart
  let x = LEFT;
  if (p.tag) {
    const w = width(p.tag, SMALL, 800);
    box(LEFT, 48, w + 48, 78, 16, ORANGE);
    write(p.tag, LEFT + 24, 105, '#1c1408', { weight: 800 });
    x += w + 76;
  }
  const about = p.about.slice();
  while (about.length > 1 && x + width(about.join(' · '), SMALL, 600) > RIGHT) about.splice(1, 1);
  write(about.join(' · '), x, 105, LIGHT, { weight: 600, room: RIGHT - x });

  // the result
  x = LEFT + (p.after ? words(big) + .13 * big : -.05 * big);
  write(p.hit, x, base, p.found ? ORANGE : BLUE, { size: big, weight: 800 });
  write(p.of, x + width(p.hit, big, 800), base, WHITE, { size: rest * big, weight: 800 });
  x = LEFT + (p.after ? 0 : number(big) + .13 * big);
  write(p.lines[0], x, base - .414 * big, WHITE, { size: side * big, weight: 800 });
  write(p.lines[1], x, base, WHITE, { size: side * big, weight: 800 });

  // Every rule on its own scale: the range of luck is always the same column, so a dot is either inside it or outside.
  const middle = 690, half = 95;
  const shade = g.createLinearGradient(middle - half, 0, middle + half, 0);
  for (const [at, color] of [[0, '#2b2f38'], [.5, '#424856'], [1, '#2b2f38']]) shade.addColorStop(at, color);
  box(middle - half, top - 82, 2 * half, end - top + 82, 18, shade);
  write(p.scale[0], middle - half - 18, top - 24, LIGHT, { align: 'right' });
  write(p.scale[1], middle, top - 24, WHITE, { align: 'center', weight: 700 });
  write(p.scale[2], middle + half + 18, top - 24, LIGHT);
  write(p.heads[0], NUMBER, top - 24, LIGHT, { align: 'right' });
  write(p.heads[1], RIGHT, top - 24, LIGHT, { align: 'right' });
  rows.forEach((r, i) => {
    const y = top + pitch * (i + .5), line = y + 18;
    box(LEFT, top + pitch * i - 1, RIGHT - LEFT, 2, 0, '#30333c');
    if (r.title) {
      box(LEFT - 24, top + pitch * i + 5, RIGHT - LEFT + 48, pitch - 10, 14, '#1b2a34');
      write(r.when || '', RIGHT, line, LIGHT, { align: 'right', room: 560 });
      return write(r.title, LEFT, line, WHITE, { weight: 700, room: 880 });
    }
    const few = r.verdict === 'too few cases', out = { ABOVE: ORANGE, BELOW: ROSE }[r.verdict];
    write(r.name, LEFT, line, out || (few ? FAINT : WHITE), { weight: out ? 700 : 600, room: 440 });
    if (few) return write(p.few, RIGHT, line, FAINT, { align: 'right' });
    const away = (r.real - (r.low + r.high) / 2) / Math.max(.01, (r.high - r.low) / 2); // 1 is the upper end of luck, -1 the lower one
    g.beginPath();
    g.arc(middle + half * Math.max(-1.85, Math.min(2.1, away)), y, 19, 0, 7);
    g.fillStyle = out || BLUE;
    g.fill();
    g.lineWidth = 5;
    g.strokeStyle = '#121316';
    g.stroke();
    write(r.text[0], NUMBER, line, out || BLUE, { weight: 700, align: 'right' });
    write(r.text[1].replace('%', '') + '–' + r.text[2], RIGHT, line, LIGHT, { align: 'right' });
  });

  // how to read it, and where to do the same
  write(p.notes[0], LEFT, end + 74, WHITE);
  write(p.notes[1], LEFT, end + 138, WHITE);
  box(0, foot, W, 188, 0, '#1b2a34');
  write(p.invite, LEFT, foot + 76, LIGHT, { room: 1360 });
  write(p.address, LEFT, foot + 146, WHITE, { weight: 700, size: Math.min(56, 56 * (RIGHT - LEFT) / width(p.address, 56, 700)) });
  g.setTransform(2.5, 0, 0, 2.5, RIGHT - 78, foot + 30);
  g.fillStyle = WHITE; // the mark of FibAlgo
  g.fill(new Path2D('M15.6 10.1 18.2 15.2H10.5L5.9 24H.3L11.5 2.2 12.3.6H18.8L21.4 5.7H15.4L13.1 10.1ZM30.9 24H8.4L11 18.9H22.6L18.1 10.1H23.7Z'));
  return canvas;
}
