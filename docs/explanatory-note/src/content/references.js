// Список использованных источников — в порядке первого упоминания в тексте.
const L = require('../lib/docx');
const { D, P, FONT, tw } = L;
module.exports.blocks = (reg, SOURCES) => [
  { t: 'h1', text: 'Список использованных источников' },
  { t: 'raw', make: (r) => {
    const unused = Object.keys(SOURCES).filter((k) => !reg.citeOrder.includes(k));
    if (unused.length) console.warn('Источники без ссылок в тексте:', unused.join(', '));
    return reg.citeOrder.map((k, i) => P([new D.TextRun({ text: `${i + 1}. ${SOURCES[k]}`, font: FONT })], { indent: { firstLine: L.INDENT } }));
  } },
];
