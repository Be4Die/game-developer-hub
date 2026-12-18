// Генератор монохромных HTML/CSS wireframe-прототипов для раздела 1.5 пояснительной записки.
// Запуск: node wf_gen.cjs
const path = require('path');
const { chromium } = require('/home/michael/Projects/game-developer-hub/src/frontend/node_modules/playwright-core');

const OUT = __dirname;

const CSS = `
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: "Times New Roman", "Liberation Serif", serif;
    font-size: 16px;
    line-height: 1.35;
    color: #000;
    background: #fff;
    padding: 8px;
  }
  .win {
    width: 1020px;
    border: 2px solid #000;
    background: #fff;
  }
  .topbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    border-bottom: 1.8px solid #000;
    background: #f2f2f2;
    padding: 10px 16px;
    font-size: 15px;
  }
  .topbar .nav { display: flex; gap: 18px; align-items: center; }
  .topbar .brand { font-weight: bold; border: 1.5px solid #000; padding: 2px 10px; background: #fff; }
  .topbar .active { font-weight: bold; text-decoration: underline; }
  .body { padding: 16px; display: flex; gap: 16px; }
  .col { display: flex; flex-direction: column; gap: 14px; flex: 1; min-width: 0; }
  .sidebar {
    width: 210px;
    flex: 0 0 210px;
    border: 1.5px solid #000;
    padding: 12px;
    display: flex;
    flex-direction: column;
    gap: 8px;
  }
  .side-title { font-weight: bold; font-size: 16px; }
  .side-sub { font-size: 14px; color: #333; padding-bottom: 8px; border-bottom: 1px dashed #666; }
  .menu-item {
    border: 1px solid #888;
    padding: 6px 10px;
    font-size: 14px;
    background: #fff;
  }
  .menu-item.active {
    border: 1.8px solid #000;
    background: #e9e9e9;
    font-weight: bold;
  }
  .card {
    border: 1.5px solid #000;
    padding: 14px;
    display: flex;
    flex-direction: column;
    gap: 10px;
  }
  .card-h {
    font-weight: bold;
    font-size: 16px;
    border-bottom: 1px solid #888;
    padding-bottom: 5px;
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  .row { display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }
  .row-between { display: flex; justify-content: space-between; align-items: center; gap: 12px; }
  .grid2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
  .grid3 { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px; }
  .grid4 { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; }
  .field { display: flex; flex-direction: column; gap: 4px; flex: 1; }
  .label { font-size: 14px; font-weight: bold; }
  .input, .select, .textarea {
    border: 1.3px solid #000;
    padding: 6px 10px;
    font-size: 15px;
    background: #fff;
  }
  .textarea { min-height: 54px; }
  .select { display: flex; justify-content: space-between; }
  .btn {
    border: 1.5px solid #000;
    padding: 6px 14px;
    font-size: 14px;
    background: #f5f5f5;
    font-weight: bold;
    text-align: center;
    white-space: nowrap;
  }
  .btn-primary { background: #e0e0e0; border-width: 2px; }
  .tabs { display: flex; gap: 0; border-bottom: 1.5px solid #000; }
  .tab {
    border: 1.3px solid #000;
    border-bottom: none;
    padding: 6px 14px;
    font-size: 14px;
    margin-right: 4px;
    background: #f7f7f7;
  }
  .tab.active { background: #fff; font-weight: bold; border-width: 1.8px; margin-bottom: -1.5px; padding-bottom: 7.5px; }
  table { width: 100%; border-collapse: collapse; font-size: 14px; }
  th, td { border: 1.2px solid #000; padding: 6px 8px; text-align: left; }
  th { background: #ececec; font-weight: bold; }
  .badge { border: 1px solid #000; padding: 1px 7px; font-size: 13px; background: #f3f3f3; display: inline-block; }
  .kpi { border: 1.3px solid #000; padding: 10px; text-align: center; }
  .kpi .v { font-size: 20px; font-weight: bold; margin-top: 2px; }
  .kpi .k { font-size: 13px; color: #333; }
  .placeholder {
    border: 1.5px dashed #444;
    background: repeating-linear-gradient(-45deg, #fff, #fff 8px, #f7f7f7 8px, #f7f7f7 16px);
    display: flex;
    align-items: center;
    justify-content: center;
    font-size: 14px;
    color: #222;
    padding: 14px;
    text-align: center;
  }
  .chat-msg { border: 1px solid #777; padding: 6px 8px; font-size: 14px; background: #fafafa; }
  .sep { border-top: 1px dashed #777; margin: 2px 0; }
`;

