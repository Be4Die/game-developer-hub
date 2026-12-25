// Сборка пояснительной записки ВКР: docs/Пояснительная_записка_ВКР.docx
// Запуск: NODE_PATH=../../presentation/src/node_modules node build.js
// Проходы: 1–8 — с невидимыми метками, LibreOffice рисует PDF, по нему находятся страницы
// заголовков и места разрыва длинных таблиц; последний проход — чистовой, без меток.
const fs = require('fs');
const path = require('path');
const { execFileSync } = require('child_process');
const L = require('./lib/docx');
const { D, tw, FONT, PAGE, MAIN_MARGIN, FRONT_MARGIN, TEXT_W, P, runs, NOBORDER, border } = L;
const { frameSvg } = require('./lib/frame');
const CFG = require('./config');

const ROOT = __dirname;
const OUT_DOCX = path.resolve(ROOT, '../../Пояснительная_записка_ВКР.docx');
const WORK = path.join(ROOT, 'build');
fs.mkdirSync(WORK, { recursive: true });

// ───────────────────────── подготовка изображений ─────────────────────────
function prepareAssets() {
  fs.writeFileSync(path.join(WORK, 'frame.svg'), frameSvg(CFG.designation));
  execFileSync('rsvg-convert', ['-d', '300', '-p', '300', '-o', path.join(WORK, 'frame.png'), path.join(WORK, 'frame.svg')]);
  require('./lib/charts').build(WORK);
  require('./lib/rotate').build(ROOT, WORK);
  // страницы технического задания для приложения
  const tz = path.join(WORK, 'tz');
  fs.mkdirSync(tz, { recursive: true });
  for (const f of fs.readdirSync(tz)) if (/^p-\d+\.png$/.test(f)) fs.unlinkSync(path.join(tz, f));
  execFileSync('pdftoppm', ['-r', '150', '-png', path.join(ROOT, '..', '..', 'Техническое_Задание_ВУЗ.pdf'), path.join(tz, 'p')]);
  for (const f of fs.readdirSync(tz)) {
    const m = /^p-0+(\d+)\.png$/.exec(f);
    if (m) fs.renameSync(path.join(tz, f), path.join(tz, `p-${m[1]}.png`));
  }
}

// ───────────────────────── источники и содержание ─────────────────────────
const SOURCES = require('./content/sources');
const BLOCKS = [
  ...require('./content/abbr'),
  ...require('./content/intro'),
  ...require('./content/ch1'),
  ...require('./content/ch2'),
  ...require('./content/ch3'),
  ...require('./content/ch4'),
  ...require('./content/ch5'),
  ...require('./content/ch6'),
  ...require('./content/conclusion'),
];
const APPENDIX = require('./content/appendix');

// ───────────────────────── информационная часть ─────────────────────────
const C = D.AlignmentType.CENTER, LEFT = D.AlignmentType.LEFT, J = D.AlignmentType.JUSTIFIED, R = D.AlignmentType.RIGHT;
const t = (text, o = {}) => new D.TextRun({ text, font: FONT, ...o });
const line = (children, o = {}) => P(Array.isArray(children) ? children : [t(children)], { align: o.align ?? LEFT, indent: { firstLine: 0, left: o.left ?? 0 }, line: o.line ?? 240, before: o.before ?? 0, after: o.after ?? 0, keepNext: o.keepNext, pageBreakBefore: o.pageBreakBefore, tabStops: o.tabStops });
const small = (s) => t(s, { size: 18 });
const blank = (n = 1) => Array.from({ length: n }, () => line(''));
const UL = (s, o = {}) => t(s, { underline: { type: D.UnderlineType.SINGLE }, ...o });

