#!/usr/bin/env python3
"""Генератор чистых ортогональных C4-диаграмм (landscape-as-is и containers)."""
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

OUT_C4 = Path('/home/michael/Projects/game-developer-hub/docs/c4')


class Canvas:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.els = []

    def add(self, s):
        self.els.append(s)

    def dashed_group(self, x, y, w, h, title, fill='#fafafa', title_size=18, title_pos='top'):
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" ry="10" '
            f'fill="{fill}" stroke="#333" stroke-width="1.6" stroke-dasharray="8 5"/>'
        )
        ty = y + 24 if title_pos == 'top' else y + h - 12
        tx = x + 14 if title_pos in ('top', 'bottom_left') else x + w - 14
        anc = ' text-anchor="end"' if title_pos == 'bottom_right' else ''
        self.add(
            f'<text x="{tx}" y="{ty}"{anc} font-size="{title_size}" '
            f'font-weight="bold" fill="#111">{escape(title)}</text>'
        )

    def actor(self, cx, top_y, lines, size=17):
        # Stick figure icon
        r = 12
        cy = top_y + r
        self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#fff" stroke="#111" stroke-width="1.8"/>')
        self.add(f'<line x1="{cx}" y1="{cy + r}" x2="{cx}" y2="{cy + r + 24}" stroke="#111" stroke-width="1.8"/>')
        self.add(f'<line x1="{cx - 18}" y1="{cy + r + 10}" x2="{cx + 18}" y2="{cy + r + 10}" stroke="#111" stroke-width="1.8"/>')
        self.add(f'<line x1="{cx}" y1="{cy + r + 24}" x2="{cx - 14}" y2="{cy + r + 42}" stroke="#111" stroke-width="1.8"/>')
        self.add(f'<line x1="{cx}" y1="{cy + r + 24}" x2="{cx + 14}" y2="{cy + r + 42}" stroke="#111" stroke-width="1.8"/>')
        ty = cy + r + 62
        for i, line in enumerate(lines):
            self.add(
                f'<text x="{cx}" y="{ty + i * (size + 4)}" text-anchor="middle" '
                f'font-size="{size}" font-weight="bold" fill="#000">{escape(line)}</text>'
            )

    def box(self, x, y, w, h, title, tech=None, desc=None, dashed=False, fill='#ffffff', title_size=17, desc_size=14):
        dash = ' stroke-dasharray="6 4"' if dashed else ''
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="7" ry="7" '
            f'fill="{fill}" stroke="#111" stroke-width="1.8"{dash}/>'
        )
        cx = x + w / 2
        lines = []
        if isinstance(title, list):
            for t in title:
                lines.append((t, title_size, 'bold', '#000'))
        else:
            lines.append((title, title_size, 'bold', '#000'))
        if tech:
            lines.append((tech, desc_size, 'italic', '#333'))
        if desc:
            for d in (desc if isinstance(desc, list) else [desc]):
                lines.append((d, desc_size, 'normal', '#222'))
        total_h = sum(sz + 5 for _, sz, _, _ in lines) - 5
        cur_y = y + (h - total_h) / 2 + lines[0][1] * 0.82
        for text, sz, weight, color in lines:
            style = ' font-style="italic"' if weight == 'italic' else f' font-weight="{weight}"'
            self.add(
                f'<text x="{cx}" y="{cur_y:.1f}" text-anchor="middle" '
                f'font-size="{sz}"{style} fill="{color}">{escape(text)}</text>'
            )
            cur_y += sz + 5

    def db(self, x, y, w, h, title, tech=None, desc=None, fill='#f5f5f5', title_size=17, desc_size=14):
        ry = 11
        cx = x + w / 2
        # Cylinder body
        self.add(
            f'<path d="M {x},{y + ry} L {x},{y + h - ry} '
            f'A {w/2},{ry} 0 0 0 {x + w},{y + h - ry} '
            f'L {x + w},{y + ry} Z" fill="{fill}" stroke="#111" stroke-width="1.8"/>'
        )
        self.add(
            f'<ellipse cx="{cx}" cy="{y + ry}" rx="{w/2}" ry="{ry}" '
            f'fill="{fill}" stroke="#111" stroke-width="1.8"/>'
        )
        lines = [(title, title_size, 'bold', '#000')]
        if tech:
            lines.append((tech, desc_size, 'italic', '#333'))
        if desc:
            for d in (desc if isinstance(desc, list) else [desc]):
                lines.append((d, desc_size, 'normal', '#222'))
        inner_y = y + 2 * ry + 4
        inner_h = h - 2 * ry - 8
        total_h = sum(sz + 4 for _, sz, _, _ in lines) - 4
        cur_y = inner_y + (inner_h - total_h) / 2 + lines[0][1] * 0.82
        for text, sz, weight, color in lines:
            style = ' font-style="italic"' if weight == 'italic' else f' font-weight="{weight}"'
            self.add(
                f'<text x="{cx}" y="{cur_y:.1f}" text-anchor="middle" '
                f'font-size="{sz}"{style} fill="{color}">{escape(text)}</text>'
            )
            cur_y += sz + 4

    def arrow(self, pts, label=None, lx=None, ly=None, size=14, bidir=False, dashed=False, anchor='middle'):
        d = 'M ' + ' L '.join(f'{x},{y}' for x, y in pts)
        dash = ' stroke-dasharray="6 4"' if dashed else ''
        ms = ' marker-start="url(#arr-s)"' if bidir else ''
        self.add(
            f'<path d="{d}" fill="none" stroke="#111" stroke-width="1.6"{dash}'
            f' marker-end="url(#arr)"{ms}/>'
        )
        if label:
            lines = label if isinstance(label, list) else [label]
            # White pill behind label for clean readability
            max_len = max(len(l) for l in lines)
            pw = max_len * size * 0.56 + 10
            ph = len(lines) * (size + 3) + 4
            px = lx - pw / 2 if anchor == 'middle' else (lx - 4 if anchor == 'start' else lx - pw + 4)
            py = ly - size + 1
            self.add(f'<rect x="{px:.1f}" y="{py:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="3" fill="#ffffff" fill-opacity="0.92"/>')
            for i, line in enumerate(lines):
                self.add(
                    f'<text x="{lx}" y="{ly + i * (size + 3)}" text-anchor="{anchor}" '
                    f'font-size="{size}" fill="#111">{escape(line)}</text>'
                )

    def save(self, name):
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">
<defs>
  <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">
    <path d="M 0 1 L 10 5 L 0 9 z" fill="#111"/>
  </marker>
  <marker id="arr-s" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="7" markerHeight="7" orient="auto">
    <path d="M 10 1 L 0 5 L 10 9 z" fill="#111"/>
  </marker>
