// Генератор макетов существующих документов AS-IS (для Приложения, по методичке АСОИУ 2026, стр. 19-20, 112-115).
// Запуск: node docs_as_is_gen.cjs
const path = require('path');
const { chromium } = require('/home/michael/Projects/game-developer-hub/src/frontend/node_modules/playwright-core');

const OUT = __dirname;

const CSS = `
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: "Times New Roman", "Liberation Serif", serif;
    font-size: 15px;
    line-height: 1.35;
    color: #000;
    background: #fff;
    padding: 12px;
  }
  .sheet {
    width: 1020px;
    border: 2px solid #000;
    padding: 20px 24px;
    background: #fff;
  }
  .hdr {
    display: flex;
    justify-content: space-between;
    border-bottom: 1.5px solid #000;
    padding-bottom: 10px;
    margin-bottom: 14px;
  }
  .hdr-title { font-size: 18px; font-weight: bold; }
  .hdr-meta { font-size: 14px; text-align: right; color: #333; }
  h2 { font-size: 16px; font-weight: bold; margin: 12px 0 6px; text-transform: uppercase; letter-spacing: 0.3px; }
  table { width: 100%; border-collapse: collapse; margin-top: 6px; font-size: 14px; }
  th, td { border: 1px solid #000; padding: 6px 8px; text-align: left; vertical-align: top; }
  th { background: #efefef; font-weight: bold; }
  .small { font-size: 13px; color: #333; }
  .sign { display: flex; justify-content: space-between; margin-top: 18px; font-size: 14px; }
  .badge { display: inline-block; border: 1px solid #000; padding: 1px 6px; font-size: 12px; font-weight: bold; }
  .excel-bar {
    background: #eaeaea;
    border: 1px solid #000;
    border-bottom: none;
    padding: 6px 10px;
    font-family: "Liberation Sans", Arial, sans-serif;
    font-size: 13px;
    display: flex;
    justify-content: space-between;
  }
  .col-id { text-align: center; background: #f2f2f2; font-weight: bold; width: 32px; }
`;

const DOC_REQUEST = `
<div class="sheet">
  <div class="hdr">
    <div>
      <div class="hdr-title">ЗАЯВКА НА ПУБЛИКАЦИЮ ВЕБ-ИГРЫ (ФОРМА AS-IS)</div>
      <div class="small">ИП Теплов С.Д. (игровая площадка Welwise Games) — канал приёма: e-mail / Telegram</div>
    </div>
    <div class="hdr-meta">
      <div>Рег. №: <b>WG-2026-041</b></div>
      <div>Дата: <b>12.03.2026</b></div>
    </div>
  </div>

  <h2>1. Сведения о разработчике и проекте</h2>
  <table>
    <tr><th style="width:32%">Поле</th><th>Заполненное значение</th></tr>
    <tr><td>Наименование студии / разработчика</td><td>IndieLab Studio (контакт: dev@indielab.example, @indielab_dev)</td></tr>
    <tr><td>Название игры (рус. / англ.)</td><td>Звёздный рейд / Star Raid</td></tr>
    <tr><td>Жанр и целевая аудитория</td><td>Аркадный шутер, HTML5 / WebGL, 12+</td></tr>
    <tr><td>Краткое описание для каталога</td><td>Кооперативный космический шутер в браузере с таблицей лидеров и сессиями до 8 игроков.</td></tr>
    <tr><td>Тип игры</td><td>[x] Сетевая (требуется игровой сервер) &nbsp;&nbsp; [ ] Одиночная клиентская</td></tr>
  </table>

  <h2>2. Передаваемые файлы и ссылки</h2>
  <table>
    <tr><th style="width:28%">Материал</th><th style="width:42%">Способ передачи / ссылка</th><th>Примечание</th></tr>
    <tr><td>Архив веб-сборки (HTML5)</td><td>Ссылка на облачный диск (star-raid-v1.0.zip, 48 МБ)</td><td>index.html в корне архива</td></tr>
    <tr><td>Графические материалы</td><td>Вложение в письме: icon_512.png, cover_1280x720.jpg</td><td>Видео не приложено</td></tr>
    <tr><td>Серверная сборка</td><td>Docker-образ: registry.example/star-raid-srv:1.0</td><td>Порт 7777/TCP (WebSocket), 512 МБ RAM</td></tr>
  </table>

  <h2>3. Отметки модерации (заполняется вручную)</h2>
  <table>
    <tr><th style="width:22%">Дата</th><th style="width:24%">Ответственный</th><th>Замечание / решение</th><th style="width:18%">Статус</th></tr>
    <tr><td>13.03.2026</td><td>Модератор (Иванова А.С.)</td><td>Не указана политика обработки событий SDK, завышен размер текстур.</td><td><span class="badge">Доработка</span></td></tr>
    <tr><td>16.03.2026</td><td>Модератор (Иванова А.С.)</td><td>Повторная проверка пройдена, передано администратору для выкладки.</td><td><span class="badge">Одобрено</span></td></tr>
  </table>

  <div class="sign">
    <div>Разработчик: ___________________ (подпись / ник)</div>
    <div>Модератор: ___________________ (Иванова А.С.)</div>
  </div>
</div>
`;