function universityHeader() {
  const logoPath = path.join(ROOT, 'img', 'astu-logo');
  const logoCell = new D.TableCell({
    width: { size: tw(34), type: D.WidthType.DXA }, borders: NOBORDER, verticalAlign: D.VerticalAlign.CENTER,
    children: [new D.Paragraph({ children: [L.imageRun(logoPath, 30, 32)], alignment: C, spacing: { line: 240, before: 0, after: 0 } })],
  });
  const textCell = new D.TableCell({
    width: { size: tw(146), type: D.WidthType.DXA }, borders: NOBORDER, verticalAlign: D.VerticalAlign.CENTER,
    children: [
      line([t('Федеральное агентство по рыболовству', { bold: true, italics: true, size: 22 })], { align: C }),
      line([t('Федеральное государственное бюджетное образовательное', { bold: true, italics: true, size: 22 })], { align: C }),
      line([t('учреждение высшего образования', { bold: true, italics: true, size: 22 })], { align: C }),
      line([t('«Астраханский государственный технический университет»', { bold: true, italics: true, size: 22 })], { align: C }),
      line([t('Система менеджмента качества в области образования, воспитания, науки и инноваций сертифицирована', { bold: true, size: 15 })], { align: C, before: 40 }),
      line([t('ООО «ДКС РУС» по ISO 9001 / ГОСТ Р ИСО 9001', { bold: true, size: 15 })], { align: C }),
    ],
  });
  return [
    new D.Table({
      width: { size: tw(180), type: D.WidthType.DXA }, columnWidths: [tw(34), tw(146)], borders: NOBORDER,
      rows: [new D.TableRow({ cantSplit: true, children: [logoCell, textCell] })],
    }),
    line('', { after: 120 }),
  ];
}

function titlePage() {
  const S = CFG.student, SV = CFG.supervisor;
  return [
    ...universityHeader(),
    line('Институт информационных технологий и коммуникаций', { align: LEFT, before: 180, after: 120 }),
    line([t('Направление подготовки '), UL('09.03.04 Программная инженерия')], { after: 120 }),
    line([t('Профиль '), UL('Разработка программно-информационных систем')], { after: 120 }),
    line([t('Кафедра '), UL('Автоматизированные системы обработки информации и управления')], { after: 480 }),
    line([t('ВЫПУСКНАЯ БАКАЛАВРСКАЯ РАБОТА', { bold: true, size: 28 })], { align: C, after: 240 }),
    line([UL(CFG.topic, { size: 28 })], { align: C, line: 300 }),
    line([small('(название темы)')], { align: C, after: 480 }),
    line([t('Работа выполнена обучающимся группы '), UL(S.group)], { left: tw(82) }),
    line([UL(S.fullName)], { left: tw(82), before: 80 }),
    line([small('(Фамилия Имя Отчество)')], { left: tw(82), after: 200 }),
    line('Руководитель ВКР', { left: tw(82) }),
    line([UL(`${SV.degree} ${SV.fullName}`)], { left: tw(82), before: 80 }),
    line([small('(ученая степень, ученое звание, Фамилия Имя Отчество)')], { left: tw(82), after: 360 }),
    ...CFG.consultants.map((c) => line([t(`Консультант по  `), UL(c.part), t('  '), UL(c.name || '____________________________')], { after: 120 })),
    line([t('Нормоконтролер  '), UL(CFG.normControl || '____________________________________________')], { after: 360 }),
    line(`Допущен к защите «___» _______________ 20___ г.`, { after: 200 }),
    line(`Заведующий кафедрой ______________ ${CFG.head.short}`, { after: 720 }),
    line(`Астрахань ${CFG.year}`, { align: C }),
  ];
}

function cellP(text, o = {}) {
  return new D.Paragraph({ children: Array.isArray(text) ? text : [t(text, { size: o.size ?? 22, bold: o.bold })], alignment: o.align ?? LEFT, spacing: { line: 240, before: 0, after: 0 } });
}
function simpleTable(widthsMm, rows, o = {}) {
  const widths = widthsMm.map(tw);
  return new D.Table({
    width: { size: widths.reduce((a, b) => a + b, 0), type: D.WidthType.DXA }, columnWidths: widths,
    rows: rows.map((r, i) => new D.TableRow({ cantSplit: true, tableHeader: i === 0 && o.header, children: r.map((v, j) => new D.TableCell({ width: { size: widths[j], type: D.WidthType.DXA }, borders: border(), margins: { left: tw(1.2), right: tw(1.2) }, verticalAlign: D.VerticalAlign.CENTER, children: [cellP(v, { bold: i === 0 && o.header, align: i === 0 && o.header ? C : (o.align?.[j] ?? LEFT), size: o.size })] })) })),
  });
}

function approveBlock(leftMm = 95) {
  return [
    line([t('УТВЕРЖДАЮ', { bold: leftMm === 0 })], { left: tw(leftMm) }),
    line('Заведующий кафедрой Автоматизированные системы обработки информации и управления', { left: tw(leftMm) }),
    line(CFG.head.short, { left: tw(leftMm) }),
    line('_____________________', { left: tw(leftMm), before: 100 }),
    line([small('(подпись)')], { left: tw(leftMm + 15) }),
    line('«___» ____________ 20___ г.', { left: tw(leftMm), after: 200 }),
  ];
}

