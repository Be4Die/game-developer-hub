// Приложения. Широкие схемы повёрнуты (build/rot), лист читается поворотом по часовой стрелке.
const { app, fig } = require('./_h');
const D = '../../';
const R = 'build/rot/';
const full = { maxH: 225 };
const first = { maxH: 200 }; // первый рисунок под заголовком приложения

const tzPages = Array.from({ length: 9 }, (_, i) => ({ t: 'img', file: `build/tz/p-${i + 1}`, w: 160, maxH: i === 0 ? 215 : 240, pageBreak: i > 0 }));

module.exports = [
  app('tz', 'Техническое задание'),
  ...tzPages,

  app('asis', 'Модели процессов «как есть» в нотации BPMN'),
  fig('a1', R + 'bpmn-as-is-publication', 'Процесс публикации и обновления игры «как есть» в нотации BPMN', 165, first),
  fig('a2', R + 'bpmn-as-is-servers', 'Процесс управления игровыми серверами «как есть» в нотации BPMN', 165, full),

  app('tobe', 'Модели процессов «как должно быть» в нотации BPMN'),
  fig('b1', R + 'bpmn-to-be-publication', 'Процесс публикации и обновления игры «как должно быть» в нотации BPMN', 165, first),
  fig('b2', R + 'bpmn-to-be-servers', 'Процесс управления игровыми серверами «как должно быть» в нотации BPMN', 165, full),

  app('info', 'Инфологическая модель предметной области'),
  fig('i1', R + 'info', 'Инфологическая модель предметной области', 165, first),

  app('usecase', 'Диаграммы вариантов использования'),
  fig('u1', D + 'use-case/accounts', 'Варианты использования: учётные записи', 155, { maxH: 90 }),
  fig('u2', D + 'use-case/collaboration', 'Варианты использования: командный доступ', 155, { maxH: 85 }),
  fig('u3', D + 'use-case/projects', 'Варианты использования: проекты', 150, { maxH: 104 }),
  fig('u4', D + 'use-case/servers', 'Варианты использования: игровые серверы', 155, { maxH: 104 }),
  fig('u5', D + 'use-case/moderation', 'Варианты использования: модерация', 135, { maxH: 104 }),
  fig('u6', D + 'use-case/nodes', 'Варианты использования: вычислительные узлы', 150, { maxH: 104 }),

  app('dfd', 'Диаграмма потоков данных первого уровня'),
  fig('d1', R + 'dfd-0', 'Диаграмма потоков данных первого уровня', 165, first),

  app('arch', 'Компоненты и развёртывание'),
  fig('c2', D + 'c4/components-orchestrator', 'Диаграмма компонентов сервиса оркестрации в нотации C4', 165, first),
  fig('c3', R + 'deployment', 'Диаграмма развёртывания системы', 165, full),

  app('classes', 'Диаграммы классов'),
  fig('k1', R + 'cls-orchestrator-entities', 'Сущности сервиса оркестрации', 165, first),
  fig('k2', D + 'classes/orchestrator-services-scaling', 'Прикладные сервисы и порты оркестрации: обнаружение, очередь и политики', 165, full),
  fig('k2b', D + 'classes/orchestrator-services-nodes', 'Прикладные сервисы и порты оркестрации: узлы, экземпляры, квоты и сборки', 165, full),
  fig('k3', R + 'cls-projects-entities', 'Сущности сервиса управления проектами', 165, full),
  fig('k4', D + 'classes/projects-services', 'Прикладные сервисы сервиса управления проектами', 165, full),
  fig('k5', D + 'classes/moderation', 'Классы сервиса модерации', 165, full),
  fig('k6', D + 'classes/accounts', 'Классы сервиса учётных записей', 165, full),
  fig('k7', D + 'classes/node-agent', 'Классы агента вычислительного узла', 165, full),

  app('datamodel', 'Даталогическая модель'),
  fig('m1', D + 'data-model/accounts', 'Таблицы сервиса учётных записей', 120),
  fig('m2', R + 'dm-projects', 'Таблицы сервиса управления проектами', 165, full),
  fig('m3', R + 'dm-moderation', 'Таблицы сервиса модерации', 165, full),
  fig('m4', R + 'dm-orchestrator', 'Таблицы сервиса оркестрации: узлы, сборки и экземпляры', 165, full),
  fig('m5', R + 'dm-orchestrator-policies', 'Таблицы сервиса оркестрации: политики, квоты и сервисы данных', 165, full),

  app('dyn', 'Диаграммы последовательности и деятельности'),
  fig('s1', D + 'uml/publish-sequence', 'Диаграмма последовательности публикации игры', 165, first),
  fig('s2', D + 'uml/node-connect-sequence', 'Диаграмма последовательности подключения узла и наблюдения за ним', 165, full),
  fig('s3', D + 'uml/instance-start-sequence', 'Диаграмма последовательности запуска экземпляра', 165, full),
  fig('s4', D + 'uml/server-access-sequence', 'Диаграмма последовательности получения доступа к серверам платформы', 165, full),
  fig('s5', D + 'uml/orchestration-activity', 'Диаграмма деятельности цикла оркестрации', 165, full),
  fig('s6', D + 'uml/node-select-activity', 'Диаграмма деятельности выбора узла для экземпляра', 165, full),

  app('screens', 'Карта экранов'),
  fig('sc1', D + 'screens/screen-map', 'Карта экранов пользовательского интерфейса', 165, first),
];