const SCREENS = {
  // 1. Вход и регистрация
  'wf-auth': `
    <div class="win" style="width: 820px;">
      <div class="topbar">
        <div class="nav"><span class="brand">Welwise Dev Hub</span><span>Документация</span></div>
        <div class="nav"><span>Язык: RU / EN</span><span>Тема: Светлая</span></div>
      </div>
      <div class="body" style="justify-content: center; padding: 26px;">
        <div class="card" style="width: 460px;">
          <div class="tabs">
            <div class="tab active">Вход</div>
            <div class="tab">Регистрация</div>
            <div class="tab">Восстановление</div>
          </div>
          <div class="field"><div class="label">Электронная почта</div><div class="input">developer@studio.ru</div></div>
          <div class="field"><div class="label">Пароль</div><div class="input">••••••••••••</div></div>
          <div class="row-between" style="margin-top: 4px;">
            <span style="font-size:14px;">[ ] Запомнить сеанс</span>
            <span style="font-size:14px; text-decoration: underline;">Забыли пароль?</span>
          </div>
          <div class="btn btn-primary" style="margin-top: 6px;">Войти в личный кабинет</div>
          <div class="sep"></div>
          <div style="font-size: 13px; color: #333;">При регистрации на почту отправляется одноразовый код подтверждения.</div>
        </div>
      </div>
    </div>
  `,

  // 2. Список проектов разработчика
  'wf-projects': `
    <div class="win">
      <div class="topbar">
        <div class="nav"><span class="brand">Welwise Dev Hub</span><span class="active">Проекты</span><span>Вычислительные узлы</span><span>Документация</span></div>
        <div class="nav"><span>Профиль</span><span>Выход</span></div>
      </div>
      <div class="body">
        <div class="col">
          <div class="row-between">
            <div style="font-size: 19px; font-weight: bold;">Мои проекты</div>
            <div class="row">
              <div class="input" style="width: 240px;">Поиск по названию...</div>
              <div class="select" style="width: 170px;"><span>Все статусы</span><span>▼</span></div>
              <div class="btn btn-primary">+ Новый проект</div>
            </div>
          </div>
          <div class="grid3">
            <div class="card">
              <div class="placeholder" style="height: 74px;">Обложка игры</div>
              <div class="row-between"><b>Звёздный рейд</b><span class="badge">Опубликована</span></div>
              <div style="font-size: 14px;">Онлайн-игра • Версия 1.2.0</div>
              <div style="font-size: 14px;">Серверы: 2 работают (14 игроков)</div>
              <div class="btn">Открыть проект</div>
            </div>
            <div class="card">
              <div class="placeholder" style="height: 74px;">Обложка игры</div>
              <div class="row-between"><b>Кибергород</b><span class="badge">На модерации</span></div>
              <div style="font-size: 14px;">Одиночная • Версия 2.0.1</div>
              <div style="font-size: 14px;">Заявка на обновление № 48</div>
              <div class="btn">Открыть проект</div>
            </div>
            <div class="card">
              <div class="placeholder" style="height: 74px;">Обложка игры</div>
              <div class="row-between"><b>Арена магов</b><span class="badge">Черновик</span></div>
              <div style="font-size: 14px;">Онлайн-игра • Версия 0.4.0</div>
              <div style="font-size: 14px;">Участники: 3 • Доступ по правам</div>
              <div class="btn">Открыть проект</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  `,

  // 3. Черновик проекта (вкладки языков, медиа, веб-сборка, чат)
  'wf-draft': `
    <div class="win">
      <div class="topbar">
        <div class="nav"><span class="brand">Welwise Dev Hub</span><span class="active">Проекты</span><span>Вычислительные узлы</span><span>Документация</span></div>
        <div class="nav"><span>Профиль</span><span>Выход</span></div>
      </div>
      <div class="body">
        <div class="sidebar">
          <div class="side-title">Звёздный рейд</div>
          <div class="side-sub">Статус: Черновик</div>
          <div class="menu-item active">Черновик</div>
          <div class="menu-item">Песочница</div>
          <div class="menu-item">Опубликованная версия</div>
          <div class="menu-item">Серверная часть</div>
          <div class="menu-item">Аналитика</div>
          <div class="menu-item">Покупки</div>
          <div class="menu-item">Коллаборация и доступ</div>
          <div class="sep"></div>
          <div class="btn btn-primary">Отправить на модерацию</div>
        </div>
        <div class="col">
          <div class="card">
            <div class="card-h"><span>Карточка игры</span><span style="font-size:14px; font-weight:normal;">Локализация</span></div>
            <div class="tabs">
              <div class="tab active">Русский</div>
              <div class="tab">Английский</div>
            </div>
            <div class="grid2">
              <div class="field"><div class="label">Название игры</div><div class="input">Звёздный рейд</div></div>
              <div class="field"><div class="label">SEO-описание</div><div class="input">Космическая онлайн-стратегия</div></div>
            </div>
            <div class="field"><div class="label">Описание игры</div><div class="textarea">Многопользовательская браузерная игра в реальном времени...</div></div>
            <div class="grid3">
              <div class="placeholder" style="height: 52px;">Иконка 512×512</div>
              <div class="placeholder" style="height: 52px;">Обложка 1280×720</div>
              <div class="placeholder" style="height: 52px;">Промо-видео (MP4)</div>
            </div>
          </div>
          <div class="card">
            <div class="card-h"><span>Веб-сборка (HTML5 ZIP)</span><span>Активная версия: 1.2.0</span></div>
            <div class="row-between">
              <div class="row"><div class="btn">Загрузить ZIP-архив</div><div class="select" style="width: 190px;"><span>Версия 1.2.0</span><span>▼</span></div></div>
              <div class="row"><div class="btn">Открыть в песочнице</div><div class="btn btn-primary">Сохранить</div></div>
            </div>
          </div>
        </div>
        <div class="card" style="width: 240px; flex: 0 0 240px; justify-content: space-between;">
          <div style="display:flex; flex-direction:column; gap:8px;">
            <div class="card-h"><span>Чат с модератором</span></div>
            <div class="chat-msg"><b>Система:</b> заявка № 42 отправлена на проверку</div>
            <div class="chat-msg"><b>Модератор:</b> добавьте возрастную маркировку</div>
            <div class="chat-msg"><b>Разработчик:</b> исправлено в сборке 1.2.0</div>
          </div>
          <div class="row" style="flex-wrap: nowrap;">
            <div class="input" style="flex:1; font-size:14px;">Сообщение...</div>
            <div class="btn">&gt;</div>
          </div>
        </div>
      </div>
    </div>
  `,

  // 4. Аналитика и внутриигровые покупки
  'wf-analytics': `
    <div class="win">
      <div class="topbar">
        <div class="nav"><span class="brand">Welwise Dev Hub</span><span class="active">Проекты</span><span>Вычислительные узлы</span><span>Документация</span></div>
        <div class="nav"><span>Профиль</span><span>Выход</span></div>
      </div>
      <div class="body">
        <div class="sidebar">
          <div class="side-title">Звёздный рейд</div>
          <div class="side-sub">Статус: Опубликована</div>
          <div class="menu-item">Черновик</div>
          <div class="menu-item">Песочница</div>
          <div class="menu-item">Опубликованная версия</div>
          <div class="menu-item">Серверная часть</div>
          <div class="menu-item active">Аналитика</div>
          <div class="menu-item">Покупки</div>
          <div class="menu-item">Коллаборация и доступ</div>
        </div>
        <div class="col">
          <div class="row-between">
            <div style="font-size: 18px; font-weight: bold;">Показатели игры</div>
            <div class="row">
              <div class="select" style="width: 170px;"><span>За 30 дней</span><span>▼</span></div>
              <div class="btn">Выгрузить отчёт (CSV)</div>
            </div>
          </div>
          <div class="grid4">
            <div class="kpi"><div class="k">Активные игроки (DAU)</div><div class="v">1 420</div></div>
            <div class="kpi"><div class="k">Сеансов за период</div><div class="v">38 600</div></div>
            <div class="kpi"><div class="k">Средняя сессия</div><div class="v">24 мин</div></div>
            <div class="kpi"><div class="k">Доход (покупки + реклама)</div><div class="v">42 800 ₽</div></div>
          </div>
          <div class="card">
            <div class="card-h"><span>Динамика посещаемости и доходов</span><span>По дням</span></div>
            <div class="placeholder" style="height: 120px;">Линейный график: активные игроки / доход по дням выбранного периода</div>
          </div>
          <div class="card">
            <div class="card-h"><span>Популярные внутриигровые товары</span><span style="font-size:14px; font-weight:normal;">Раздел «Покупки»</span></div>
            <table>
              <tr><th>Код товара</th><th>Название</th><th>Цена</th><th>Покупок</th><th>Сумма</th></tr>
              <tr><td>starter_pack</td><td>Стартовый набор</td><td>199 ₽</td><td>84</td><td>16 716 ₽</td></tr>
              <tr><td>vip_30d</td><td>Премиум на 30 дней</td><td>399 ₽</td><td>39</td><td>15 561 ₽</td></tr>
            </table>
          </div>
        </div>
      </div>
    </div>
  `,

  // 5. Серверная часть: политика оркестрации и экземпляры
  'wf-servers': `
    <div class="win">
      <div class="topbar">
        <div class="nav"><span class="brand">Welwise Dev Hub</span><span class="active">Проекты</span><span>Вычислительные узлы</span><span>Документация</span></div>
        <div class="nav"><span>Профиль</span><span>Выход</span></div>
      </div>
      <div class="body">
        <div class="sidebar">
          <div class="side-title">Звёздный рейд</div>
          <div class="side-sub">Статус: Опубликована</div>
          <div class="menu-item">Черновик</div>
          <div class="menu-item">Песочница</div>
          <div class="menu-item">Опубликованная версия</div>
          <div class="menu-item active">Серверная часть</div>
          <div class="menu-item">Аналитика</div>
          <div class="menu-item">Покупки</div>
          <div class="menu-item">Коллаборация и доступ</div>
        </div>
        <div class="col">
          <div class="tabs">
            <div class="tab active">Обзор и политика</div>
            <div class="tab">Серверные сборки</div>
            <div class="tab">Экземпляры и журналы</div>
          </div>
          <div class="grid2">
            <div class="card">
              <div class="card-h"><span>Квота серверов платформы</span><span class="badge">Одобрена</span></div>
              <div>Экземпляры: <b>2 из 5</b></div>
              <div>Процессор: <b>1,0 из 4,0 ядра</b></div>
              <div>Память: <b>512 МБ из 4 ГБ</b></div>
              <div class="btn" style="margin-top: 6px;">Запросить увеличение квоты</div>
            </div>
            <div class="card">
              <div class="card-h"><span>Политика оркестрации</span></div>
              <div class="grid2">
                <div class="field"><div class="label">Режим</div><div class="select"><span>До нуля</span><span>▼</span></div></div>
                <div class="field"><div class="label">Предел / простой</div><div class="input">5 экз. / 10 мин</div></div>
              </div>
              <div class="row-between">
                <span style="font-size:14px;">[X] Автоперезапуск при сбое</span>
                <div class="btn btn-primary">Сохранить</div>
              </div>
            </div>
          </div>
          <div class="card">
            <div class="card-h"><span>Экземпляры игровых серверов</span><div class="btn">+ Запустить экземпляр</div></div>
            <table>
              <tr><th>Имя</th><th>Узел</th><th>Версия</th><th>Статус</th><th>Игроки</th><th>Действия</th></tr>
              <tr><td>raid-01</td><td>platform-1</td><td>1.2.0</td><td>Работает</td><td>11 / 16</td><td>[Журнал] [Стоп]</td></tr>
              <tr><td>raid-02</td><td>dev-node-1</td><td>1.2.0</td><td>Запускается</td><td>0 / 16</td><td>[Журнал] [Стоп]</td></tr>
              <tr><td>raid-03</td><td>platform-1</td><td>1.1.0</td><td>Остановлен</td><td>0 / 16</td><td>[Запустить] [Удалить]</td></tr>
            </table>
          </div>
        </div>
      </div>
    </div>
  `,

  // 6. Вычислительные узлы и сервисы данных
  'wf-nodes': `
    <div class="win">
      <div class="topbar">
        <div class="nav"><span class="brand">Welwise Dev Hub</span><span>Проекты</span><span class="active">Вычислительные узлы</span><span>Документация</span></div>
        <div class="nav"><span>Профиль</span><span>Выход</span></div>
      </div>
      <div class="body">
        <div class="col">
          <div class="row-between">
            <div style="font-size: 19px; font-weight: bold;">Вычислительные узлы</div>
            <div class="btn btn-primary">+ Подключить свой узел</div>
          </div>
          <table>
            <tr><th>Узел</th><th>Тип</th><th>Статус</th><th>Режим трафика</th><th>ЦП / Память</th><th>Экземпляры</th><th>Действие</th></tr>
            <tr><td>platform-1</td><td>Платформа</td><td>В сети</td><td>Через прокси</td><td>38 % / 4,2 из 16 ГБ</td><td>8</td><td>[Подробнее]</td></tr>
            <tr><td>dev-node-1</td><td>Разработчик</td><td>В сети</td><td>Прямой доступ</td><td>14 % / 1,1 из 8 ГБ</td><td>2</td><td>[Управление]</td></tr>
            <tr><td>dev-node-2</td><td>Разработчик</td><td>Не в сети</td><td>Через прокси</td><td>—</td><td>0</td><td>[Управление]</td></tr>
          </table>
          <div class="card">
            <div class="card-h"><span>Карточка узла: dev-node-1 (сервисы данных и копии)</span><span class="badge">В сети</span></div>
            <div class="grid2">
              <div class="field"><div class="label">Роль узла</div><div class="select"><span>Игровые серверы и службы данных</span><span>▼</span></div></div>
              <div class="field"><div class="label">Входящий трафик</div><div class="select"><span>Прямое подключение по IP</span><span>▼</span></div></div>
            </div>
            <table>
              <tr><th>Служба данных</th><th>Тип</th><th>Статус</th><th>Последняя копия</th><th>Действия</th></tr>
              <tr><td>game-db</td><td>PostgreSQL 17</td><td>Работает</td><td>Сегодня, 03:00</td><td>[Копия] [Восстановить]</td></tr>
              <tr><td>game-cache</td><td>Valkey 8</td><td>Работает</td><td>—</td><td>[Перезапустить]</td></tr>
            </table>
          </div>
        </div>
      </div>
    </div>
  `,

  // 7. Очередь заявок и проверка проекта модератором
  'wf-queue': `
    <div class="win">
      <div class="topbar">
        <div class="nav"><span class="brand">Welwise Dev Hub</span><span>Каталог</span><span class="active">Модерация</span><span>Диалоги</span><span>Журнал</span></div>
        <div class="nav"><span>Профиль</span><span>Выход</span></div>
      </div>
      <div class="body">
        <div class="col">
          <div class="row-between">
            <div style="font-size: 18px; font-weight: bold;">Очередь заявок на модерацию</div>
            <div class="row">
              <div class="input" style="width: 210px;">Поиск по проекту...</div>
              <div class="select" style="width: 150px;"><span>Все типы</span><span>▼</span></div>
              <div class="select" style="width: 140px;"><span>Ожидает</span><span>▼</span></div>
            </div>
          </div>
          <table>
            <tr><th>Проект</th><th>Тип заявки</th><th>Версия</th><th>Автор</th><th>Подана</th><th>Статус</th><th>Действие</th></tr>
            <tr><td>Звёздный рейд</td><td>Публикация</td><td>1.2.0</td><td>dev@studio.ru</td><td>05.12 10:14</td><td>Ожидает</td><td>[Взять в работу]</td></tr>
            <tr><td>Кибергород</td><td>Обновление</td><td>2.0.1</td><td>dev2@studio.ru</td><td>05.12 09:40</td><td>На проверке</td><td>[Открыть]</td></tr>
            <tr><td>Арена магов</td><td>Квота серверов</td><td>—</td><td>dev@studio.ru</td><td>04.12 18:02</td><td>Ожидает</td><td>[Взять в работу]</td></tr>
          </table>
          <div class="card">
            <div class="card-h"><span>Проверка заявки: Звёздный рейд (v1.2.0)</span><span class="badge">Аудит-снимок зафиксирован</span></div>
            <div class="tabs">
              <div class="tab active">Песочница игры</div>
              <div class="tab">Карточка (RU / EN)</div>
              <div class="tab">Сравнение версий</div>
              <div class="tab">Сквозной чат</div>
            </div>
            <div class="field"><div class="label">Комментарий / причина отказа</div><div class="input">Укажите замечания или подтвердите соответствие требованиям...</div></div>
            <div class="row">
              <div class="btn btn-primary">Одобрить и опубликовать</div>
              <div class="btn">Отклонить с замечаниями</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  `,

  // 8. Панель администратора и журнал модерации
  'wf-admin': `
    <div class="win">
      <div class="topbar">
        <div class="nav"><span class="brand">Welwise Dev Hub</span><span class="active">Администрирование</span><span>Каталог игр</span><span>Журнал модерации</span><span>Серверы</span></div>
        <div class="nav"><span>Профиль</span><span>Выход</span></div>
      </div>
      <div class="body">
        <div class="col">
          <div class="grid4">
            <div class="kpi"><div class="k">Опубликованных игр</div><div class="v">62</div></div>
            <div class="kpi"><div class="k">Разработчиков</div><div class="v">24</div></div>
            <div class="kpi"><div class="k">Заявок в очереди</div><div class="v">5</div></div>
            <div class="kpi"><div class="k">Активных серверов</div><div class="v">18</div></div>
          </div>
          <div class="tabs">
            <div class="tab active">Модераторы</div>
            <div class="tab">Разработчики</div>
            <div class="tab">Журнал решений</div>
            <div class="tab">Узлы платформы</div>
          </div>
          <div class="card">
            <div class="card-h"><span>Управление модераторами</span><div class="btn btn-primary">+ Добавить модератора</div></div>
            <table>
              <tr><th>Имя</th><th>Электронная почта</th><th>Статус</th><th>Проверено за месяц</th><th>Среднее время</th><th>Действия</th></tr>
              <tr><td>Смирнова А.И.</td><td>mod1@welwise.com</td><td>Активен</td><td>34 заявки</td><td>6,2 ч</td><td>[Показатели] [Блокировать]</td></tr>
              <tr><td>Петров Д.С.</td><td>mod2@welwise.com</td><td>Активен</td><td>28 заявок</td><td>7,5 ч</td><td>[Показатели] [Блокировать]</td></tr>
            </table>
          </div>
        </div>
      </div>
    </div>
  `,
};

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1200, height: 900 }, deviceScaleFactor: 2 });
  for (const [name, body] of Object.entries(SCREENS)) {
    await page.setContent(`<!doctype html><html><head><meta charset="utf-8"><style>${CSS}</style></head><body>${body}</body></html>`);
    const el = await page.$('.win');
    await el.screenshot({ path: path.join(OUT, `${name}.png`) });
    console.log('ok:', `${name}.png`);
  }
  await browser.close();
})();
