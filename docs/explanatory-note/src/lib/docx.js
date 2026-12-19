// Вёрстка пояснительной записки: из списка блоков (см. content/*.js) в объекты docx.
// Двухфазная обработка: сначала нумеруются рисунки, таблицы, формулы, приложения и источники
// (в порядке появления в тексте), затем блоки превращаются в абзацы и таблицы.
const fs = require('fs');
const path = require('path');
const D = require('docx');

const MM = 56.6929; // твипов в миллиметре
const tw = (mm) => Math.round(mm * MM);
const FONT = 'Times New Roman';
const PAGE = { w: 11906, h: 16838 };
// поля листов с рамкой: текст отступает от линий рамки и не заходит на основную надпись
const MAIN_MARGIN = { left: tw(30), right: tw(15), top: tw(20), bottom: tw(28), header: tw(8), footer: tw(6) };
// поля информационной части (без рамки) — по таблице 1.1 методических указаний
const FRONT_MARGIN = { left: tw(20), right: tw(10), top: tw(20), bottom: tw(20), header: tw(8), footer: tw(5) };
const TEXT_W = PAGE.w - MAIN_MARGIN.left - MAIN_MARGIN.right; // ширина текста, твипы
const TEXT_H_MM = (PAGE.h - MAIN_MARGIN.top - MAIN_MARGIN.bottom) / MM;
const LINE15 = 360; // полуторный интервал
const INDENT = tw(12.5);
const NBSP = ' ';

// ───────────────────────── состояние нумерации ─────────────────────────
class Registry {
  constructor(sources) {
    this.sources = sources; // ключ -> описание
    this.citeOrder = []; // ключи в порядке первого упоминания
    this.ids = {}; // fig:x -> '1.2', tab:x -> ..., eq:x, app:x
    this.counts = { fig: 0, tab: 0, eq: 0, app: 0 };
  }
  cite(key) {
    if (!this.sources[key]) throw new Error('Нет источника: ' + key);
    let i = this.citeOrder.indexOf(key);
    if (i < 0) { this.citeOrder.push(key); i = this.citeOrder.length - 1; }
    return i + 1;
  }
}

// Ссылки на источники в тексте: [@key], [@key, с. 12], [@a; @b]
const CITE_RE = /\[(@[^\]]+)\]/g;
function scanCites(reg, s) {
  if (typeof s !== 'string') return;
  for (const m of s.matchAll(CITE_RE)) {
    for (const part of m[1].split(';')) {
      const k = part.trim().replace(/^@/, '').split(',')[0].trim();
      reg.cite(k);
    }
  }
}
function resolveText(reg, s) {
  s = s.replace(CITE_RE, (_, body) => {
    const parts = body.split(';').map((p) => {
      const [k, ...rest] = p.trim().replace(/^@/, '').split(',');
      const n = reg.cite(k.trim());
      return rest.length ? `${n},${NBSP}${rest.join(',').trim()}` : String(n);
    });
    return '[' + parts.join(', ') + ']';
  });
  s = s.replace(/\{(fig|tab|eq|app|src):([\w-]+)\}/g, (_, kind, id) => {
    if (kind === 'src') return String(reg.cite(id));
    const v = reg.ids[kind + ':' + id];
    if (v === undefined) throw new Error('Неизвестная ссылка ' + kind + ':' + id);
    return v;
  });
  return s;
}

