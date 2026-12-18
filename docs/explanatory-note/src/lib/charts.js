// Графики записки: монохромные SVG в стиле остальных иллюстраций (Times New Roman),
// растровая копия для редакторов без поддержки SVG делается rsvg-convert.
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const M = require('../data/measurements.json');
const { compute } = require('./econ');

const FONT = 'font-family="Times New Roman"';
const esc = (s) => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;');
const num = (x, d = 0) => Number(x).toFixed(d).replace('.', ',');

function save(dir, name, svg, wpx) {
  const f = path.join(dir, name + '.svg');
  fs.writeFileSync(f, svg);
  execFileSync('rsvg-convert', ['-w', String(wpx), '-o', path.join(dir, name + '.png'), f]);
}

/** Рост числа исправленных дефектов по неделям и кривая модели Гоэля–Окумото. */
function reliabilityChart() {
  const W = 760, H = 420, ml = 70, mr = 20, mt = 20, mb = 70;
  const cum = M.defects.weeklyCum;
  const { a, b } = M.defects.go;
  const n = cum.length, horizon = n + 16;
  const ymax = 80;
  const X = (w) => ml + ((W - ml - mr) * w) / horizon;
  const Y = (v) => H - mb - ((H - mt - mb) * v) / ymax;
  const p = [];
  // сетка и оси
  for (let v = 0; v <= ymax; v += 10) {
    p.push(`<line x1="${ml}" y1="${Y(v)}" x2="${W - mr}" y2="${Y(v)}" stroke="#bbb" stroke-width="0.6"/>`);
    p.push(`<text x="${ml - 8}" y="${Y(v) + 5}" font-size="15" text-anchor="end" ${FONT}>${v}</text>`);
  }
  for (let w = 0; w <= horizon; w += 4) {
    p.push(`<line x1="${X(w)}" y1="${H - mb}" x2="${X(w)}" y2="${H - mb + 5}" stroke="#000"/>`);
    p.push(`<text x="${X(w)}" y="${H - mb + 22}" font-size="15" text-anchor="middle" ${FONT}>${w}</text>`);
  }
  p.push(`<line x1="${ml}" y1="${H - mb}" x2="${W - mr}" y2="${H - mb}" stroke="#000" stroke-width="1.2"/>`);
  p.push(`<line x1="${ml}" y1="${mt}" x2="${ml}" y2="${H - mb}" stroke="#000" stroke-width="1.2"/>`);
  p.push(`<text x="${(ml + W - mr) / 2}" y="${H - 18}" font-size="16" text-anchor="middle" ${FONT}>Неделя от начала учёта исправлений (06.04.2026)</text>`);
  p.push(`<text transform="translate(18 ${(mt + H - mb) / 2}) rotate(-90)" font-size="16" text-anchor="middle" ${FONT}>Исправлено дефектов, нарастающим итогом</text>`);
  // асимптота a
  p.push(`<line x1="${ml}" y1="${Y(a)}" x2="${W - mr}" y2="${Y(a)}" stroke="#000" stroke-dasharray="2 4" stroke-width="1"/>`);
  p.push(`<text x="${W - mr - 4}" y="${Y(a) - 6}" font-size="15" text-anchor="end" ${FONT}>a = ${num(a, 1)}</text>`);
  // ступенчатый ряд
  let d = `M ${X(0)} ${Y(0)}`;
  cum.forEach((v, i) => { d += ` H ${X(i + 1)} V ${Y(v)}`; });
  p.push(`<path d="${d}" fill="none" stroke="#000" stroke-width="2"/>`);
  // модель
  let m = '';
  for (let w = 0; w <= horizon; w += 0.25) m += `${m ? ' L' : 'M'} ${X(w).toFixed(1)} ${Y(a * (1 - Math.exp(-b * w))).toFixed(1)}`;
  p.push(`<path d="${m}" fill="none" stroke="#000" stroke-width="1.6" stroke-dasharray="9 5"/>`);
  p.push(`<line x1="${X(n)}" y1="${mt}" x2="${X(n)}" y2="${H - mb}" stroke="#000" stroke-width="0.8" stroke-dasharray="1 3"/>`);
  // легенда
  const lx = ml + 20, ly = mt + 14;
  p.push(`<rect x="${lx - 8}" y="${ly - 14}" width="330" height="56" fill="#fff" stroke="#000" stroke-width="0.8"/>`);
  p.push(`<line x1="${lx}" y1="${ly}" x2="${lx + 40}" y2="${ly}" stroke="#000" stroke-width="2"/><text x="${lx + 50}" y="${ly + 5}" font-size="15" ${FONT}>исправленные дефекты (история git)</text>`);
  p.push(`<line x1="${lx}" y1="${ly + 26}" x2="${lx + 40}" y2="${ly + 26}" stroke="#000" stroke-width="1.6" stroke-dasharray="9 5"/><text x="${lx + 50}" y="${ly + 31}" font-size="15" ${FONT}>модель Гоэля–Окумото m(t)</text>`);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><rect width="100%" height="100%" fill="#fff"/>${p.join('')}</svg>`;
}

/** Годовая трудоёмкость операций до и после внедрения (горизонтальные столбцы). */
function laborChart() {
  const e = compute();
  const ops = e.ops;
  const W = 760, rowH = 46, mt = 20, ml = 300, mr = 70, mb = 84;
  const H = mt + rowH * ops.length + mb;
  const max = Math.ceil(Math.max(...ops.map((o) => o.Tb)) / 200) * 200;
  const X = (v) => ml + ((W - ml - mr) * v) / max;
  const p = [];
  for (let v = 0; v <= max; v += 200) {
    p.push(`<line x1="${X(v)}" y1="${mt}" x2="${X(v)}" y2="${H - mb}" stroke="#bbb" stroke-width="0.6"/>`);
    p.push(`<text x="${X(v)}" y="${H - mb + 20}" font-size="14" text-anchor="middle" ${FONT}>${v}</text>`);
  }
  const wrap = (s) => { const w = s.split(' '); const lines = ['']; for (const x of w) { if ((lines[lines.length - 1] + ' ' + x).length > 34) lines.push(x); else lines[lines.length - 1] = (lines[lines.length - 1] + ' ' + x).trim(); } return lines; };
  ops.forEach((o, i) => {
    const y = mt + i * rowH;
    const lines = wrap(o.name);
    lines.forEach((l, k) => p.push(`<text x="${ml - 8}" y="${y + rowH / 2 - (lines.length - 1) * 8 + k * 16 + 4}" font-size="14" text-anchor="end" ${FONT}>${esc(l)}</text>`));
    p.push(`<rect x="${ml}" y="${y + 6}" width="${X(o.Tb) - ml}" height="15" fill="#fff" stroke="#000"/>`);
    p.push(`<rect x="${ml}" y="${y + 23}" width="${Math.max(1, X(o.Tn) - ml)}" height="15" fill="#555" stroke="#000"/>`);
    p.push(`<text x="${X(o.Tb) + 5}" y="${y + 18}" font-size="13" ${FONT}>${num(o.Tb)}</text>`);
    p.push(`<text x="${X(o.Tn) + 5}" y="${y + 35}" font-size="13" ${FONT}>${num(o.Tn)}</text>`);
  });
  p.push(`<line x1="${ml}" y1="${mt}" x2="${ml}" y2="${H - mb}" stroke="#000" stroke-width="1.2"/>`);
  p.push(`<text x="${(ml + W - mr) / 2}" y="${H - mb + 42}" font-size="15" text-anchor="middle" ${FONT}>Годовая трудоёмкость, ч</text>`);
  const ly = H - 8;
  p.push(`<rect x="${ml}" y="${ly - 11}" width="22" height="12" fill="#fff" stroke="#000"/><text x="${ml + 28}" y="${ly}" font-size="14" ${FONT}>базовый вариант</text>`);
  p.push(`<rect x="${ml + 170}" y="${ly - 11}" width="22" height="12" fill="#555" stroke="#000"/><text x="${ml + 198}" y="${ly}" font-size="14" ${FONT}>с разработанной системой</text>`);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><rect width="100%" height="100%" fill="#fff"/>${p.join('')}</svg>`;
}

