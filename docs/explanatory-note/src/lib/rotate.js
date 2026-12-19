// Поворот широких схем на 90° против часовой стрелки для приложений на книжных листах:
// лист читается поворотом по часовой стрелке, как требует ГОСТ 2.105.
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');

// [исходный файл без расширения относительно docs/, имя результата]
const LIST = [
  ['business-process/bpmn/as-is-publication', 'bpmn-as-is-publication'],
  ['business-process/bpmn/as-is-servers', 'bpmn-as-is-servers'],
  ['business-process/bpmn/to-be-publication', 'bpmn-to-be-publication'],
  ['business-process/bpmn/to-be-servers', 'bpmn-to-be-servers'],
  ['explanatory-note/src/diagrams/info', 'info'],
  ['explanatory-note/src/diagrams/dfd-0', 'dfd-0'],
  ['deployment/deployment', 'deployment'],
  ['uml/instance-state', 'instance-state'],
  ['classes/orchestrator-entities', 'cls-orchestrator-entities'],
  ['classes/projects-entities', 'cls-projects-entities'],
  ['data-model/projects', 'dm-projects'],
  ['data-model/moderation', 'dm-moderation'],
  ['data-model/orchestrator', 'dm-orchestrator'],
  ['data-model/orchestrator-policies', 'dm-orchestrator-policies'],
];

function svgSize(svg) {
  const vb = /viewBox="\s*([-\d.]+)[ ,]+([-\d.]+)[ ,]+([\d.]+)[ ,]+([\d.]+)\s*"/.exec(svg);
  const w = /<svg[^>]*\swidth="([\d.]+)(px)?"/.exec(svg);
  const h = /<svg[^>]*\sheight="([\d.]+)(px)?"/.exec(svg);
  if (w && h) return { w: +w[1], h: +h[1] };
  if (vb) return { w: +vb[3], h: +vb[4] };
  throw new Error('нет размеров SVG');
}

function rotateSvg(src) {
  let svg = fs.readFileSync(src, 'utf8').replace(/<\?xml[^>]*\?>/, '').replace(/<!DOCTYPE[^>]*>/, '');
  const { w, h } = svgSize(svg);
  // вложенному SVG задаются явные размеры, чтобы поворот не зависел от его единиц
  svg = svg.replace(/<svg\b([^>]*)>/, (m, attrs) => {
    attrs = attrs.replace(/\s(width|height|x|y)="[^"]*"/g, '');
    return `<svg${attrs} x="0" y="0" width="${w}" height="${h}">`;
  });
  return `<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="${h}" height="${w}" viewBox="0 0 ${h} ${w}"><g transform="translate(0 ${w}) rotate(-90)">${svg}</g></svg>`;
}

function build(root, work) {
  const docs = path.resolve(root, '..', '..');
  const dir = path.join(work, 'rot');
  fs.mkdirSync(dir, { recursive: true });
  for (const [src, name] of LIST) {
    const base = path.join(docs, src);
    const outPng = path.join(dir, name + '.png');
    if (fs.existsSync(outPng) && fs.statSync(outPng).mtimeMs > fs.statSync(base + '.png').mtimeMs) continue;
    execFileSync('magick', [base + '.png', '-rotate', '-90', outPng]);
    if (fs.existsSync(base + '.svg')) fs.writeFileSync(path.join(dir, name + '.svg'), rotateSvg(base + '.svg'));
  }
}

module.exports = { build };
