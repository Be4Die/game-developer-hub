// Собирает документ с текстом доклада из speech.js: node speech_docx.js <выходной.docx>
const fs = require('fs');
const { Document, Packer, Paragraph, TextRun, AlignmentType, Footer, PageNumber } = require('docx');
const SPEECH = require('./speech.js');
const HIDDEN = require('./speech_hidden.js');
const { MARK, paragraphs, countWords } = require('./speech_text.js');

const FONT = 'Times New Roman', SIZE = 28; // 14 пт
const run = (text, o = {}) => new TextRun({ text, font: FONT, size: SIZE, language: { value: 'ru-RU' }, ...o });
const para = (children, o = {}) => new Paragraph({
  children, spacing: { line: 300, after: 90 }, indent: { firstLine: 0 }, alignment: AlignmentType.LEFT, keepLines: true, ...o,
});

const words = countWords(SPEECH);
const minutes = Math.round(words / 130); // спокойный темп доклада — около 130 слов в минуту

// Абзац речи: пометки «[ДАЛЕЕ]» выделяются цветом и жирным, фраза-переход — курсивом
const speechPara = (t, keepNext) => {
  const isTransition = t.startsWith('Переход: ');
  const parts = t.split(MARK);
  const children = [];
  parts.forEach((p, i) => {
    if (i > 0) children.push(run(MARK, { bold: true, color: '2B5C8F' }));
    if (!p) return;
    if (isTransition && i === 0) {
      children.push(run(p.slice('Переход: '.length), { italics: true }));
    } else children.push(run(p));
  });
  return para(children, { keepNext });
};

const body = [
  para([run('Текст доклада на защите выпускной квалификационной работы', { bold: true })],
    { alignment: AlignmentType.CENTER, indent: { firstLine: 0 } }),
  para([run('«Автоматизированная система управления процессом публикации и сопровождения веб-игр»')],
    { alignment: AlignmentType.CENTER, indent: { firstLine: 0 }, spacing: { line: 360, after: 360 } }),
  para([run(`Около ${words} слов, ${minutes}–${minutes + 2} минут с паузами. ${MARK} — один щелчок. Курсивом выделена фраза перед сменой слайда.`, { size: 23, italics: true, color: '355675' })]),
];
SPEECH.forEach((sp, i) => {
  body.push(para([run(`Слайд ${i + 1}. ${sp.title}`, { bold: true, color: '214D77' })], { indent: { firstLine: 0 }, spacing: { line: 305, before: 180, after: 95 }, keepNext: true }));
  paragraphs(sp).forEach((t, j, all) => body.push(speechPara(t, j < all.length - 1)));
});
// Резервные слайды: скрыты в показе, нужны для ответов на вопросы комиссии
body.push(para([run('Ответы на вопросы комиссии', { bold: true, size: 34 })], { pageBreakBefore: true, keepNext: true }));
body.push(para([run('Слайды 29–37 скрыты. Тарифы приведены на слайде 15, условия сравнения — на слайде 29. Обоснование и источники приведены в разделе 4.3 записки.', { italics: true })], { keepNext: true }));
HIDDEN.forEach((h, i) => {
  body.push(para([run(`Слайд ${SPEECH.length + i + 1}. ${h.title}`, { bold: true, color: '214D77' })], { spacing: { line: 305, before: 180, after: 95 }, keepNext: true }));
  body.push(para([run(h.ask, { italics: true })], { keepNext: true }));
  h.text.forEach((t, j) => body.push(para([run(t)], { keepNext: j < h.text.length - 1 })));
});
const doc = new Document({
  styles: { default: { document: { run: { font: FONT, size: SIZE } } } },
  sections: [{ footers: { default: new Footer({ children: [
    para([run('М. В. Наследсков    /    Защита ВКР                                     ', { size: 21, color: '455568' }),
      new TextRun({ children: [PageNumber.CURRENT], font: FONT, size: 22 })], { alignment: AlignmentType.RIGHT }),
  ] }) }, properties: { page: { margin: { top: 1134, bottom: 1134, left: 1701, right: 850 } } }, children: body }],
});
Packer.toBuffer(doc).then((buf) => { fs.writeFileSync(process.argv[2], buf); console.log(`written ${process.argv[2]}: ${words} слов, ~${minutes} мин`); });