function taskPages() {
  const S = CFG.student, SV = CFG.supervisor;
  const out = [
    ...universityHeader(),
    ...approveBlock(95),
    line([t('З А Д А Н И Е', { bold: true })], { align: C }),
    line('на выполнение выпускной квалификационной работы', { align: C, after: 200 }),
    line([t('Обучающемуся учебной группы '), UL(S.group), t(' института '), UL('информационных технологий и коммуникаций')], { line: 280 }),
    line([UL(S.fullNameDat)], { before: 100 }),
    line([small('(фамилия, имя, отчество – полностью)')], { after: 120 }),
    line([t('ТЕМА ВЫПУСКНОЙ КВАЛИФИКАЦИОННОЙ РАБОТЫ', { bold: true })], { align: C }),
    line([UL(CFG.topic)], { line: 280, after: 120 }),
    line([t('Тема ВКР сформулирована в соответствии с запросом '), UL(CFG.customerShort)], { line: 280, after: 120 }),
    line('Утверждена распоряжением директора института информационных технологий и коммуникаций (распоряжение от «___» ____________ 20___ г. № ___)', { line: 280, after: 120 }),
    line([t('РУКОВОДИТЕЛЬ ВЫПУСКНОЙ КВАЛИФИКАЦИОННОЙ РАБОТЫ', { bold: true })], { align: C }),
    line([UL(`${SV.fullName}, ${SV.degreeLong}`)]),
    line([small('(фамилия, имя, отчество – полностью, ученая степень, ученое звание)')], { after: 120 }),
    line('Утвержден распоряжением директора института информационных технологий и коммуникаций (распоряжение от «___» ____________ 20___ г. № ___)', { line: 280, after: 160 }),
    line('Представление выпускной квалификационной работы на кафедру «___» ____________ 20___ г.', { line: 280 }),
    line('Дата защиты «___» ____________ 20___ г.'),
    line([t('Целевая установка и исходные данные: ', { bold: true }), t(CFG.task.setting)], { line: 260, align: J, pageBreakBefore: true }),
    line([t('Цель: ', { bold: true }), t(CFG.task.goal)], { line: 260, align: J, before: 60 }),
    line([t('Задачи:', { bold: true })], { before: 60 }),
    ...CFG.task.tasks.map((s, i) => line(`${i + 1}) ${s}`, { line: 260, align: J, left: tw(5) })),
    line('', { after: 120 }),
    simpleTable([12, 120, 45], [['№ п/п', 'Перечень чертежей, подлежащих разработке', 'Формат, количество'], ...CFG.task.drawings.map((d, i) => [String(i + 1), d[0], d[1]])], { header: true, align: [C, LEFT, C], size: 20 }),
    line('Руководитель выпускной квалификационной работы: ___________________', { before: 160 }),
    line([small('(подпись)')], { left: tw(105), after: 160 }),
    simpleTable([12, 110, 55], [['№ п/п', 'Содержание расчетно-пояснительной записки (перечень вопросов, подлежащих разработке)', 'Консультанты'], ...CFG.task.parts.map((d, i) => [String(i + 1), d[0], d[1]])], { header: true, align: [C, LEFT, LEFT], size: 20 }),
    line('Руководитель выпускной квалификационной работы: ___________________', { before: 160 }),
    line([small('(подпись)')], { left: tw(105), after: 160 }),
    line([t('Основная рекомендуемая литература', { bold: true })], { after: 60 }),
    ...CFG.task.literature.map((s, i) => line(`${i + 1}. ${s}`, { line: 260, align: J })),
    line('Задание принял к исполнению «___» ____________ 20___ г.', { before: 180 }),
    line('Обучающийся ___________________', { before: 100 }),
    line([small('(подпись)')], { left: tw(30) }),
  ];
  return out;
}