// ───────────────────────── строчная разметка ─────────────────────────
// **жирный**, *курсив*, `моноширинный`, ^{верхний}, _{нижний}
function runs(reg, s, base = {}) {
  s = resolveText(reg, s);
  const out = [];
  const re = /(\*\*[^*]+\*\*|\*[^*]+\*|`[^`]+`|\^\{[^}]*\}|_\{[^}]*\})/g;
  let last = 0;
  for (const m of s.matchAll(re)) {
    if (m.index > last) out.push(new D.TextRun({ text: s.slice(last, m.index), font: FONT, ...base }));
    const t = m[0];
    if (t.startsWith('**')) out.push(new D.TextRun({ text: t.slice(2, -2), bold: true, font: FONT, ...base }));
    else if (t.startsWith('`')) out.push(new D.TextRun({ text: t.slice(1, -1), font: 'Courier New', ...base, size: base.size ? base.size - 2 : 22 }));
    else if (t.startsWith('^{')) out.push(new D.TextRun({ text: t.slice(2, -1), superScript: true, font: FONT, ...base }));
    else if (t.startsWith('_{')) out.push(new D.TextRun({ text: t.slice(2, -1), subScript: true, font: FONT, ...base }));
    else out.push(new D.TextRun({ text: t.slice(1, -1), italics: true, font: FONT, ...base }));
    last = m.index + t.length;
  }
  if (last < s.length) out.push(new D.TextRun({ text: s.slice(last), font: FONT, ...base }));
  return out;
}

// ───────────────────────── формулы (OMML) ─────────────────────────
// Мини-язык: X_{i}, X^{2}, \frac{a}{b}, \(...\) — скобки, остальное — как есть.
function mathParse(s) {
  let i = 0;
  const group = () => { // читает {...}
    if (s[i] !== '{') throw new Error('ожидалась { в формуле: ' + s);
    let depth = 0, start = ++i;
    for (; i < s.length; i++) {
      if (s[i] === '{') depth++;
      else if (s[i] === '}') { if (depth === 0) break; depth--; }
    }
    const inner = s.slice(start, i); i++;
    return mathParse(inner);
  };
  const out = [];
  let buf = '';
  const flush = () => { if (buf) { out.push(new D.MathRun(buf)); buf = ''; } };
  // присоединяет индекс к последнему символу буфера
  const takeBase = () => {
    if (buf) { const ch = buf.slice(-1); buf = buf.slice(0, -1); flush(); return [new D.MathRun(ch)]; }
    return [out.pop()];
  };
  while (i < s.length) {
    if (s.startsWith('\\frac', i)) { flush(); i += 5; const a = group(); const b = group(); out.push(new D.MathFraction({ numerator: a, denominator: b })); continue; }
    if (s.startsWith('\\(', i)) { flush(); i += 2; let depth = 0, st = i; for (; i < s.length; i++) { if (s.startsWith('\\(', i)) depth++; if (s.startsWith('\\)', i)) { if (!depth) break; depth--; } } const inner = s.slice(st, i); i += 2; out.push(new D.MathRoundBrackets({ children: mathParse(inner) })); continue; }
    const c = s[i];
    if (c === '_' && s[i + 1] === '{') { const base = takeBase(); i++; const sub = group(); if (s[i] === '^' && s[i + 1] === '{') { i++; const sup = group(); out.push(new D.MathSubSuperScript({ children: base, subScript: sub, superScript: sup })); } else out.push(new D.MathSubScript({ children: base, subScript: sub })); continue; }
    if (c === '^' && s[i + 1] === '{') { const base = takeBase(); i++; const sup = group(); out.push(new D.MathSuperScript({ children: base, superScript: sup })); continue; }
    buf += c; i++;
  }
  flush();
  return out;
}

// ───────────────────────── размеры изображений ─────────────────────────
function pngSize(file) {
  const b = fs.readFileSync(file);
  return { w: b.readUInt32BE(16), h: b.readUInt32BE(20) };
}
function jpgSize(file) {
  const b = fs.readFileSync(file);
  let i = 2;
  while (i < b.length) {
    if (b[i] !== 0xff) { i++; continue; }
    const m = b[i + 1];
    if (m >= 0xc0 && m <= 0xc3) return { h: b.readUInt16BE(i + 5), w: b.readUInt16BE(i + 7) };
    i += 2 + b.readUInt16BE(i + 2);
  }
  throw new Error('jpg size ' + file);
}
const px = (mm) => Math.round((mm / 25.4) * 96);