/** Задержка запроса адреса сервера в зависимости от интенсивности. */
function latencyChart() {
  const rows = M.load.filter((r) => r.name.includes('адреса') && r.succ === 1);
  const W = 760, H = 380, ml = 70, mr = 20, mt = 20, mb = 70;
  const groups = rows.map((r) => ({ label: `${r.rate}${r.name.includes('шлюзу') ? ' (шлюз)' : ''}`, p50: r.p50, p99: r.p99 })).filter((g) => g.p99 < 50);
  const ymax = 5;
  const bw = (W - ml - mr) / groups.length;
  const Y = (v) => H - mb - ((H - mt - mb) * v) / ymax;
  const p = [];
  for (let v = 0; v <= ymax; v += 1) {
    p.push(`<line x1="${ml}" y1="${Y(v)}" x2="${W - mr}" y2="${Y(v)}" stroke="#bbb" stroke-width="0.6"/>`);
    p.push(`<text x="${ml - 8}" y="${Y(v) + 5}" font-size="15" text-anchor="end" ${FONT}>${v}</text>`);
  }
  groups.forEach((g, i) => {
    const x = ml + i * bw + bw * 0.2;
    const w = bw * 0.28;
    p.push(`<rect x="${x}" y="${Y(g.p50)}" width="${w}" height="${Y(0) - Y(g.p50)}" fill="#fff" stroke="#000"/>`);
    p.push(`<rect x="${x + w + 4}" y="${Y(g.p99)}" width="${w}" height="${Y(0) - Y(g.p99)}" fill="#555" stroke="#000"/>`);
    p.push(`<text x="${x + w + 2}" y="${H - mb + 20}" font-size="14" text-anchor="middle" ${FONT}>${esc(g.label)}</text>`);
  });
  p.push(`<line x1="${ml}" y1="${H - mb}" x2="${W - mr}" y2="${H - mb}" stroke="#000" stroke-width="1.2"/>`);
  p.push(`<line x1="${ml}" y1="${mt}" x2="${ml}" y2="${H - mb}" stroke="#000" stroke-width="1.2"/>`);
  p.push(`<text x="${(ml + W - mr) / 2}" y="${H - mb + 44}" font-size="15" text-anchor="middle" ${FONT}>Интенсивность, запросов в секунду</text>`);
  p.push(`<text transform="translate(20 ${(mt + H - mb) / 2}) rotate(-90)" font-size="15" text-anchor="middle" ${FONT}>Задержка, мс</text>`);
  const ly = H - 8;
  p.push(`<rect x="${ml}" y="${ly - 11}" width="22" height="12" fill="#fff" stroke="#000"/><text x="${ml + 28}" y="${ly}" font-size="14" ${FONT}>медиана</text>`);
  p.push(`<rect x="${ml + 120}" y="${ly - 11}" width="22" height="12" fill="#555" stroke="#000"/><text x="${ml + 148}" y="${ly}" font-size="14" ${FONT}>99-й процентиль</text>`);
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}"><rect width="100%" height="100%" fill="#fff"/>${p.join('')}</svg>`;
}

function build(work) {
  const dir = path.join(work, 'charts');
  fs.mkdirSync(dir, { recursive: true });
  save(dir, 'reliability', reliabilityChart(), 2200);
  save(dir, 'labor', laborChart(), 2200);
  save(dir, 'latency', latencyChart(), 2200);
}

module.exports = { build };
if (require.main === module) build(path.join(__dirname, '..', 'build'));
