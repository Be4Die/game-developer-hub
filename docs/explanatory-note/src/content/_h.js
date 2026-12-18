// Короткие конструкторы блоков содержания.
module.exports = {
  h1: (num, text, o = {}) => ({ t: 'h1', num, text, ...o }),
  h2: (num, text) => ({ t: 'h2', num, text }),
  h3: (num, text) => ({ t: 'h3', num, text }),
  h4: (num, text) => ({ t: 'h4', num, text }),
  p: (text, o = {}) => ({ t: 'p', text, ...o }),
  ps: (...texts) => texts.map((text) => ({ t: 'p', text })),
  ul: (...items) => ({ t: 'list', items }),
  ol: (...items) => ({ t: 'list', ordered: true, items }),
  fig: (id, file, caption, w = 160, o = {}) => ({ t: 'fig', id, file, caption, w, ...o }),
  tab: (id, caption, cols, head, rows, o = {}) => ({ t: 'tab', id, caption, cols, head, rows, ...o }),
  eq: (id, m, where = []) => ({ t: 'eq', id, m, where }),
  code: (id, caption, lines) => ({ t: 'code', id, caption, lines }),
  app: (id, title) => ({ t: 'app', id, title }),
  D: '../../', // корень docs/ относительно src/
};