/** Изображение: SVG c PNG-заменой, если есть оба файла; иначе PNG/JPG. widthMm — желаемая ширина. */
function imageRun(base, widthMm, maxHmm, measureOnly = false) {
  const svg = base + '.svg', png = base + '.png', jpg = base + '.jpg';
  let raster, rtype;
  if (fs.existsSync(png)) { raster = png; rtype = 'png'; } else if (fs.existsSync(jpg)) { raster = jpg; rtype = 'jpg'; } else throw new Error('нет изображения ' + base);
  const sz = rtype === 'png' ? pngSize(raster) : jpgSize(raster);
  let w = widthMm, h = (widthMm * sz.h) / sz.w;
  if (maxHmm && h > maxHmm) { w = (w * maxHmm) / h; h = maxHmm; }
  const transformation = { width: px(w), height: px(h) };
  // Метки пагинации требуют только размеров. Чистовой проход встраивает оригинал.
  if (measureOnly) return new D.ImageRun({ type: 'png', data: Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNk+A8AAQUBAScY42YAAAAASUVORK5CYII=', 'base64'), transformation });
  const data = fs.readFileSync(raster);
  if (fs.existsSync(svg)) {
    const svgData = fs.readFileSync(svg);
    // SVG из draw.io используют CSS-функцию light-dark(), которую OnlyOffice/Word заливают чёрным — для них берём PNG
    if (!svgData.includes('light-dark(')) {
      return new D.ImageRun({ type: 'svg', data: svgData, transformation, fallback: { type: rtype, data } });
    }
  }
  return new D.ImageRun({ type: rtype, data, transformation });
}

// ───────────────────────── абзацы ─────────────────────────
const P = (children, o = {}) => new D.Paragraph({
  children,
  alignment: o.align ?? D.AlignmentType.JUSTIFIED,
  indent: o.indent ?? { firstLine: INDENT },
  spacing: { line: o.line ?? LINE15, before: o.before ?? 0, after: o.after ?? 0 },
  keepNext: o.keepNext, keepLines: o.keepLines, pageBreakBefore: o.pageBreakBefore,
  tabStops: o.tabStops, numbering: o.numbering, heading: o.heading, outlineLevel: o.outlineLevel, style: o.style,
});

function border(sz = 4) { const b = { style: D.BorderStyle.SINGLE, size: sz, color: '000000' }; return { top: b, bottom: b, left: b, right: b }; }
const NOBORDER = (() => { const b = { style: D.BorderStyle.NONE, size: 0, color: 'FFFFFF' }; return { top: b, bottom: b, left: b, right: b, insideHorizontal: b, insideVertical: b }; })();

// ───────────────────────── фаза 1: нумерация ─────────────────────────
function prepass(blocks, reg) {
  let chap = null; // '1', '2' … или 'П3'
  for (const b of blocks) {
    if (b.t === 'h1') chap = b.num ?? null;
    if (b.t === 'app') { reg.counts.app++; b._n = reg.counts.app; chap = 'П' + b._n; reg.ids['app:' + b.id] = String(b._n); }
    if (b.t === 'h1' && b.num) { reg.counts.fig = 0; reg.counts.tab = 0; reg.counts.eq = 0; }
    if (b.t === 'app') { reg.counts.fig = 0; reg.counts.tab = 0; reg.counts.eq = 0; }
    const pref = chap ? chap + '.' : '';
    if (b.t === 'fig' || b.t === 'code') { reg.counts.fig++; b._n = pref + reg.counts.fig; if (b.id) reg.ids['fig:' + b.id] = b._n; }
    if (b.t === 'tab') { reg.counts.tab++; b._n = pref + reg.counts.tab; if (b.id) reg.ids['tab:' + b.id] = b._n; }
    if (b.t === 'eq') { reg.counts.eq++; b._n = (chap ?? '') + (chap ? '.' : '') + reg.counts.eq; if (b.id) reg.ids['eq:' + b.id] = b._n; }
  }
  // источники — строго в порядке появления ссылок в тексте
  const walk = (v) => { if (typeof v === 'string') scanCites(reg, v); else if (Array.isArray(v)) v.forEach(walk); else if (v && typeof v === 'object') for (const k of Object.keys(v)) if (!k.startsWith('_') && k !== 'm') walk(v[k]); };
  for (const b of blocks) walk(b);
}

// ───────────────────────── фаза 2: вёрстка ─────────────────────────
class Renderer {
  constructor(reg, opts) {
    this.reg = reg;
    this.opts = opts; // { root, markers: bool, splits: {tabN: [rowIdx…]} , pageOf: fn}
    this.listInstance = 0;
    this.headingNo = 0;
    this.tableNo = 0;
    this.stats = { fig: 0, tab: 0, app: 0, headings: [], tables: [] };
  }
  marker(id) {
    // невидимая метка для поиска страницы в PDF (только во вспомогательных проходах)
    if (!this.opts.markers) return [];
    return [new D.TextRun({ text: `⟦${id}⟧`, size: 2, color: 'FFFFFF', font: FONT })];
  }
  heading(b) {
    const id = 'H' + (++this.headingNo);
    const level = { h1: 0, h2: 1, h3: 2, h4: 3, app: 0 }[b.t];
    const text = b.t === 'app' ? null : resolveText(this.reg, b.text);
    this.stats.headings.push({ id, level, text: b.t === 'app' ? `Приложение ${b._n} ${b.title}` : (b.num ? b.num + ' ' : '') + text, toc: b.toc !== false });
    if (b.t === 'app') {
      return [
        P([new D.TextRun({ text: `ПРИЛОЖЕНИЕ ${b._n}`, bold: true, font: FONT }), ...this.marker(id)], { align: D.AlignmentType.CENTER, indent: { firstLine: 0 }, pageBreakBefore: true, after: 120, keepNext: true, outlineLevel: 0 }),
        P([new D.TextRun({ text: b.title, bold: true, font: FONT })], { align: D.AlignmentType.CENTER, indent: { firstLine: 0 }, after: 360, keepNext: true }),
      ];
    }
    if (b.t === 'h1') {
      const label = (b.num ? b.num + ' ' : '') + text.toUpperCase();
      return [P([new D.TextRun({ text: label, bold: true, font: FONT }), ...this.marker(id)], { align: D.AlignmentType.CENTER, indent: { firstLine: 0 }, pageBreakBefore: b.noBreak ? false : true, after: 360, keepNext: true, outlineLevel: 0 })];
    }
    const ind = { h2: 5, h3: 7.5, h4: 10 }[b.t];
    const sp = { h2: 240, h3: 120, h4: 120 }[b.t];
    return [P([new D.TextRun({ text: (b.num ? b.num + ' ' : '') + text, bold: true, font: FONT }), ...this.marker(id)], { align: D.AlignmentType.LEFT, indent: { firstLine: tw(ind) }, line: 240, before: sp, after: sp, pageBreakBefore: b.pageBreak, keepNext: true, keepLines: true, outlineLevel: level })];
  }
  para(b) {
    const al = b.align ? { left: D.AlignmentType.LEFT, center: D.AlignmentType.CENTER, right: D.AlignmentType.RIGHT }[b.align] : undefined;
    const parts = runs(this.reg, b.text);
    if (b.footnote) parts.push(new D.FootnoteReferenceRun(b.footnote.id));
    return [P(parts, { keepLines: b.keepLines, keepNext: b.keepNext, indent: b.noIndent ? { firstLine: 0 } : undefined, align: al })];
  }
  list(b) {
    const inst = ++this.listInstance;
    const ref = b.ordered ? (b.style === 'alpha' ? 'alpha' : 'num') : 'dash';
    return b.items.map((it, k) => P(runs(this.reg, it), { numbering: { reference: ref, level: 0, instance: inst }, indent: { left: tw(19), hanging: tw(6.5) }, keepNext: b.keepNext || (k === 0 && false) }));
  }
  figure(b) {
    this.stats.fig++;
    const maxH = b.maxH ?? TEXT_H_MM - 45;
    const img = imageRun(path.join(this.opts.root, b.file), b.w ?? 160, maxH, this.opts.markers);
    return [
      P([img], { align: D.AlignmentType.CENTER, indent: { firstLine: 0 }, line: 240, before: 120, keepNext: true }),
      P([new D.TextRun({ text: `Рисунок ${b._n} – ${resolveText(this.reg, b.caption)}`, font: FONT, size: 20 })], { align: D.AlignmentType.CENTER, indent: { firstLine: 0 }, line: 240, before: 120, after: 120 }),
    ];
  }
  code(b) {
    this.stats.fig++;
    const lines = b.lines.split('\n');
    const cellParas = lines.map((l) => new D.Paragraph({ children: [new D.TextRun({ text: l.replace(/ /g, NBSP) || NBSP, font: 'Courier New', size: 18 })], spacing: { line: 240, before: 0, after: 0 }, keepNext: true, keepLines: true }));
    const t = new D.Table({ width: { size: TEXT_W, type: D.WidthType.DXA }, columnWidths: [TEXT_W], rows: [new D.TableRow({ children: [new D.TableCell({ children: cellParas, width: { size: TEXT_W, type: D.WidthType.DXA }, borders: border(), margins: { left: tw(2), right: tw(2), top: tw(1), bottom: tw(1) } })] })] });
    return [
      P([new D.TextRun({ text: '', font: FONT })], { line: 240, before: 60, keepNext: true, indent: { firstLine: 0 } }),
      t,
      P([new D.TextRun({ text: `Рисунок ${b._n} – ${resolveText(this.reg, b.caption)}`, font: FONT, size: 20 })], { align: D.AlignmentType.CENTER, indent: { firstLine: 0 }, line: 240, before: 120, after: 120 }),
    ];
  }
  equation(b) {
    const eqW = TEXT_W - tw(20);
    const math = new D.Math({ children: mathParse(b.m) });
    const row = new D.TableRow({ cantSplit: true, children: [
      new D.TableCell({ width: { size: eqW, type: D.WidthType.DXA }, verticalAlign: D.VerticalAlign.CENTER, borders: NOBORDER, children: [new D.Paragraph({ children: [math], alignment: D.AlignmentType.CENTER, spacing: { line: 240, before: 120, after: 120 } })] }),
      new D.TableCell({ width: { size: tw(20), type: D.WidthType.DXA }, verticalAlign: D.VerticalAlign.CENTER, borders: NOBORDER, children: [new D.Paragraph({ children: [new D.TextRun({ text: `(${b._n})`, font: FONT })], alignment: D.AlignmentType.RIGHT, spacing: { line: 240, before: 120, after: 120 } })] }),
    ] });
    const out = [new D.Table({ width: { size: TEXT_W, type: D.WidthType.DXA }, columnWidths: [eqW, tw(20)], borders: NOBORDER, rows: [row] })];
    if (b.where && b.where.length) {
      out.push(P([new D.TextRun({ text: 'где', font: FONT })], { indent: { firstLine: 0 }, keepNext: true }));
      b.where.forEach(([sym, desc], k) => {
        const symRuns = sym ? [new D.Math({ children: mathParse(sym) }), new D.TextRun({ text: ' – ', font: FONT })] : [];
        out.push(P([...symRuns, ...runs(this.reg, desc + (k === b.where.length - 1 ? '.' : ';'))], { indent: { firstLine: INDENT }, keepNext: k < b.where.length - 1 }));
      });
    }
    return out;
  }
  table(b) {
    this.stats.tab++;
    const tIndex = ++this.tableNo;
    const size = Math.max(10, b.font ?? 10) * 2;
    const totalW = TEXT_W;
    const sum = b.cols.reduce((a, c) => a + c, 0);
    const widths = b.cols.map((c) => Math.floor((c / sum) * totalW));
    widths[widths.length - 1] += totalW - widths.reduce((a, c) => a + c, 0);
    const align = (j) => ({ l: D.AlignmentType.LEFT, c: D.AlignmentType.CENTER, r: D.AlignmentType.RIGHT, j: D.AlignmentType.JUSTIFIED })[b.align?.[j] ?? 'l'];
    // Заголовок и шапка таблицы всегда держатся с первой строкой (keepNext на caption и header).
    // Целиком удерживаются только совсем короткие таблицы (до 3 строк); остальные переносятся
    // по строкам с оформлением «Продолжение таблицы», чтобы не оставлять пустую часть страницы.
    const nRows = b.rows.length;
    const keepRow = (i) => i < nRows - 1 && (i === 0 || i === nRows - 2 || nRows <= (b.keepMax ?? 3));
    const cell = (text, j, head, keep, markerId) => {
      const paras = String(text).split('\n').map((line) => new D.Paragraph({
        children: head ? [new D.TextRun({ text: resolveText(this.reg, line), bold: true, font: FONT, size })] : [...runs(this.reg, line, { size }), ...(markerId ? this.marker(markerId) : [])],
        alignment: head ? D.AlignmentType.CENTER : align(j), spacing: { line: 240, before: 0, after: 0 }, keepNext: keep,
      }));

      return new D.TableCell({ width: { size: widths[j], type: D.WidthType.DXA }, borders: border(), verticalAlign: head ? D.VerticalAlign.CENTER : D.VerticalAlign.TOP, margins: { left: tw(1.5), right: tw(1.5), top: tw(0.5), bottom: tw(0.5) }, children: paras });
    };
    const header = () => (b.headRows ?? [b.head]).map((hr) => new D.TableRow({ tableHeader: true, cantSplit: true, children: hr.map((h, j) => cell(h, j, true, true)) }));
    const n = b.rows.length;
    const rowsAll = b.rows.map((r, i) => new D.TableRow({ cantSplit: true, children: r.map((v, j) => cell(v, j, false, keepRow(i), j === 0 && this.opts.markers ? `T${tIndex}R${i}` : null)) }));
    const caption = (txt) => P([new D.TextRun({ text: txt, bold: true, font: FONT }), ...this.marker(`T${tIndex}C`)], { align: D.AlignmentType.LEFT, indent: { firstLine: 0 }, before: 120, after: 120, keepNext: true });
    this.stats.tables.push({ tIndex, n: b._n, rows: n });
    const splits = this.opts.splits?.[tIndex] ?? [];
    const bounds = [0, ...splits, n];
    const parts = [];
    for (let s = 0; s < bounds.length - 1; s++) {
      const slice = rowsAll.slice(bounds[s], bounds[s + 1]);
      if (!slice.length) continue;
      parts.push(s === 0
        ? caption(`Таблица ${b._n} – ${resolveText(this.reg, b.caption)}`)
        : P([new D.TextRun({ text: `Продолжение таблицы ${b._n}`, bold: true, font: FONT })], { align: D.AlignmentType.LEFT, indent: { firstLine: 0 }, pageBreakBefore: true, line: 240, before: 0, after: 120, keepNext: true }));
      parts.push(new D.Table({ width: { size: totalW, type: D.WidthType.DXA }, columnWidths: widths, rows: [...header(), ...slice] }));
    }
    parts.push(P([new D.TextRun({ text: '', font: FONT, size: 8 })], { line: 240, indent: { firstLine: 0 } }));
    return parts;
  }
  render(b) {
    switch (b.t) {
      case 'h1': case 'h2': case 'h3': case 'h4': case 'app': return this.heading(b);
      case 'p': return this.para(b);
      case 'list': return this.list(b);
      case 'fig': return this.figure(b);
      case 'code': return this.code(b);
      case 'eq': return this.equation(b);
      case 'tab': return this.table(b);
      case 'raw': return b.make(this);
      case 'pb': return [new D.Paragraph({ children: [new D.PageBreak()] })];
      case 'img': return [P([imageRun(path.join(this.opts.root, b.file), b.w ?? 165, b.maxH ?? TEXT_H_MM - 10, this.opts.markers)], { align: D.AlignmentType.CENTER, indent: { firstLine: 0 }, line: 240, pageBreakBefore: b.pageBreak })];
      default: throw new Error('неизвестный блок ' + b.t);
    }
  }
}

module.exports = { D, tw, MM, FONT, PAGE, MAIN_MARGIN, FRONT_MARGIN, TEXT_W, LINE15, INDENT, NBSP, Registry, prepass, Renderer, runs, resolveText, P, border, NOBORDER, imageRun, px, mathParse };
