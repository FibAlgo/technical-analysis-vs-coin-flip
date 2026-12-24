'use strict';
// Reads the file, hands it to Python in the background and shows what comes back. Nothing here counts anything: that is your_chart.py and
// your_rule.py.
const HOME = 'fibalgo.github.io/technical-analysis-vs-coin-flip';
const SCRIPTS = ['your_chart.py', 'your_rule.py', 'read_candles.py', 'indicator_count.py', 'candle_count.py'];
const PYODIDE = '314.0.8';
const PLACES = [
  { url: 'https://cdn.jsdelivr.net/npm/pyodide@' + PYODIDE + '/' },
  // has all of it but Python's standard library, so that one comes from here
  { url: 'https://registry.npmmirror.com/pyodide/' + PYODIDE + '/files/', library: new URL('web/python_stdlib.zip', document.baseURI).href },
];
const zone = Intl.DateTimeFormat().resolvedOptions().timeZone || '';
if (/Shanghai|Urumqi|Chongqing|Harbin/.test(zone)) PLACES.reverse(); // the second one is quicker in mainland China
const FIRST = 200;
const ALL = 1000;
const PATIENCE = 30; // seconds that a rule may take on the real chart
const touch = matchMedia('(pointer: coarse)').matches;
const HANDS = Math.max(1, Math.min(touch ? 2 : 6, (navigator.hardwareConcurrency || 2) - 1));

const wanted = new URLSearchParams(location.search).get('lang') || navigator.language || 'en';
const zh = /^zh/i.test(wanted);
const T = zh ? TEXT.zh : TEXT.en;
const $ = (id) => document.getElementById(id);
const fill = (text, values) => text.replace(/[{]([a-z]+)[}]/g, (_, name) => values[name]);
const number = (n) => n.toLocaleString('en-US');
const bare = (name) => name.replace(/[.][^.]*$/, '');
function el(tag, kind, text) {
  const x = document.createElement(tag);
  if (kind) x.className = kind;
  if (text !== undefined) x.textContent = text;
  return x;
}

// --- language
if (zh) {
  document.documentElement.lang = 'zh-CN';
  document.title = T.title + ' 技术指标在线回测';
  for (const x of document.querySelectorAll('[data-t]')) if (T[x.dataset.t]) x.textContent = T[x.dataset.t];
  for (const id of ['sources', 'how']) $(id).replaceChildren(...T[id].map((text) => el('li', '', text)));
  Object.assign($('other'), { href: '?lang=en', lang: 'en', textContent: 'English' });
  $('details').href = 'https://github.com/FibAlgo/technical-analysis-vs-coin-flip/blob/main/README.zh-CN.md';
  $('ict').href += '?lang=zh';
  $('fedTable').firstElementChild.src = 'charts/overview.zh.svg';
  for (const x of document.querySelectorAll('.library')) x.href = x.href.replace('.com/library', '.com/zh/library') + '-zh';
}
if (touch) document.querySelector('[data-t=drop]').textContent = T.dropTouch;

// --- the table
const outside = (r) => r.verdict === 'ABOVE' || r.verdict === 'BELOW';