</defs>
<style>
  text {{ font-family: "Liberation Serif", "Times New Roman", serif; }}
</style>
<rect width="100%" height="100%" fill="#ffffff"/>
''' + '\n'.join(self.els) + '\n</svg>\n'
        svg_path = OUT_C4 / f'{name}.svg'
        png_path = OUT_C4 / f'{name}.png'
        svg_path.write_text(svg, encoding='utf-8')
        subprocess.run(['rsvg-convert', '-z', '2', '-o', str(png_path), str(svg_path)], check=True)
        print(f'Generated {svg_path.name} & {png_path.name}')


def build_landscape_as_is():
    c = Canvas(1440, 880)
    # Top row: Actors ordered directly above their target blocks -> ZERO crossings!
    c.actor(150, 14, ['Разработчик игр'])
    c.actor(390, 14, ['Модератор'])
    c.actor(675, 14, ['Игрок'])
    c.actor(980, 14, ['Ведущий менеджер'])
    c.actor(1260, 14, ['Инженер по', 'эксплуатации'])

    # Left dashed box: Ручные каналы вне платформы (title at bottom-left, clear of arrows)
    c.dashed_group(30, 210, 355, 645, 'Ручные каналы (вне платформы)', fill='#f7f7f7', title_size=15, title_pos='bottom_left')
    c.box(55, 245, 305, 130, 'Мессенджер и почта', '[Telegram, e-mail]',
          ['Передача карточек, замечаний', 'модерации и запросов к инженеру'], dashed=True, fill='#ffffff')
    c.box(55, 425, 305, 130, 'Репозитории и файлы', '[Git, файлообменники]',
          ['Передача архивов HTML5,', 'ручные сценарии выкладки'], dashed=True, fill='#ffffff')
    c.box(55, 610, 305, 130, 'Отчёты и таблицы', '[XLSX / PDF]',
          ['Ежемесячная выгрузка отчётов', 'для авторов и расчёт выплат'], dashed=True, fill='#ffffff')

    # Right dashed box: Существующая платформа Welwise Games (AS-IS)
    c.dashed_group(430, 210, 980, 645, 'Существующая инфраструктура Welwise Games (Linux, Docker, welwise-games-network)', fill='#fafafa', title_size=16, title_pos='bottom_right')

    # Row 1 inside platform
    c.box(465, 245, 415, 130, 'Веб-сайт и каталог игр', '[Nginx, Angular SSR, JS-SDK]',
          ['Витрина welwise-games.online,', 'статика HTML5-игр и partners'], fill='#ffffff')
    c.box(955, 245, 420, 130, 'Контейнеры игровых серверов', '[Docker: game-online-1..N]',
          ['Статически прописаны в nginx.conf', '(порты 7777..7780), работают 24/7'], fill='#ffffff')

    # Row 2 inside platform
    c.box(465, 445, 415, 135, 'Сервисы аналитики и покупок', '[clients-gateway, .NET Core]',
          ['PlayerGameAnalytics (8081),', 'PurchaseService (8088), Wallet (8085)'], fill='#ffffff')
    c.box(955, 445, 420, 135, 'Внутренние панели персонала', '[MetricsDashboard, Grafana, Dozzle]',
          ['analytics / monitoring / logs (.htpasswd):', 'метрики для менеджера, логи для инженера'], fill='#ffffff')

    # Row 3 inside platform
    c.db(520, 665, 305, 110, 'PostgreSQL и Redis', '[postgres-db, redis-db]',
         ['Хранение событий аналитики', 'и данных покупок'], title_size=16, desc_size=13)
    c.box(955, 665, 420, 110, 'Файловое хранилище Nginx', '[/var/www/html/games, assets]',
          ['Статические сборки игр и медиа,', 'обновляются инженером вручную'], fill='#f5f5f5')

    # --- Arrows (strictly orthogonal, ZERO crossings) ---
    # Разработчик -> Мессенджер (прямо вниз)
    c.arrow([(150, 108), (150, 245)], ['Заявки, сборки,', 'запросы'], 150, 152, bidir=True)
    # Модератор -> Мессенджер (влево) и Веб-сайт (вправо)
    c.arrow([(370, 108), (370, 155), (275, 155), (275, 245)], 'Замечания', 318, 149)
    c.arrow([(410, 108), (410, 155), (535, 155), (535, 245)], 'Тест в браузере', 485, 149)
    # Игрок -> Веб-сайт (прямо вниз)
    c.arrow([(675, 108), (675, 245)], 'HTTPS, веб-игры', 675, 158, bidir=True)
    # Ведущий менеджер -> Внутренние панели (по центральному коридору x=928)
    c.arrow([(980, 108), (980, 170), (928, 170), (928, 485), (955, 485)], 'Просмотр метрик', 980, 144)
    # Инженер -> Контейнеры (прямо вниз, старт ниже 2-й строки подписи актора)
    c.arrow([(1260, 130), (1260, 245)], ['SSH, Docker,', 'nginx.conf'], 1260, 168, bidir=True)

    # Inside manual channels
    c.arrow([(207, 375), (207, 425)], None)
    # Manual -> Nginx static (внизу по коридору y=805)
    c.arrow([(360, 490), (402, 490), (402, 805), (1165, 805), (1165, 775)],
            'Ручная сборка и выкладка инженером в /var/www/html/games', 785, 799)
    # MetricsDashboard -> Отчёты (по чистому коридору y=612, подпись слева от БД)
    c.arrow([(955, 545), (928, 545), (928, 614), (416, 614), (416, 675), (360, 675)],
            'Ручная выгрузка отчётов (раз в месяц)', 575, 608)

    # Inside platform
    c.arrow([(672, 375), (672, 445)], 'REST / JS-SDK', 672, 415)
    c.arrow([(880, 310), (955, 310)], 'WS', 917, 299, bidir=True, size=13)
    c.arrow([(672, 580), (672, 665)], 'SQL / Redis', 672, 646)
    c.arrow([(880, 512), (955, 512)], 'API', 908, 502, size=13)
    c.arrow([(1165, 375), (1165, 445)], 'Логи / метрики', 1165, 415)
    # Файловое хранилище -> Веб-сайт (чистый правый край x=1392 -> y=225? Нет, проще: коридор x=905 между колонками!)
    c.arrow([(1020, 665), (1020, 632), (904, 632), (904, 345), (880, 345)], None)

    c.save('landscape-as-is')


def build_containers():
    c = Canvas(1440, 1020)

    # Top row: Actors
    c.actor(420, 14, ['Разработчик, модератор,', 'администратор'])
    c.actor(1080, 14, ['Игрок', '(веб-браузер)'])

    # Outer boundary: Разрабатываемая система
    c.dashed_group(25, 155, 1390, 610, 'Разрабатываемая система (Game Developer Hub)')

    # Layer 1: Nginx
    c.box(460, 195, 520, 88, 'Веб-сервер', '[Nginx]',
          'Отдаёт SPA, статику игр и медиа; проксирует /api и /game-proxy', fill='#ffffff')

    # Layer 2: Frontend, Gateway, Ingress Proxy
    c.box(55, 340, 340, 96, 'Веб-приложение', '[Vue 3, TypeScript]',
          ['Кабинет разработчика, модерация', 'и администрирование'], fill='#ffffff')
    c.box(460, 340, 360, 96, 'API-шлюз', '[Go, grpc-gateway]',
          ['Трансляция REST в gRPC,', 'приём и отдача файлов'], fill='#ffffff')
    c.box(960, 340, 420, 96, 'Входной прокси', '[Go, WebSocket]',
          ['Маршрутизация игрового трафика', 'к контейнерам серверов'], fill='#ffffff')

    # Layer 3: Domain microservices box
    c.dashed_group(55, 480, 915, 145, 'Сервисы предметных областей [Go, gRPC]', fill='#f4f4f4', title_size=16)
    c.box(75, 516, 200, 92, 'Учётные записи', '[SSO, gRPC]', ['Вход, JWT, роли'], title_size=16, desc_size=13)
    c.box(295, 516, 215, 92, 'Проекты', '[Project Mgr, gRPC]', ['Черновики, релизы'], title_size=16, desc_size=13)
    c.box(530, 516, 195, 92, 'Модерация', '[Moderation, gRPC]', ['Заявки, аудит, чат'], title_size=16, desc_size=13)
    c.box(745, 516, 205, 92, 'Оркестрация', '[Orchestrator, gRPC]', ['Узлы, политики, очередь'], title_size=16, desc_size=13)

    # External systems box (right of services)
    c.box(1020, 505, 360, 108, 'Смежные системы площадки', '[SMTP, HTTPS]',
          ['Почта, аналитика, покупки', '(внешние сервисы Welwise Games)'], dashed=True, fill='#f7f7f7')

    # Layer 4: Data stores
    c.db(75, 660, 290, 92, 'SeaweedFS', '[S3 API]', 'Сборки, медиа, вложения', title_size=16, desc_size=13)
    c.db(445, 660, 300, 92, 'PostgreSQL 17', '[SQL]', 'Единая БД (схемы 4 сервисов)', title_size=16, desc_size=13)
    c.db(825, 660, 300, 92, 'Valkey 8', '[RESP]', 'Состояния, redsync, маршруты', title_size=16, desc_size=13)

    # Bottom boundary: Вычислительный узел
    c.dashed_group(260, 805, 1155, 198, 'Вычислительный узел [Linux, Docker Engine]')
    c.box(295, 860, 320, 112, 'Агент узла', '[Go, gRPC]',
          ['Управление контейнерами,', 'сбор метрик и бэкапов'], fill='#ffffff')
    c.box(690, 860, 310, 112, 'Экземпляр сервера', '[Контейнер Docker]',
          ['Серверная сборка игры', '(WebSocket / UDP)'], fill='#ffffff')
    c.box(1075, 860, 310, 112, 'Сервис данных игры', '[Контейнер Docker]',
          ['PostgreSQL / Redis или том', 'для игровой сессии'], fill='#ffffff')

    # --- Arrows (strictly orthogonal, clean corridors) ---
    # Actors -> Nginx
    c.arrow([(420, 114), (420, 145), (600, 145), (600, 195)], 'HTTPS', 505, 139)
    c.arrow([(1080, 114), (1080, 145), (840, 145), (840, 195)], 'HTTPS, WebSocket', 965, 139)

    # Nginx -> Frontend, Gateway, Ingress
    c.arrow([(540, 283), (540, 312), (225, 312), (225, 340)], 'Статика SPA', 370, 306)
    c.arrow([(640, 283), (640, 340)], '/api (HTTP)', 640, 314)
    c.arrow([(860, 283), (860, 312), (1170, 312), (1170, 340)], '/game-proxy (WS)', 1015, 306)

    # Gateway -> Services group
    c.arrow([(640, 436), (640, 480)], 'gRPC', 666, 463)
    # Gateway -> SeaweedFS (files) along left corridor (x=420 -> down to y=640 -> SeaweedFS)
    c.arrow([(460, 395), (425, 395), (425, 458), (42, 458), (42, 706), (75, 706)], 'S3: файлы', 425, 452)
    # Frontend -> SeaweedFS? No, Nginx serves /games, /media from SeaweedFS, keep diagram clean:
    # Inter-service arrows
    c.arrow([(510, 562), (530, 562)], None, bidir=True)
    c.arrow([(725, 562), (745, 562)], None, bidir=True)

    # Services -> Data stores (clean vertical drops from services group bottom y=625)
    c.arrow([(295, 625), (295, 660)], 'S3', 316, 646)
    c.arrow([(595, 625), (595, 660)], 'SQL', 618, 646)
    c.arrow([(895, 625), (895, 660)], 'RESP', 924, 646)

    # Services -> External systems
    c.arrow([(970, 558), (1020, 558)], None)

    # Ingress Proxy -> Valkey (routes)
    c.arrow([(1005, 436), (1005, 640), (1060, 640), (1060, 660)], 'RESP: маршруты', 1075, 634)

    # Ingress Proxy -> Game Server Instance (right corridor x=1402)
    c.arrow([(1380, 388), (1402, 388), (1402, 782), (845, 782), (845, 860)],
            'WebSocket (игровой трафик)', 1220, 776)

    # Orchestrator -> Node Agent (enters Agent at x=605, strictly right of group title text)
    c.arrow([(780, 608), (780, 782), (605, 782), (605, 860)],
            'gRPC: команды, статусы, логи', 655, 776, bidir=True)

    # Inside Compute Node
    c.arrow([(615, 916), (690, 916)], ['Docker API'], 652, 900, bidir=True, size=13)
    c.arrow([(1000, 916), (1075, 916)], ['SQL / RESP'], 1037, 900, bidir=True, size=13)
    # Agent -> Data service (bottom rail y=990)
    c.arrow([(455, 972), (455, 991), (1230, 991), (1230, 972)], 'Docker API (бэкап/запуск)', 845, 987, size=13)

    c.save('containers')


if __name__ == '__main__':
    build_landscape_as_is()
    build_containers()