function schedulePage() {
  const widths = [10, 56, 19, 25, 19, 23, 28].map(tw);
  const hc = (txt, w, o = {}) => new D.TableCell({
    width: { size: w, type: D.WidthType.DXA }, borders: border(), verticalAlign: D.VerticalAlign.CENTER,
    margins: { left: tw(1), right: tw(1), top: tw(0.5), bottom: tw(0.5) },
    rowSpan: o.rowSpan, columnSpan: o.colSpan,
    children: [cellP(txt, { bold: o.bold ?? true, align: o.align ?? C, size: 20 })],
  });
  const head1 = new D.TableRow({
    cantSplit: true, tableHeader: true,
    children: [
      hc('№ п/п', widths[0], { rowSpan: 2 }),
      hc('Разделы, темы и их содержание, графический материал', widths[1], { rowSpan: 2 }),
      hc('По плану', widths[2] + widths[3], { colSpan: 2 }),
      hc('Фактически', widths[4] + widths[5], { colSpan: 2 }),
      hc('Отметка руководителя о выполнении', widths[6], { rowSpan: 2 }),
    ],
  });
  const head2 = new D.TableRow({
    cantSplit: true, tableHeader: true,
    children: [
      hc('Дата', widths[2]), hc('Объем в %', widths[3]),
      hc('Дата', widths[4]), hc('Объем в %', widths[5]),
    ],
  });
  const dataRows = CFG.schedule.map((r, i) => new D.TableRow({
    cantSplit: true,
    children: [
      hc(String(i + 1), widths[0], { bold: false, align: C }),
      hc(r[0], widths[1], { bold: false, align: LEFT }),
      hc(r[1] ?? '', widths[2], { bold: false, align: C }),
      hc(r[2] ?? '', widths[3], { bold: false, align: C }),
      hc('', widths[4], { bold: false, align: C }),
      hc('', widths[5], { bold: false, align: C }),
      hc('', widths[6], { bold: false, align: C }),
    ],
  }));
  const topTable = new D.Table({
    width: { size: tw(180), type: D.WidthType.DXA }, columnWidths: [tw(100), tw(80)], borders: NOBORDER,
    rows: [new D.TableRow({
      cantSplit: true,
      children: [
        new D.TableCell({
          width: { size: tw(100), type: D.WidthType.DXA }, borders: NOBORDER,
          children: [
            line([t('УТВЕРЖДАЮ', { bold: true })]),
            line('Заведующий кафедрой'),
            line(CFG.head.short),
            line('_____________________', { before: 100 }),
            line([small('(подпись)')], { left: tw(15) }),
            line('«___» ____________ 20___ г.'),
          ],
        }),
        new D.TableCell({
          width: { size: tw(80), type: D.WidthType.DXA }, borders: NOBORDER,
          children: [line('К заданию на выпускную квалификационную работу', { align: LEFT })],
        }),
      ],
    })],
  });
  return [
    line('', { pageBreakBefore: true }),
    topTable,
    line([t('К А Л Е Н Д А Р Н Ы Й   Г Р А Ф И К', { bold: true })], { align: C, before: 200 }),
    line('подготовки выпускной квалификационной работы', { align: C, after: 200 }),
    new D.Table({ width: { size: tw(180), type: D.WidthType.DXA }, columnWidths: widths, rows: [head1, head2, ...dataRows] }),
    line('Руководитель выпускной квалификационной работы: ___________________', { before: 300 }),
    line([small('(подпись)')], { left: tw(105) }),
    line('Обучающийся: ___________________', { before: 200 }),
    line([small('(подпись)')], { left: tw(30) }),
    line('«___» ____________ 20___ г.', { align: R, before: 120 }),
  ];
}

function abstractPages(counts) {
  const head = (s) => line([t(s, { bold: true })], { align: C, after: 360, pageBreakBefore: true });
  const body = (s) => P([t(s)]);
  return [
    head('РЕФЕРАТ'),
    body(`с. ${counts.pages}, рис. ${counts.fig}, табл. ${counts.tab}, прил. ${counts.app}, источников ${counts.refs}`),
    body(CFG.keywords.join(', ').toUpperCase() + '.'),
    ...CFG.abstract.map(body),
    head('ANNOTATION'),
    body(`p. ${counts.pages}, fig. ${counts.fig}, tab. ${counts.tab}, app. ${counts.app}, references ${counts.refs}`),
    body(CFG.keywordsEn.join(', ').toUpperCase() + '.'),
    ...CFG.abstractEn.map(body),
  ];
}

function tocPages(entries) {
  const out = [line([t('СОДЕРЖАНИЕ', { bold: true })], { align: C, after: 360, pageBreakBefore: true })];
  const tab = [{ type: D.TabStopType.RIGHT, position: TEXT_W + tw(15) - tw(5), leader: D.LeaderType.DOT }];
  // ширина текста информационной части: 210 − 20 − 10 = 180 мм; номера — у правого поля
  const right = PAGE.w - FRONT_MARGIN.left - FRONT_MARGIN.right;
  for (const e of entries) {
    const ind = [0, 0, tw(5), tw(10)][e.level] ?? 0;
    const text = e.text;
    out.push(new D.Paragraph({
      children: [t(text), t('\t' + e.page)],
      tabStops: [{ type: D.TabStopType.RIGHT, position: right, leader: D.LeaderType.DOT }],
      indent: { left: ind + tw(8), hanging: tw(8) }, spacing: { line: 360, before: 0, after: 0 }, alignment: LEFT,
    }));
  }
  return out;
}