function table(rows, own, range) {
  const judged = (range || rows).filter((r) => r.verdict !== 'too few' && r.verdict !== 'invalid');
  const values = (judged.length ? judged : range || rows).flatMap((r) => [r.real, r.low, r.high]);
  const low = 10 * Math.floor(Math.min(...values) / 10);
  const high = Math.max(low + 10, 10 * Math.ceil(Math.max(...values) / 10));
  const step = high - low > 50 ? 20 : 10;
  const at = (value) => (100 * (value - low)) / (high - low) + '%';
  const box = el('div', 'rows');
  box.setAttribute('role', 'table');
  const line = (kind, cells) => {
    const x = el('div', 'row ' + kind);
    x.setAttribute('role', 'row');
    for (const cell of cells) cell.setAttribute('role', kind === 'head' ? 'columnheader' : 'cell');
    x.append(...cells);
    box.append(x);
  };
  const axis = el('div', 'axis');
  for (let value = low; value <= high; value += step) {
    const mark = el('span', '', value + '%');
    mark.style.left = at(value);
    axis.append(mark);
  }
  line('head', [el('div', '', T.rule), axis, el('div', 'n', T.cases), el('div', 'n', own ? T.yours : T.real), el('div', 'n', T.luck), el('div')]);
  for (const r of rows) {
    const name = el('div', 'name', (own ? T.rows : { ...T.rows, ...T.days })[r.key]);
    if (own && T.why[r.key]) name.append(el('small', '', T.why[r.key]));
    const scale = el('div', 'scale');
    scale.setAttribute('aria-hidden', 'true');
    scale.style.setProperty('--step', (100 * step) / (high - low) + '%');
    const bar = el('b');
    bar.style.left = at(r.low);
    bar.style.width = (100 * (r.high - r.low)) / (high - low) + '%';
    const dot = el('i');
    dot.style.left = at(r.real);
    if (r.verdict !== 'too few' && r.verdict !== 'invalid') scale.append(bar, dot); // a dot would look like a result
    const cells = [[T.cases, number(r.n)], [own ? T.yours : T.real, r.text[0]], [T.luck, r.text[1].replace('%', '') + T.to + r.text[2]]].map(([title, text]) => {
      const x = el('div', 'n', text);
      x.dataset.name = title;
      return x;
    });
    line(outside(r) ? 'out' : '', [name, scale, ...cells, el('div', 'verdict', T.verdict[r.verdict])]);
  }
  return box;
}

/** Is this row in the first part of the table, the indicators, or in the second one, the candlestick patterns? */
const inPart = (r, part) => (Object.keys(T.rows).indexOf(r.key) >= Object.keys(T.rows).indexOf('engulfing')) === Boolean(part);

/** With 18 rows, one or two outside their bars are no news. Only what 5% of the made-up markets or fewer show too is worth a headline. */
const standsOut = (k, asMany) => k > 0 && asMany <= 5;

/** What the dots and bars are. It stands above the table: read later, 45% looks like a bad win rate. */
function legend(rows, own) {
  const key = el('div', 'key');
  key.append(el('span', '', own ? T.keyYours : T.keyReal), el('span', 'luck', T.keyLuck));
  if (rows.some(outside)) key.append(el('span', 'orange', T.keyOrange));
  const box = el('div');
  box.append(key, el('p', 'dim', own ? T.howYours : T.howReal));
  return box;
}

// --- Python in the background
const load = async (path) => {
  const answer = await fetch(path, { cache: 'no-cache' });
  if (!answer.ok) throw new Error(path + ': ' + answer.status);
  return answer;
};
let parts;
let crew = []; // crew[0] also counts the real chart and makes the table
let guard = null; // one more Python tries the reader's rule first: if that never ends, only this one has to go

async function hire() {
  parts = parts || Promise.all([...SCRIPTS, 'web/page.py', 'web/worker.js'].map(async (path) => (await load(path)).text()));
  const texts = await parts;
  const [glue, source] = texts.slice(SCRIPTS.length);
  const worker = new Worker(URL.createObjectURL(new Blob([source], { type: 'text/javascript' })), { type: 'module' });
  const waiting = new Map();
  let last = 0;
  let chart = null;
  worker.onmessage = ({ data }) => {
    const { yes, no } = waiting.get(data.id);
    waiting.delete(data.id);
    if (data.error) no(new Error(data.error));
    else yes(data.out);
  };
  worker.onerror = (e) => {
    for (const { no } of waiting.values()) no(new Error(e.message || 'worker stopped'));
    waiting.clear();
  };
  const ask = (type, arg, more) => new Promise((yes, no) => {
    last += 1;
    waiting.set(last, { yes, no });
    worker.postMessage({ id: last, type, arg, ...more });
  });
  /** Reads the files, unless this worker has read them already. */
  ask.open = (one) => {
    if (!chart || chart.one !== one) chart = { one, read: ask('load', one.names, { files: one.files }) };
    return chart.read;
  };
  ask.quit = () => worker.terminate();
  await ask('start', null, { scripts: Object.fromEntries(SCRIPTS.map((name, i) => [name, texts[i]])), glue, places: PLACES });
  return ask;
}