const DOC_SERVERS = `
<div class="sheet">
  <div class="hdr">
    <div>
      <div class="hdr-title">РЕЕСТР ВЫЧИСЛИТЕЛЬНЫХ УЗЛОВ И ИГРОВЫХ СЕРВЕРОВ (ФОРМА AS-IS)</div>
      <div class="small">Файл: servers_registry_2026.xlsx — лист «Активные контейнеры» (ведение вручную)</div>
    </div>
    <div class="hdr-meta">
      <div>Обновлено: <b>18.03.2026 14:20</b></div>
      <div>Ответственный: <b>Системный администратор</b></div>
    </div>
  </div>

  <div class="excel-bar">
    <span><b>fx</b> =COUNTIF(H2:H7;"Работает")</span>
    <span>Лист 1 из 3: Активные контейнеры | Узлы | Архив</span>
  </div>
  <table style="margin-top:0">
    <tr>
      <th class="col-id">#</th>
      <th>Узел (IP)</th>
      <th>Игра / версия</th>
      <th>Контейнер</th>
      <th>Порт</th>
      <th>Лимит (CPU/RAM)</th>
      <th>Владелец</th>
      <th>Статус</th>
      <th>Комментарий</th>
    </tr>
    <tr>
      <td class="col-id">1</td><td>node-msk-01<br><span class="small">10.10.1.11</span></td><td>Star Raid v1.0</td><td>sr-srv-01</td><td>7777</td><td>1 vCPU / 512 МБ</td><td>Площадка</td><td>Работает</td><td>Запущен вручную по SSH</td>
    </tr>
    <tr>
      <td class="col-id">2</td><td>node-msk-01<br><span class="small">10.10.1.11</span></td><td>Arena Clash v2.3</td><td>ac-srv-01</td><td>7778</td><td>1 vCPU / 1 ГБ</td><td>Площадка</td><td>Работает</td><td>Пиковая нагрузка вечером</td>
    </tr>
    <tr>
      <td class="col-id">3</td><td>node-msk-02<br><span class="small">10.10.1.12</span></td><td>Arena Clash v2.3</td><td>ac-srv-02</td><td>7779</td><td>1 vCPU / 1 ГБ</td><td>Площадка</td><td>Сбой</td><td>Перезапустить вручную (OOM)</td>
    </tr>
    <tr>
      <td class="col-id">4</td><td>node-msk-02<br><span class="small">10.10.1.12</span></td><td>Pixel Drift v1.4</td><td>pd-srv-01</td><td>7780</td><td>0.5 vCPU / 512 МБ</td><td>Площадка</td><td>Простой</td><td>0 игроков 3 дня, забыли остановить</td>
    </tr>
    <tr>
      <td class="col-id">5</td><td>dev-ext-01<br><span class="small">185.x.x.42</span></td><td>Dungeon Co-op v0.9</td><td>dc-srv-01</td><td>8100</td><td>2 vCPU / 2 ГБ</td><td>Разработчик</td><td>Нет связи</td><td>Запрос статуса в Telegram</td>
    </tr>
  </table>
  <div class="small" style="margin-top:10px">
    * Примечание: данные об игроках, сбоях и занятых портах обновляются администратором вручную по обращениям в Telegram.
  </div>
</div>
`;

async function main() {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1100, height: 900 }, deviceScaleFactor: 2 });
  for (const [name, body] of [['doc-as-is-request', DOC_REQUEST], ['doc-as-is-servers', DOC_SERVERS]]) {
    await page.setContent(`<!doctype html><html><head><meta charset="utf-8"><style>${CSS}</style></head><body>${body}</body></html>`);
    const el = await page.$('.sheet');
    const out = path.join(OUT, `${name}.png`);
    await el.screenshot({ path: out });
    console.log('Generated', out);
  }
  await browser.close();
}

main().catch((e) => { console.error(e); process.exit(1); });
