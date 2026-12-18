// Рамка листа по ГОСТ 2.104 (форма 2а) со штампом учёта и хранения по ГОСТ 19.602-78.
// Рисуется как SVG во весь лист A4; в документ вставляется плавающим изображением
// за текстом в верхнем колонтитуле. Номер листа ставит отдельный абзац-врезка (см. lib/docx.js).
const W = 210, H = 297;

/** SVG рамки для листов основной части. designation — обозначение документа в штампе. */
function frameSvg(designation) {
  const thick = 0.5, thin = 0.25;
  const L = 20, T = 5, R = W - 5, B = H - 5; // линии рамки, мм
  const sTop = B - 15; // верх основной надписи 15 мм
  const cols = [7, 10, 23, 15, 10]; // графы «Изм.», «Лист», «№ докум.», «Подп.», «Дата»
  const xs = [L];
  for (const c of cols) xs.push(xs[xs.length - 1] + c);
  const xSheet = R - 10; // графа «Лист»
  const font = 'font-family="Times New Roman" fill="#000"';
  const line = (x1, y1, x2, y2, w) => `<line x1="${x1}" y1="${y1}" x2="${x2}" y2="${y2}" stroke="#000" stroke-width="${w}"/>`;
  const text = (x, y, s, size, extra = '') => `<text x="${x}" y="${y}" font-size="${size}" text-anchor="middle" ${font} ${extra}>${s}</text>`;
  const p = [];
  p.push(`<rect x="${L}" y="${T}" width="${R - L}" height="${B - T}" fill="none" stroke="#000" stroke-width="${thick}"/>`);
  // основная надпись
  p.push(line(L, sTop, R, sTop, thick));
  for (let i = 1; i < xs.length; i++) p.push(line(xs[i], sTop, xs[i], B, i === xs.length - 1 ? thick : thick));
  p.push(line(xSheet, sTop, xSheet, B, thick));
  p.push(line(L, sTop + 5, xs[xs.length - 1], sTop + 5, thin));
  p.push(line(L, sTop + 10, xs[xs.length - 1], sTop + 10, thick));
  p.push(line(xSheet, sTop + 7, R, sTop + 7, thin));
  const heads = ['Изм.', 'Лист', '№ докум.', 'Подп.', 'Дата'];
  heads.forEach((h, i) => p.push(text((xs[i] + xs[i + 1]) / 2, B - 1.3, h, 2.6)));
  p.push(text((xSheet + R) / 2, sTop + 4.8, 'Лист', 2.6));
  p.push(text((xs[xs.length - 1] + xSheet) / 2, sTop + 9.6, designation, 5));
  // графы учёта и хранения на левом поле
  const fx1 = 8, fx2 = 13, fx3 = L;
  const fields = [['Инв. № подл.', 25], ['Подп. и дата', 35], ['Взам. инв. №', 25], ['Инв. № дубл.', 25], ['Подп. и дата', 35]];
  let y = B;
  const top = B - fields.reduce((s, f) => s + f[1], 0);
  p.push(`<rect x="${fx1}" y="${top}" width="${fx3 - fx1}" height="${B - top}" fill="none" stroke="#000" stroke-width="${thick}"/>`);
  p.push(line(fx2, top, fx2, B, thick));
  for (const [label, h] of fields) {
    const y2 = y - h;
    p.push(line(fx1, y2, fx3, y2, thick));
    const cx = (fx1 + fx2) / 2 + 0.9, cy = (y + y2) / 2;
    p.push(text(cx, cy, label, 2.6, `transform="rotate(-90 ${cx} ${cy})"`));
    y = y2;
  }
  return `<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg" width="${W}mm" height="${H}mm" viewBox="0 0 ${W} ${H}">
${p.join('\n')}
</svg>`;
}

module.exports = { frameSvg, W, H };