// --- counting. A run is the table (place 'chart') or the reader's rule (place 'rule')
let chart = null; // the files that are open, and what has been counted on them
let mine = null; // the reader's rule
const numbers = () => Array.from({ length: ALL }, (_, i) => i + 1);

const say = (place, text, bad) => {
  $(place + 'State').textContent = text;
  $(place + 'State').className = bad ? 'error' : 'dim';
};
const fraction = (place, x) => {
  $(place + 'Bar').hidden = x === null;
  $(place + 'Bar').firstElementChild.style.width = 100 * (x || 0) + '%';
};
function fail(place, text) {
  if (place === 'chart') $('headline').textContent = '';
  fraction(place, null);
  $(place + 'More').hidden = true;
  say(place, text, true);
}

/** Counts made-up markets until there are `goal` of them, with every worker that is there. */
function countUp(run, goal) {
  return new Promise((yes, no) => {
    const before = run.done.length;
    const began = performance.now();
    let open = 0;
    const enough = () => run.done.length >= goal || (run.stop && !open);
    const progress = () => {
      const done = run.done.length;
      run.pace = (performance.now() - began) / (done - before) / 1000;
      const left = run.pace * (goal - done);
      const time = done - before < 6 ? '' : left < 90 ? fill(T.seconds, { n: Math.max(1, Math.round(left)) }) : fill(T.minutes, { n: Math.round(left / 60) });
      say(run.place, fill(T.progress, { done: number(done), goal: number(goal) }) + time);
      fraction(run.place, done / goal);
    };
    const hand = async (i) => {
      crew[i] = crew[i] || hire();
      const ask = await crew[i];
      if (run.gone()) return;
      await ask.open(run.chart || run);
      if (run.code !== undefined && !run.taught.has(i)) {
        run.taught.add(i);
        await ask('rule', run.code);
      }
      while (!run.gone() && !run.stop && run.done.length + open < goal) {
        const some = run.queue.splice(0, 2);
        open += some.length;
        try {
          run.done.push(...(await ask(run.type, some)));
        } catch (e) {
          run.queue.unshift(...some);
          throw e;
        } finally {
          open -= some.length;
        }
        if (!run.gone()) progress();
        if (enough()) yes();
      }
      if (enough()) yes();
    };
    hand(0).catch(no);
    for (let i = 1; i < HANDS; i++) {
      hand(i).catch(() => { // no memory for one more Python: the first one does its share
        crew[i] = null;
        return hand(0);
      }).catch(no);
    }
  });
}

/** Counts 200 made-up markets, shows a first look, and goes on to 1,000 unless that takes minutes. */
async function go(run, goal) {
  const more = $(run.place + 'More');
  try {
    run.stop = false;
    await countUp(run, goal);
    if (run.gone()) return;
    await run.show(run);
    if (run.gone() || run.failed) return;
    if (goal === FIRST && !touch && run.pace * (ALL - run.done.length) < 180) {
      more.textContent = T.stop;
      more.hidden = false;
      return go(run, ALL);
    }
    say(run.place, '');
    fraction(run.place, null);
    more.textContent = T.more;
    more.hidden = run.done.length >= ALL;
  } catch (e) {
    console.error(e);
    if (!run.gone()) fail(run.place, T.broken);
  }
}