// ───────────────────────── колонтитул с рамкой ─────────────────────────
function frameHeader() {
  const frame = new D.ImageRun({
    type: 'svg', data: fs.readFileSync(path.join(WORK, 'frame.svg')),
    fallback: { type: 'png', data: fs.readFileSync(path.join(WORK, 'frame.png')) },
    transformation: { width: L.px(210), height: L.px(297) },
    floating: {
      horizontalPosition: { relative: D.HorizontalPositionRelativeFrom.PAGE, offset: 0 },
      verticalPosition: { relative: D.VerticalPositionRelativeFrom.PAGE, offset: 0 },
      behindDocument: true, allowOverlap: true, lockAnchor: true,
      wrap: { type: D.TextWrappingType.NONE },
    },
  });
  return new D.Header({ children: [new D.Paragraph({ children: [frame], spacing: { line: 240 } })] });
}

// Номер листа — в графе «Лист» основной надписи: абзац нижнего колонтитула, сдвинутый
// отступами в колонку 195–205 мм от левого края листа.
function frameFooter() {
  return new D.Footer({ children: [new D.Paragraph({
    children: [new D.TextRun({ children: [D.PageNumber.CURRENT], font: FONT, size: 24 })],
    alignment: C, indent: { left: tw(195 - 30), right: -tw(10) }, spacing: { line: 240, before: 0, after: 0 },
  })] });
}

// ───────────────────────── сборка документа ─────────────────────────
function numberingConfig() {
  const lvl = (format, text) => ({ level: 0, format, text, alignment: D.AlignmentType.LEFT, style: { paragraph: { indent: { left: tw(19), hanging: tw(6.5) } }, run: { font: FONT } } });
  return { config: [
    { reference: 'dash', levels: [lvl(D.LevelFormat.BULLET, '•')] },
    { reference: 'num', levels: [lvl(D.LevelFormat.DECIMAL, '%1)')] },
    { reference: 'alpha', levels: [lvl(D.LevelFormat.RUSSIAN_LOWER ?? D.LevelFormat.LOWER_LETTER, '%1)')] },
  ] };
}

function buildDoc(opts) {
  const reg = new L.Registry(SOURCES);
  const blocks = [...BLOCKS, ...require('./content/references').blocks(reg, SOURCES), ...APPENDIX];
  L.prepass(blocks, reg);
  const r = new L.Renderer(reg, { root: ROOT, work: WORK, markers: opts.markers, splits: opts.splits });
  const main = [];
  for (const b of blocks) main.push(...r.render(b));
  const counts = { pages: opts.pages ?? 99, fig: r.stats.fig, tab: r.stats.tab, app: reg.counts.app, refs: reg.citeOrder.length };
  const tocEntries = r.stats.headings.filter((h) => h.toc && h.level <= 3).map((h) => ({ ...h, page: opts.headPages?.[h.id] ?? 99 }));
  const front = [...titlePage(), new D.Paragraph({ children: [new D.PageBreak()] }), ...taskPages(), ...schedulePage(), ...abstractPages(counts), ...tocPages(tocEntries)];
  const doc = new D.Document({
    creator: CFG.student.short, title: CFG.topic, description: 'Пояснительная записка к выпускной квалификационной работе',
    styles: {
      default: { document: { run: { font: FONT, size: 24 }, paragraph: { spacing: { line: 360 } } } },
      paragraphStyles: [],
    },
    footnotes: Object.fromEntries(blocks.filter(b => b.footnote).map(b => [
      b.footnote.id, { children: [new D.Paragraph({
        children: [new D.TextRun({ text: b.footnote.text, font: FONT, size: 20 })],
        alignment: D.AlignmentType.BOTH, spacing: { line: 240, after: 0 },
      })] },
    ])),
    numbering: numberingConfig(),
    features: { updateFields: false },
    sections: [
      { properties: { page: { size: { width: PAGE.w, height: PAGE.h }, margin: FRONT_MARGIN } }, children: front },
      { properties: { type: D.SectionType.NEXT_PAGE, page: { size: { width: PAGE.w, height: PAGE.h }, margin: MAIN_MARGIN } }, headers: { default: frameHeader() }, footers: { default: frameFooter() }, children: main },
    ],
  });
  return { doc, reg, stats: r.stats, counts };
}