for (const [place, current] of [['chart', () => chart], ['rule', () => mine]]) {
  $(place + 'More').onclick = () => {
    const run = current();
    if (!run || !run.done.length) return;
    if ($(place + 'More').textContent === T.stop) {
      run.stop = true;
      return;
    }
    $(place + 'More').textContent = T.stop;
    go(run, ALL);
  };
}

// --- one chart

/** What the script says about the files, in the language of the page */
function facts(one, notes) {
  const lines = notes.map((note) => {
    const file = note.match(/^(.*): ([0-9,]+) candles from ([0-9-]+) to ([0-9-]+)(?:, ([0-9]+) unreadable rows left out)?[.] The price (rose|fell) ([0-9.]+)%[.]$/);
    if (file) one.charts.push(file.slice(2, 5)); // the picture names the chart too
    if (!zh) return note;
    if (/Heikin Ashi/.test(note)) return T.heikin;
    const jump = note.match(/on ([0-9-]+) the price (rose|fell) ([0-9]+)% within one candle/);
    if (jump) return fill(T.split, { day: jump[1], p: (jump[2] === 'fell' ? '-' : '+') + jump[3] });
    return file ? fill(T.file, { name: file[1], n: file[2], from: file[3], until: file[4] }) + (file[5] ? fill(T.bad, { n: file[5] }) : '') + fill(T[file[6]], { p: file[7] }) + '。' : note;
  });
  $('facts').replaceChildren(...lines.map((text) => el('p', 'dim', text)));
}

function reason(text) {
  if (!zh) return text;
  const holes = text.match(/^(.*): ([0-9]+) of ([0-9]+) rows could not be read, .*? The first of these rows: (.*)$/s);
  if (holes) return fill(T.holes, { name: holes[1], n: holes[2], all: holes[3], row: holes[4] });
  const short = text.match(/^(.*): ([0-9]+) candles could be read and ([0-9]+) rows could not/);
  return short ? fill(T.short, { name: short[1], n: short[2], bad: short[3] }) : / is empty[.]$/.test(text) ? T.empty : text;
}

async function showTable(one) {
  const r = await (await crew[0])('result', one.done);
  if (one.gone()) return;
  const n = one.done.length;
  const count = (verdict) => r.rows.filter((x) => x.verdict === verdict).length;
  const [more, less, few] = [count('ABOVE'), count('BELOW'), count('too few')];
  const judged = r.rows.length - few;
  const final = n >= ALL; // before that a dot near the edge of its bar can still change sides, and people share the headline
  const rare = standsOut(more + less, r.as_many);
  $('headline').textContent = !judged ? T.nothing : !final ? T.early : rare ? T.headline(judged, more, less) : T.none;
  const notes = [final || !judged ? '' : fill(T.earlyNote, { n: number(n) }),
                 !final || !judged ? '' : more + less ? T.outside(Math.round(r.as_many), judged, more + less, less, rare) : one.example ? '' : T.insideNote,
                 one.example ? T.made : final && judged && !rare ? T.enough : '',
                 few && judged ? T.few : ''];
  const box = el('div');
  box.append(...notes.filter(Boolean).map((text) => el('p', '', text)), legend(r.rows, true), el('p', 'dim', T.mirror));
  T.parts.forEach((title, part) => {
    const rows = r.rows.filter((x) => inPart(x, part));
    if (rows.length) box.append(el('h3', '', title), table(rows, true, r.rows));
  });
  const [compared, changed] = one.look;
  box.append(el('p', changed ? 'error' : 'dim', changed ? fill(T.lookBad, { n: number(compared), k: number(changed) }) : T.lookOk));
  if (final) box.append(el('p', 'dim', T.full));
  $('result').replaceChildren(box);
  $('printed').textContent = '$ python your_chart.py ' + one.names.join(' ') + (n === ALL ? '' : ' ' + n) + '\n' + r.printed;
  $('all').hidden = $('next').hidden = false;
  $('save').hidden = $('copy').hidden = !final;
  one.result = r;
  $('out').dataset.markets = n;
}

function clear() {
  $('out').hidden = false;
  delete $('out').dataset.markets;
  $('facts').replaceChildren();
  $('result').replaceChildren();
  $('save').hidden = $('copy').hidden = $('all').hidden = $('chartMore').hidden = $('next').hidden = true;
  clearRule();
}

/** Resolves once the chart has been read; the counting goes on after that. */
async function start(files, example, quiet) {
  const one = { place: 'chart', type: 'coins', files, example, names: files.map((f) => f.name), charts: [], done: [], queue: numbers(), tried: new Set(), show: showTable };
  one.gone = () => chart !== one;
  chart = one;
  mine = null;
  clear();
  $('headline').textContent = one.names.join(' + ');
  say('chart', T.python);
  fraction('chart', 0);
  if (!quiet) $('out').scrollIntoView({ block: 'start', behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' });
  let ask;
  try {
    crew[0] = crew[0] || hire();
    ask = await crew[0];
  } catch (e) {
    console.error(e);
    crew = [];
    parts = undefined;
    if (!one.gone()) fail('chart', T.offline);
    return false;
  }
  if (one.gone()) return false;
  say('chart', T.reading);
  try {
    const read = await ask.open(one);
    if (one.gone()) return false;
    if (read.error) {
      chart = null;
      fail('chart', reason(read.error));
      return false;
    }
    facts(one, read.notes);
    say('chart', T.counting);
    one.look = await ask('count');
    if (one.gone()) return false;
  } catch (e) {
    console.error(e);
    if (!one.gone()) fail('chart', T.broken);
    return false;
  }
  go(one, FIRST);
  return true;
}

// --- files and buttons
async function take(list) {
  const files = [];
  for (const file of list) files.push({ name: file.name.replace(/[/]/g, '_'), bytes: new Uint8Array(await file.arrayBuffer()) });
  if (!files.length) return;
  files.forEach((file, i) => { // two files of the same name
    if (files.slice(0, i).some((x) => x.name === file.name)) file.name = i + 1 + '-' + file.name;
  });
  if (files.some((f) => /[.]xlsx?$/i.test(f.name))) {
    chart = null;
    clear();
    fail('chart', T.excel);
    return;
  }
  await start(files, false);
}

$('choose').onclick = () => $('file').click();
$('file').onchange = (e) => take([...e.target.files]).finally(() => { e.target.value = ''; });
addEventListener('dragover', (e) => {
  e.preventDefault();
  $('drop').classList.add('over');
});
for (const type of ['dragleave', 'drop']) addEventListener(type, () => $('drop').classList.remove('over'));
addEventListener('drop', (e) => {
  if (!e.dataTransfer.files.length) return;
  e.preventDefault();
  take([...e.dataTransfer.files]);
});
async function madeUp(quiet) {
  let answer;
  try {
    answer = await load('examples/random_tradingview.csv');
  } catch (e) {
    console.error(e);
    clear();
    fail('chart', T.offline);
    return false;
  }
  return start([{ name: 'made_up_chart.csv', bytes: new Uint8Array(await answer.arrayBuffer()) }], true, quiet);
}
$('example').onclick = () => madeUp(false);
/** Several files are counted together. */
const candles = (one) => one.charts.reduce((sum, x) => sum + Number(x[0].replace(/,/g, '')), 0);

/** What the saved picture says. It is often seen without the page around it. web/picture.js draws it. */
function picture(one) {
  const words = T.share;
  const rows = one.result.rows.map((r) => ({ ...r, name: words.rules[r.key], verdict: r.verdict === 'too few' ? 'too few cases' : r.verdict }));
  const count = (verdict) => rows.filter((r) => r.verdict === verdict).length;
  const [more, less, judged] = [count('ABOVE'), count('BELOW'), rows.length - count('too few cases')];
  const n = number(candles(one));
  const days = one.charts.flatMap((x) => x.slice(-2)).sort();
  const [from, until] = [days[0], days[days.length - 1]];
  const rare = standsOut(more + less, one.result.as_many);
  return {
    tag: one.example ? words.made : '',
    about: one.example ? [words.random] : [one.names.map(symbolOf).join(' + '), words.candles(n), words.months(from, until)],
    hit: judged ? String(rare ? more : 0) : '?', of: judged ? words.of(judged) : '', found: rare && more > 0, lines: !judged ? words.nothing : rare ? words.lines(judged) : words.none(judged), after: judged > 0 && words.after,
    scale: words.scale, heads: words.heads, few: words.few, groups: words.groups.map(([title, when], part) => ({ title, when, rows: rows.filter((r) => inPart(r, part)) })).filter((x) => x.rows.length),
    notes: [words.wins, one.example ? words.madeNote : more + less ? words.outside(Math.round(one.result.as_many), more + less) : words.inside],
    invite: words.invite, address: HOME,
  };
}
$('save').onclick = () => {
  const name = $('save').textContent;
  $('save').textContent = T.saving;
  drawPicture(picture(chart)).toBlob((blob) => {
    const link = el('a');
    link.href = URL.createObjectURL(blob);
    link.download = 'signals-vs-luck-' + bare(chart.names[0]) + '.png';
    link.click();
    $('save').textContent = name;
  }, 'image/png');
};
$('copy').onclick = async () => {
  const lines = [fill(T.copyHead, { name: chart.names.map(bare).join(' + ') })];
  for (const r of chart.result.rows) lines.push(T.rows[r.key] + ' • ' + r.text[0] + ' (' + fill(T.copyLuck, { low: r.text[1], high: r.text[2] }) + ', n=' + number(r.n) + ')');
  lines.push(T.copyEnd + 'https://' + HOME + '/');
  await navigator.clipboard.writeText(lines.join('\n'));
  const name = $('copy').textContent;
  $('copy').textContent = T.copied;
  setTimeout(() => { $('copy').textContent = name; }, 1800);
};

// --- the reader's own rule
$('rules').append(...Object.keys(RULES).map((key) => new Option(T.rules[key], key)));
if (zh) for (const key of Object.keys(RULES)) for (const [from, to] of T.comments) RULES[key] = RULES[key].split(from).join(to);
$('code').value = RULES.breakout;
$('rules').onchange = () => { $('code').value = RULES[$('rules').value]; };

function clearRule() {
  $('ruleResult').replaceChildren();
  delete $('own').dataset.markets;
  $('ruleMore').hidden = true;
  fraction('rule', null);
  say('rule', '');
}

/** The rule on the real chart, in a Python of its own that is stopped if the rule never ends */
async function tryRule(run) {
  guard = guard || hire();
  const ask = await guard;
  await ask.open(run.chart);
  if (run.gone()) return null;
  let clock;
  const late = new Promise((yes) => { clock = setTimeout(() => yes({ kind: 'slow' }), 1000 * PATIENCE); });
  const found = await Promise.race([ask('trial', run.code), late]);
  clearTimeout(clock);
  if (found.kind === 'slow') {
    ask.quit();
    guard = null;
  }
  return found;
}

function explain({ kind, error }) {
  if (kind === 'slow' || kind === 'name') return T[kind];
  if (kind === 'pairs') return T.pairs + error;
  if (/gets its prices by name/.test(error)) return T.lists + error.split('asks for: ')[1];
  return error + (/IndexError/.test(error) ? '\n' + T.later : /ModuleNotFound/.test(error) ? '\n' + T.plain : '');
}

async function showRule(run) {
  const r = await (await guard)('judge', run.done);
  if (run.gone()) return;
  const n = run.done.length;
  const final = n >= ALL;
  const box = el('div');
  if (r.row) {
    if (run.found.peeking) r.row.verdict = 'invalid';
    const verdict = r.row.verdict;
    if (run.found.peeking) box.append(el('h3', 'error', T.peeking), el('p', '', T.peekingNote));
    else box.append(el('h3', '', final ? T.mine[verdict] : T.early), el('p', '', final ? fill(T.mineNote[verdict], { m: number(1000 * Math.ceil((30 / r.row.n) * candles(run.chart) / 1000)) }) : fill(T.earlyNote, { n: number(n) })));
    if (final && run.chart.tried.size > 1) box.append(el('p', '', fill(T.tried, { k: run.chart.tried.size, p: Math.round(100 * (1 - 0.975 ** run.chart.tried.size)) })));
    if (run.chart.example) box.append(el('p', '', T.made));
    const rows = table([r.row], true);
    rows.querySelector('.row:last-child .name').append(el('small', '', fill(T.judged, { n: run.found.ahead })));
    box.append(legend([r.row], true), rows);
  } else box.append(el('p', '', T.ruleNone));
  const text = el('details');
  text.append(el('summary', '', T.printedRule), el('pre', '', r.printed));
  box.append(text);
  $('ruleResult').replaceChildren(box);
  $('own').dataset.markets = n;
}

$('run').onclick = async () => {
  const code = $('code').value;
  if (!chart && !(await madeUp(true))) return;
  const one = chart;
  const run = { place: 'rule', type: 'flips', chart: one, code, done: [], queue: numbers(), taught: new Set(), show: showRule };
  run.gone = () => mine !== run || chart !== one;
  mine = run;
  clearRule();
  say('rule', (one.example ? T.noFile + ' ' : '') + T.trying);
  fraction('rule', 0);
  let found;
  try {
    found = await tryRule(run);
  } catch (e) {
    console.error(e);
    guard = null;
    if (!run.gone()) fail('rule', T.broken);
    return;
  }
  if (run.gone() || !found) return;
  if (found.kind) return fail('rule', explain(found));
  if (!found.judged) return fail('rule', T.ruleNone);
  run.found = found;
  one.tried.add(code);
  return go(run, FIRST);
};

// --- the Fed's rates, from the files that the studies have written
(async () => {
  const [one, two] = await Promise.all(['indicator_count', 'candle_count'].map(async (name) => (await load('results/' + name + '.txt')).text()));
  const keys = { 'Golden cross': 'golden', '200-day average': 'average', MACD: 'macd', RSI: 'rsi', 'Bollinger bands': 'bollinger', '20-day breakout': 'breakout' };
  const rows = [];
  const add = (key, n, real, low, high) => rows.push({ key, n: Number(n.replace(/,/g, '')), real: +real, low: +low, high: +high, text: [real, low, high].map((x) => x + '%'),
                                                       verdict: +real > +high ? 'ABOVE' : +real < +low ? 'BELOW' : 'inside' });
  for (const line of one.slice(one.indexOf('all years'), one.indexOf('until 1998')).split('\n')) {
    const m = line.match(/^ {2}(.+?) +both +([0-9,]+) signals +right +([0-9.]+)[+-]? +coin +[0-9.]+ [(]([0-9.]+) to ([0-9.]+)[)]/);
    if (m && keys[m[1]]) add(keys[m[1]], ...m.slice(2));
  }
  const all = two.match(/^All together +([0-9,]+) +[0-9,]+ +[0-9,]+ +([0-9.]+)% +([0-9.]+)% to +([0-9.]+)%/m);
  if (all) add('patterns', ...all.slice(1));
  const [, from, to] = one.match(/days from ([0-9-]+) to ([0-9-]+)/);
  if (rows.length < 7) return;
  const inside = rows.filter((r) => !outside(r)).length;
  $('fedText').textContent = fill(T.fed, { from, to, what: fill(inside === rows.length ? T.fedNone : T.fedSome, { inside, n: rows.length }) });
  $('fedTable').replaceChildren(legend(rows, false), table(rows, false));
})().catch((e) => console.error(e)); // the picture stays