async function writeDocx(doc, file) {
  const buf = await D.Packer.toBuffer(doc);
  fs.writeFileSync(file, buf);
}

function toPdf(docx) {
  execFileSync('soffice', ['--headless', '--convert-to', 'pdf', '--outdir', WORK, docx], { stdio: 'ignore', timeout: 600000 });
  return path.join(WORK, path.basename(docx).replace(/\.docx$/, '.pdf'));
}

// Страницы, на которых встречаются метки ⟦…⟧
function scanMarkers(pdf) {
  const n = Number(/Pages:\s+(\d+)/.exec(execFileSync('pdfinfo', [pdf]).toString())[1]);
  const where = {};
  const txt = execFileSync('pdftotext', ['-enc', 'UTF-8', pdf, '-']).toString();
  txt.split('\f').forEach((pageText, i) => {
    for (const m of pageText.matchAll(/⟦([A-Z0-9]+)⟧/g)) if (!(m[1] in where)) where[m[1]] = i + 1;
  });
  return { pages: n, where };
}

async function main() {
  prepareAssets();
  let splits = {}, headPages = {}, tableStart = {}, pages;
  const tmp = path.join(WORK, 'pagination.docx');
  for (let pass = 1; pass <= 8; pass++) {
    const { doc, stats } = buildDoc({ markers: true, splits, headPages, pages });
    await writeDocx(doc, tmp);
    const pdf = toPdf(tmp);
    const { pages: n, where } = scanMarkers(pdf);
    pages = n;
    const newHead = {};
    for (const h of stats.headings) newHead[h.id] = where[h.id];
    // Проверяем таблицы по относительному номеру страницы внутри своего раздела (h1),
    // чтобы сдвиг страниц в разделе 1 не сбрасывал разрывы в разделах 2–4.
    const chapStart = {};
    for (const h of stats.headings) {
      if (h.level === 0) {
        const m = /^(\d+|Приложение \d+)/.exec(h.text);
        if (m) chapStart[m[1].replace('Приложение ', 'П')] = where[h.id];
      }
    }
    const newSplits = JSON.parse(JSON.stringify(splits));
    const newStart = {};
    let changed = false;
    for (const tb of stats.tables) {
      const chap = String(tb.n).split('.')[0];
      const relPage = where[`T${tb.tIndex}R0`] - (chapStart[chap] ?? 0);
      newStart[tb.tIndex] = relPage;
      const cur = newSplits[tb.tIndex] ?? [];
      if (cur.length > 0 && tableStart[tb.tIndex] !== undefined && relPage !== tableStart[tb.tIndex]) {
        delete newSplits[tb.tIndex];
        changed = true;
        continue;
      }
      const bounds = [0, ...cur, tb.rows];
      for (let s = 0; s < bounds.length - 1; s++) {
        const from = bounds[s], to = bounds[s + 1];
        const startPage = where[`T${tb.tIndex}R${from}`];
        let overflow = -1;
        for (let i = from + 1; i < to; i++) {
          if (where[`T${tb.tIndex}R${i}`] > startPage) { overflow = i; break; }
        }
        if (overflow > 0) {
          if (to - overflow === 1 && overflow - from >= 3) overflow--;
          newSplits[tb.tIndex] = [...cur.slice(0, s), overflow];
          changed = true;
          break;
        }
      }
    }
    const headChanged = JSON.stringify(newHead) !== JSON.stringify(headPages);
    console.log(`проход ${pass}: страниц ${n}, разрывов таблиц ${Object.values(newSplits).flat().length}, заголовки ${headChanged ? 'сместились' : 'на месте'}`);
    splits = newSplits; headPages = newHead; tableStart = newStart;
    if (!changed && !headChanged && pass > 1) break;
  }
  fs.unlinkSync(tmp);
  fs.unlinkSync(path.join(WORK, 'pagination.pdf'));
  const { doc, counts } = buildDoc({ markers: false, splits, headPages, pages });
  await writeDocx(doc, OUT_DOCX);
  fs.copyFileSync(OUT_DOCX, path.join(WORK, 'final.docx'));
  const pdf = toPdf(path.join(WORK, 'final.docx'));
  console.log('готово:', OUT_DOCX, counts, 'PDF:', pdf);
}

if (require.main === module) main().catch((e) => { console.error(e); process.exit(1); });
module.exports = { buildDoc };
