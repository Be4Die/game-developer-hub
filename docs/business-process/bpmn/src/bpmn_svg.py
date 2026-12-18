"""Компактный генератор BPMN 2.0 диаграмм (SVG -> PNG) под альбомный лист А4 (~1.45:1).

Элементы BPMN 2.0:
  - Пул с горизонтальными дорожками (Pool / Lanes).
  - Задачи (Task) со значками типа: пользовательская (user), сервисная (service), ручная (manual).
  - События: начальное (start), конечное (end), промежуточное таймер/сообщение/условие,
    граничные события на кромке подпроцесса (непрерывающие — пунктир, прерывающие — сплошная).
  - Шлюзы: исключающий XOR (×).
  - Развёрнутый подпроцесс (скруглённая рамка).
  - Текстовые аннотации (пунктирная скобка).
  - Ортогональные потоки управления (Sequence Flow) без длинных пустых пролётов.
"""
import pathlib
import subprocess
from xml.sax.saxutils import escape

OUT = pathlib.Path(__file__).resolve().parent.parent
FONT = 'Times New Roman'


class BpmnSvg:
    def __init__(self, w, title, lanes):
        """lanes: [(id, label, height_px), ...]"""
        self.w = w
        self.title = title
        self.lanes = lanes
        self.hdr_pool = 36
        self.hdr_lane = 46
        self.x0 = 16
        self.y0 = 16
        self.lane_y = {}
        y = self.y0
        for lid, _, lh in lanes:
            self.lane_y[lid] = (y, lh)
            y += lh
        self.h = y + 16
        self.els = []
        self.nodes = {}
        self._draw_pool()

    def add(self, s):
        self.els.append(s)

    def _draw_pool(self):
        ph = self.h - 2 * self.y0
        pw = self.w - 2 * self.x0
        # Внешняя рамка пула
        self.add(f'<rect x="{self.x0}" y="{self.y0}" width="{pw}" height="{ph}" fill="#FFFFFF" stroke="#000000" stroke-width="2"/>')
        # Заголовок пула (вертикальный)
        self.add(f'<rect x="{self.x0}" y="{self.y0}" width="{self.hdr_pool}" height="{ph}" fill="#F2F2F2" stroke="#000000" stroke-width="1.6"/>')
        cx = self.x0 + self.hdr_pool / 2
        cy = self.y0 + ph / 2
        self.add(
            f'<text x="{cx:.1f}" y="{cy:.1f}" font-family="{FONT}" font-size="18" font-weight="bold" '
            f'text-anchor="middle" dominant-baseline="middle" transform="rotate(-90 {cx:.1f} {cy:.1f})" fill="#000000">{escape(self.title)}</text>'
        )
        # Дорожки
        lx = self.x0 + self.hdr_pool
        lw = pw - self.hdr_pool
        for lid, label, lh in self.lanes:
            ly, _ = self.lane_y[lid]
            self.add(f'<rect x="{lx}" y="{ly}" width="{lw}" height="{lh}" fill="none" stroke="#000000" stroke-width="1.4"/>')
            self.add(f'<rect x="{lx}" y="{ly}" width="{self.hdr_lane}" height="{lh}" fill="#FAFAFA" stroke="#000000" stroke-width="1.4"/>')
            tcx = lx + self.hdr_lane / 2
            tcy = ly + lh / 2
            lines = label.split('\n')
            n = len(lines)
            for i, ln in enumerate(lines):
                off = (i - (n - 1) / 2) * 17
                self.add(
                    f'<text x="{tcx + off:.1f}" y="{tcy:.1f}" font-family="{FONT}" font-size="15" font-weight="bold" '
                    f'text-anchor="middle" dominant-baseline="middle" transform="rotate(-90 {tcx + off:.1f} {tcy:.1f})" fill="#000000">{escape(ln)}</text>'
                )

    def text(self, x, y, lines, size=15, bold=False, italic=False, anchor='middle', lh=1.18):
        if isinstance(lines, str):
            lines = lines.split('\n')
        style = ''
        if bold:
            style += ' font-weight="bold"'
        if italic:
            style += ' font-style="italic"'
        n = len(lines)
        y0 = y - (n - 1) * size * lh / 2 + size * 0.34
        for i, ln in enumerate(lines):
            self.add(
                f'<text x="{x:.1f}" y="{y0 + i * size * lh:.1f}" font-family="{FONT}" font-size="{size}"'
                f'{style} text-anchor="{anchor}" fill="#000000">{escape(ln)}</text>'
            )

    def _icon(self, kind, x, y):
        if kind == 'user':
            # Силуэт пользователя
            self.add(f'<circle cx="{x + 8}" cy="{y + 5}" r="3.5" fill="none" stroke="#000" stroke-width="1.3"/>')
            self.add(f'<path d="M {x + 2},{y + 15} C {x + 2},{y + 10} {x + 14},{y + 10} {x + 14},{y + 15}" fill="none" stroke="#000" stroke-width="1.3"/>')
        elif kind == 'service':
            # Шестерёнка
            cx, cy = x + 8, y + 8
            self.add(f'<circle cx="{cx}" cy="{cy}" r="4.5" fill="none" stroke="#000" stroke-width="1.4" stroke-dasharray="2.4,1.6"/>')
            self.add(f'<circle cx="{cx}" cy="{cy}" r="1.8" fill="none" stroke="#000" stroke-width="1.2"/>')
        elif kind == 'manual':
            # Рука (прямоугольник с 3 зубцами)
            self.add(f'<path d="M {x + 2},{y + 13} L {x + 2},{y + 5} L {x + 14},{y + 5} L {x + 14},{y + 13} Z M {x + 6},{y + 5} L {x + 6},{y + 10} M {x + 10},{y + 5} L {x + 10},{y + 10}" fill="none" stroke="#000" stroke-width="1.2"/>')

    def task(self, nid, lane, cx, dy, label, kind='user', w=156, h=74, size=15):
        ly, lh = self.lane_y[lane]
        cy = ly + lh * dy
        x, y = cx - w / 2, cy - h / 2
        self.nodes[nid] = (x, y, w, h, cx, cy)
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" rx="10" ry="10" fill="#FFFFFF" stroke="#000000" stroke-width="1.8"/>')
        if kind:
            self._icon(kind, x + 6, y + 5)
        self.text(cx, cy + (4 if kind else 0), label, size=size)

    def subprocess(self, nid, lane, x, y_off, w, h, label):
        ly, _ = self.lane_y[lane]
        y = ly + y_off
        self.nodes[nid] = (x, y, w, h, x + w / 2, y + h / 2)
        self.add(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w}" height="{h}" rx="14" ry="14" fill="#FCFCFC" stroke="#000000" stroke-width="1.8"/>')
        self.text(x + 14, y + 18, label, size=15, bold=True, anchor='start')

    def event(self, nid, lane, cx, dy, kind='start', label='', lpos='bottom', r=19, abs_y=None):
        ly, lh = self.lane_y[lane]
        cy = abs_y if abs_y is not None else ly + lh * dy
        self.nodes[nid] = (cx - r, cy - r, 2 * r, 2 * r, cx, cy)
        dashed = kind in ('b_cond', 'b_timer', 'b_msg')
        dash_attr = ' stroke-dasharray="4,3"' if dashed else ''
        sw = 3.2 if kind == 'end' else 1.8
        self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r}" fill="#FFFFFF" stroke="#000000" stroke-width="{sw}"{dash_attr}/>')
        if kind in ('timer', 'msg', 'cond', 'b_cond', 'b_timer', 'b_msg', 'bi_msg'):
            self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="{r - 4}" fill="none" stroke="#000000" stroke-width="1.2"{dash_attr}/>')
        # Внутренний символ события
        if kind in ('timer', 'b_timer'):
            self.add(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="9" fill="none" stroke="#000" stroke-width="1.2"/>')
            self.add(f'<path d="M {cx:.1f},{cy:.1f} L {cx:.1f},{cy - 6:.1f} M {cx:.1f},{cy:.1f} L {cx + 5:.1f},{cy:.1f}" stroke="#000" stroke-width="1.3"/>')
        elif kind in ('msg', 'b_msg', 'bi_msg'):
            self.add(f'<rect x="{cx - 8:.1f}" y="{cy - 5.5:.1f}" width="16" height="11" fill="none" stroke="#000" stroke-width="1.2"/>')
            self.add(f'<path d="M {cx - 8:.1f},{cy - 5.5:.1f} L {cx:.1f},{cy + 1:.1f} L {cx + 8:.1f},{cy - 5.5:.1f}" fill="none" stroke="#000" stroke-width="1.2"/>')
        elif kind in ('cond', 'b_cond'):
            self.add(f'<rect x="{cx - 6:.1f}" y="{cy - 7.5:.1f}" width="12" height="15" fill="none" stroke="#000" stroke-width="1.2"/>')
            for k in (-3.5, 0, 3.5):
                self.add(f'<line x1="{cx - 4:.1f}" y1="{cy + k:.1f}" x2="{cx + 4:.1f}" y2="{cy + k:.1f}" stroke="#000" stroke-width="1"/>')
        if label:
            lines = label.split('\n')
            if lpos == 'bottom':
                self.text(cx, cy + r + 14 + (len(lines) - 1) * 7, lines, size=14)
            elif lpos == 'top':
                self.text(cx, cy - r - 12 - (len(lines) - 1) * 7, lines, size=14)
            elif lpos == 'right':
                self.text(cx + r + 8, cy, lines, size=14, anchor='start')
            elif lpos == 'left':
                self.text(cx - r - 8, cy, lines, size=14, anchor='end')

    def gw(self, nid, lane, cx, dy, label='', lpos='bottom', symbol='×', r=24):
        ly, lh = self.lane_y[lane]
        cy = ly + lh * dy
        self.nodes[nid] = (cx - r, cy - r, 2 * r, 2 * r, cx, cy)
        pts = f'{cx},{cy - r} {cx + r},{cy} {cx},{cy + r} {cx - r},{cy}'
        self.add(f'<polygon points="{pts}" fill="#FFFFFF" stroke="#000000" stroke-width="1.8"/>')
        if symbol:
            self.text(cx, cy + 1, symbol, size=24, bold=True)
        if label:
            lines = label.split('\n')
            if lpos == 'bottom':
                self.text(cx, cy + r + 14 + (len(lines) - 1) * 7, lines, size=14)
            elif lpos == 'top':
                self.text(cx, cy - r - 12 - (len(lines) - 1) * 7, lines, size=14)
            elif lpos == 'left':
                self.text(cx - r - 8, cy, lines, size=14, anchor='end')
            elif lpos == 'right':
                self.text(cx + r + 8, cy, lines, size=14, anchor='start')

    def port(self, nid, side, off=0):
        x, y, w, h, cx, cy = self.nodes[nid]
        return {
            'l': (x, cy + off),
            'r': (x + w, cy + off),
            't': (cx + off, y),
            'b': (cx + off, y + h),
        }[side]

    def flow(self, a, sa, b, sb, via=None, label='', lx=None, ly=None, off_a=0, off_b=0, anchor='middle'):
        p0 = self.port(a, sa, off_a)
        p1 = self.port(b, sb, off_b)
        pts = [p0, *(via or []), p1]
        if not via and abs(p0[0] - p1[0]) > 1 and abs(p0[1] - p1[1]) > 1:
            if sa in 'lr' and sb in 'tb':
                pts = [p0, (p1[0], p0[1]), p1]
            elif sa in 'tb' and sb in 'lr':
                pts = [p0, (p0[0], p1[1]), p1]
            elif sa in 'lr':
                mx = (p0[0] + p1[0]) / 2
                pts = [p0, (mx, p0[1]), (mx, p1[1]), p1]
            else:
                my = (p0[1] + p1[1]) / 2
                pts = [p0, (p0[0], my), (p1[0], my), p1]
        d = ' '.join(('M' if i == 0 else 'L') + f' {px:.1f},{py:.1f}' for i, (px, py) in enumerate(pts))
        self.add(f'<path d="{d}" fill="none" stroke="#000000" stroke-width="1.6" marker-end="url(#arr)"/>')
        if label:
            if lx is None:
                lx = (pts[0][0] + pts[1][0]) / 2
                ly = (pts[0][1] + pts[1][1]) / 2 - 10
            self.text(lx, ly, label, size=14, bold=True, anchor=anchor)

    def note(self, target, side, x, y, text, w=175, h=38):
        tx, ty = self.port(target, side)
        my = y + h / 2
        # Ортогональная пунктирная линия ассоциации BPMN 2.0 (под углом 90°, без диагоналей)
        if side in 'tb':
            # Если аннотация правее или на оси — скобка слева; если левее — подключаемся к скобке слева через прямой угол
            ax = x
            d = f'M {tx:.1f},{ty:.1f} L {tx:.1f},{my:.1f} L {ax:.1f},{my:.1f}'
            if tx > x + 15:
                # Аннотация под/над блоком левее центра: открываем скобку слева, подходим сверху/снизу к её левому краю
                mid_y = (ty + y) / 2 if ty < y else (ty + y + h) / 2
                d = f'M {tx:.1f},{ty:.1f} L {tx:.1f},{mid_y:.1f} L {x:.1f},{mid_y:.1f} L {x:.1f},{my:.1f}'
        else:
            mx = (tx + x) / 2
            d = f'M {tx:.1f},{ty:.1f} L {mx:.1f},{ty:.1f} L {mx:.1f},{my:.1f} L {x:.1f},{my:.1f}'
        self.add(f'<path d="{d}" fill="none" stroke="#000" stroke-width="1.3" stroke-dasharray="4,3"/>')
        self.add(f'<path d="M {x + 12},{y} L {x},{y} L {x},{y + h} L {x + 12},{y + h}" fill="none" stroke="#000" stroke-width="1.5"/>')
        self.text(x + 8, my, text, size=14, italic=True, anchor='start')

    def save(self, name):
        svg_path = OUT / f'{name}.svg'
        png_path = OUT / f'{name}.png'
        body = '\n  '.join(self.els)
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">
  <defs>
    <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#000000"/>
    </marker>
  </defs>
  <rect width="{self.w}" height="{self.h}" fill="#FFFFFF"/>
  {body}
</svg>
'''
        svg_path.write_text(svg, encoding='utf-8')
        subprocess.run(['rsvg-convert', '-d', '220', '-p', '220', '-o', str(png_path), str(svg_path)], check=True)
        print(f'ok: {name}.svg, {name}.png ({self.w}x{self.h})')


def build_as_is_publication():
    d = BpmnSvg(1380, 'Публикация и обновление веб-игры — «как есть»', [
        ('dev', 'Разработчик\nигры', 210),
        ('eng', 'Инженер по\nэксплуатации / CI', 200),
        ('mod', 'Модератор', 175),
        ('mgr', 'Менеджер', 165),
    ])
    # Дорожка Разработчик
    d.event('s', 'dev', 150, 0.50, 'start', 'Игра готова\nк публикации')
    d.task('t1', 'dev', 310, 0.50, 'Запросить размещение\nв мессенджере', 'user', w=165)
    d.task('t3', 'dev', 530, 0.50, 'Загрузить сборку\nв репозиторий', 'user', w=155)
    d.task('t5', 'dev', 740, 0.50, 'Передать ссылку\nи карточку в чат', 'user', w=160)
    d.task('t7', 'dev', 955, 0.50, 'Доработать игру\nпо замечаниям', 'user', w=155)
    d.event('e1', 'dev', 1270, 0.50, 'end', 'Игра\nопубликована', lpos='top')

    # Дорожка Инженер / CI
    d.task('t2', 'eng', 310, 0.48, 'Настроить репозиторий\nи конвейер сборки', 'manual', w=175)
    d.task('t4', 'eng', 530, 0.48, 'Развернуть тестовую\nверсию (CI)', 'service', w=165)
    d.task('t9', 'eng', 1125, 0.48, 'Вручную перенести\nв рабочее окружение', 'manual', w=175)

    # Дорожка Модератор
    d.task('t6', 'mod', 740, 0.50, 'Проверить игру\nв тестовой среде', 'user', w=160)
    d.gw('g1', 'mod', 955, 0.50, 'Одобрено?', 'bottom')

    # Дорожка Менеджер (ежемесячный отчёт)
    d.event('tm', 'mgr', 1110, 0.48, 'timer', 'Раз в месяц')
    d.task('t10', 'mgr', 1270, 0.48, 'Выгрузить отчёт\nи отправить в чат', 'manual', w=155)

    # Потоки
    d.flow('s', 'r', 't1', 'l')
    d.flow('t1', 'b', 't2', 't')
    d.flow('t2', 'r', 't3', 'l', via=[(425, d.nodes['t2'][5]), (425, d.nodes['t3'][5])])
    d.flow('t3', 'b', 't4', 't')
    d.flow('t4', 'r', 't5', 'l', via=[(636, d.nodes['t4'][5]), (636, d.nodes['t5'][5])])
    d.flow('t5', 'b', 't6', 't')
    d.flow('t6', 'r', 'g1', 'l')
    d.flow('g1', 't', 't7', 'b', label='Нет', lx=932, ly=450)
    # Возврат на доработку (короткая верхняя дуга над t5)
    top_y = d.lane_y['dev'][0] + 24
    d.flow('t7', 't', 't3', 't', via=[(955, top_y), (530, top_y)])
    d.flow('g1', 'r', 't9', 'b', label='Да', lx=1025, ly=d.nodes['g1'][5] - 12, off_b=-22)
    d.flow('t9', 'b', 'tm', 't', via=[(1155, d.nodes['t9'][1] + 92), (1110, d.nodes['t9'][1] + 92)], off_a=30)
    d.flow('tm', 'r', 't10', 'l')
    d.flow('t10', 't', 'e1', 'b')

    # Аннотации узких мест (аккуратно выровнены по осям целевых блоков)
    d.note('t2', 'b', 330, d.lane_y['eng'][0] + 148, 'Ручная настройка (~9 дней)', w=210, h=34)
    d.note('t6', 'b', 755, d.lane_y['mod'][0] + 132, 'Переписка в чате (~5 дней)', w=205, h=34)
    d.note('t9', 't', 1140, d.lane_y['eng'][0] + 12, 'Выпуск ждёт инженера (1–2 дня)', w=215, h=34)

    d.save('as-is-publication')


def build_as_is_servers():
    d = BpmnSvg(1340, 'Управление игровыми серверами — «как есть»', [
        ('dev', 'Разработчик\nигры', 280),
        ('eng', 'Инженер по\nэксплуатации', 270),
    ])
    # Дорожка Разработчик
    d.event('s', 'dev', 150, 0.44, 'start', 'Серверная\nсборка готова')
    d.task('t1', 'dev', 310, 0.44, 'Запросить размещение\nв мессенджере', 'user', w=165)
    d.task('t3', 'dev', 530, 0.44, 'Загрузить образ\nв репозиторий', 'user', w=155)
    d.task('t5', 'dev', 745, 0.44, 'Запросить запуск\nв мессенджере', 'user', w=160)
    d.gw('g1', 'dev', 955, 0.44, 'Нужна\nоперация?', 'top')
    d.task('t7', 'dev', 1110, 0.74, 'Написать инженеру\n(рестарт / логи)', 'user', w=165)
    d.event('e1', 'dev', 1265, 0.44, 'end', 'Сервер работает\nкруглосуточно')

    # Дорожка Инженер
    d.task('t2', 'eng', 310, 0.46, 'Настроить конвейер\nи сервер вручную', 'manual', w=170)
    d.task('t4', 'eng', 530, 0.46, 'Доставить образ\nна сервер', 'service', w=160)
    d.task('t6', 'eng', 745, 0.46, 'Вручную запустить\nконтейнер', 'manual', w=160)
    d.task('t8', 'eng', 1110, 0.46, 'Выполнить команду\nи прислать журнал', 'manual', w=175)

    # Потоки
    d.flow('s', 'r', 't1', 'l')
    d.flow('t1', 'b', 't2', 't')
    d.flow('t2', 'r', 't3', 'l', via=[(425, d.nodes['t2'][5]), (425, d.nodes['t3'][5])])
    d.flow('t3', 'b', 't4', 't')
    d.flow('t4', 'r', 't5', 'l', via=[(638, d.nodes['t4'][5]), (638, d.nodes['t5'][5])])
    d.flow('t5', 'b', 't6', 't')
    d.flow('t6', 'r', 'g1', 'l', via=[(865, d.nodes['t6'][5]), (865, d.nodes['g1'][5])])
    d.flow('g1', 'r', 'e1', 'l', label='Нет', lx=1050, ly=d.nodes['g1'][5] - 12)
    d.flow('g1', 'b', 't7', 'l', label='Да', lx=975, ly=d.nodes['t7'][5] - 12)
    d.flow('t7', 'b', 't8', 't')
    d.flow('t8', 'l', 'g1', 'b', via=[(925, d.nodes['t8'][5]), (925, d.nodes['g1'][5] + 45)], off_b=-12)
    d.els.pop()
    d.flow('t8', 'l', 'g1', 'l', via=[(895, d.nodes['t8'][5]), (895, d.nodes['g1'][5] + 18)], off_b=10)

    # Аннотации
    d.note('t2', 'b', 330, d.lane_y['eng'][0] + 196, 'Отдельная ручная настройка для каждой игры', w=290, h=34)
    d.note('t8', 'b', 1130, d.lane_y['eng'][0] + 196, 'Ожидание: от часов до суток', w=200, h=34)
    d.note('e1', 't', 1110, d.lane_y['dev'][0] + 14, 'Простаивает без игроков', w=190, h=34)

    d.save('as-is-servers')


def build_to_be_publication():
    d = BpmnSvg(1380, 'Публикация и обновление веб-игры — «как должно быть»', [
        ('dev', 'Разработчик\nигры', 230),
        ('sys', 'Разрабатываемая\nсистема', 220),
        ('mod', 'Модератор', 195),
    ])
    # Дорожка Разработчик
    d.event('s', 'dev', 150, 0.52, 'start', 'Новая игра /\nобновление')
    d.task('t1', 'dev', 315, 0.52, 'Заполнить карточку,\nзагрузить сборку', 'user', w=170)
    d.task('t3', 'dev', 555, 0.52, 'Проверить в песочнице,\nподать заявку', 'user', w=175)
    d.task('t7', 'dev', 955, 0.52, 'Исправить замечания\nв чате проекта', 'user', w=170)
    d.task('t9', 'dev', 1150, 0.52, 'Смотреть аналитику\nи выгружать отчёт', 'user', w=165)
    d.event('e1', 'dev', 1310, 0.52, 'end', 'Игра\nопубликована')

    # Дорожка Система
    d.task('t2', 'sys', 315, 0.50, 'Распаковать сборку\nв песочнице', 'service', w=170)
    d.task('t4', 'sys', 555, 0.50, 'Зафиксировать\nаудит-снимок, очередь', 'service', w=175)
    d.task('t8', 'sys', 1150, 0.50, 'Опубликовать версию\nв рабочем каталоге', 'service', w=175)

    # Дорожка Модератор
    d.task('t5', 'mod', 755, 0.50, 'Взять заявку из очереди,\nпроверить по снимку', 'user', w=185)
    d.gw('g1', 'mod', 955, 0.50, 'Одобрено?', 'bottom')

    # Потоки
    d.flow('s', 'r', 't1', 'l')
    d.flow('t1', 'b', 't2', 't')
    d.flow('t2', 'r', 't3', 'l', via=[(435, d.nodes['t2'][5]), (435, d.nodes['t3'][5])])
    d.flow('t3', 'b', 't4', 't')
    d.flow('t4', 'b', 't5', 'l', via=[(555, d.nodes['t5'][5])])
    d.flow('t5', 'r', 'g1', 'l')
    d.flow('g1', 't', 't7', 'b', label='Нет', lx=933, ly=498)
    top_y = d.lane_y['dev'][0] + 24
    d.flow('t7', 't', 't1', 't', via=[(955, top_y), (315, top_y)])
    d.flow('g1', 'r', 't8', 'b', label='Да', lx=1040, ly=d.nodes['g1'][5] - 12)
    d.flow('t8', 't', 't9', 'b')
    d.flow('t9', 'r', 'e1', 'l')

    # Аннотации улучшений
    d.note('t2', 'b', 335, d.lane_y['sys'][0] + 166, '1–2 ч, без инженера', w=175, h=34)
    d.note('t5', 'b', 770, d.lane_y['mod'][0] + 146, '1–2 дня, сквозной чат', w=175, h=34)
    d.note('t9', 't', 1168, d.lane_y['dev'][0] + 14, 'По запросу (< 1 мин)', w=175, h=34)

    d.save('to-be-publication')


def build_to_be_servers():
    d = BpmnSvg(1400, 'Управление игровыми серверами — «как должно быть»', [
        ('dev', 'Разработчик\nигры', 210),
        ('mod', 'Модератор', 130),
        ('sys', 'Разрабатываемая\nсистема', 485),
    ])
    # Подготовка инфраструктуры (Разработчик + Модератор)
    d.event('s', 'dev', 150, 0.42, 'start', 'Нужен\nсервер')
    d.task('t1', 'dev', 310, 0.42, 'Загрузить\nсерверную сборку', 'user', w=160)
    d.gw('g1', 'dev', 465, 0.42, 'Свой узел?', 'top')
    d.task('t2', 'dev', 655, 0.30, 'Подключить\nагент узла', 'user', w=155, h=62)
    d.task('t3', 'dev', 655, 0.74, 'Подать заявку\nна квоту', 'user', w=155, h=62)
    d.task('t4', 'mod', 865, 0.50, 'Одобрить квоту\nсерверов', 'user', w=165, h=66)
    d.gw('g1m', 'dev', 1020, 0.42)
    d.task('t5', 'dev', 1210, 0.42, 'Задать политику\nоркестрации', 'user', w=170)

    d.flow('s', 'r', 't1', 'l')
    d.flow('t1', 'r', 'g1', 'l')
    d.flow('g1', 'r', 't2', 'l', via=[(530, d.nodes['g1'][5]), (530, d.nodes['t2'][5])], label='Да', lx=512, ly=d.nodes['t2'][5] - 10)
    d.flow('g1', 'b', 't3', 'l', label='Нет', lx=485, ly=d.nodes['t3'][5] - 12)
    d.flow('t3', 'r', 't4', 't')
    d.flow('t2', 'r', 'g1m', 'l', via=[(960, d.nodes['t2'][5]), (960, d.nodes['g1m'][5])])
    d.flow('t4', 'r', 'g1m', 'b')
    d.flow('g1m', 'r', 't5', 'l')

    # Развёрнутый подпроцесс в дорожке Система
    sp_x, sp_yoff, sp_w, sp_h = 125, 22, 1235, 290
    d.subprocess('sp', 'sys', sp_x, sp_yoff, sp_w, sp_h, 'Обслуживание игровых серверов (подпроцесс)')
    d.flow('t5', 'b', 'sp', 't', off_b=468)

    # Внутри подпроцесса
    d.event('si', 'sys', 175, 0.25, 'start')
    d.task('i1', 'sys', 315, 0.25, 'Запустить экземпляры\nпо политике', 'service', w=170, h=66)
    d.event('im', 'sys', 460, 0.25, 'msg', 'Запрос\nигрока')
    d.gw('ig', 'sys', 585, 0.25, 'Есть слот?', 'top')
    d.task('i3', 'sys', 1105, 0.25, 'Выдать адрес\nи порт сервера', 'service', w=165, h=66)
    d.event('ie', 'sys', 1280, 0.25, 'end', 'Игрок\nподключён')

    d.gw('ig2', 'sys', 585, 0.47, 'Политика?', 'left')
    d.task('i4', 'sys', 795, 0.41, 'Холодный запуск\nнового экземпляра', 'service', w=175, h=54)
    d.task('i5', 'sys', 795, 0.54, 'Поставить игрока\nв очередь', 'service', w=175, h=52)
    d.event('ic', 'sys', 970, 0.54, 'cond', 'Слот\nсвободен', lpos='right')

    d.flow('si', 'r', 'i1', 'l')
    d.flow('i1', 'r', 'im', 'l')
    d.flow('im', 'r', 'ig', 'l')
    d.flow('ig', 'r', 'i3', 'l', label='Да', lx=650, ly=d.nodes['ig'][5] - 12)
    d.flow('i3', 'r', 'ie', 'l')
    d.flow('ig', 'b', 'ig2', 't', label='Нет', lx=607, ly=d.nodes['ig'][5] + 46)
    d.flow('ig2', 'r', 'i4', 'l', via=[(655, d.nodes['ig2'][5]), (655, d.nodes['i4'][5])], label='Запуск', lx=660, ly=d.nodes['i4'][5] - 10)
    d.flow('ig2', 'b', 'i5', 'l', label='Очередь', lx=638, ly=d.nodes['i5'][5] - 10)
    d.flow('i4', 'r', 'i3', 'b', off_b=-25)
    d.flow('i5', 'r', 'ic', 'l')
    d.flow('ic', 't', 'i3', 'b', via=[(970, d.nodes['i3'][1] + 92), (1130, d.nodes['i3'][1] + 92)], off_b=25)

    # 3 граничных события на нижней кромке подпроцесса (y = ly + sp_yoff + sp_h)
    by = d.lane_y['sys'][0] + sp_yoff + sp_h
    hy = by + 95
    for cx, kind, ev_lbl, task_lbl, end_lbl in [
        (250, 'b_cond', 'Сбой контейнера\nили узла', 'Автоматически\nперезапустить', 'Восстановлен'),
        (670, 'b_timer', 'Нет игроков\nдольше T_idle', 'Остановить\n(до нуля)', 'Ресурсы\nосвобождены'),
        (1080, 'bi_msg', 'Снятие игры\nс публикации', 'Остановить все\nэкземпляры', 'Серверы\nостановлены'),
    ]:
        eid = f'b_{cx}'
        tid = f'h_{cx}'
        end_id = f'e_{cx}'
        d.event(eid, 'sys', cx, 0, kind, '', abs_y=by)
        d.text(cx + 25, by + 22, ev_lbl, size=14, anchor='start')
        d.task(tid, 'sys', cx, (hy - d.lane_y['sys'][0]) / d.lane_y['sys'][1], task_lbl, 'service', w=155, h=62)
        d.event(end_id, 'sys', cx + 165, (hy - d.lane_y['sys'][0]) / d.lane_y['sys'][1], 'end', end_lbl)
        d.flow(eid, 'b', tid, 't')
        d.flow(tid, 'r', end_id, 'l')

    d.save('to-be-servers')


if __name__ == '__main__':
    build_as_is_publication()
    build_as_is_servers()
    build_to_be_publication()
    build_to_be_servers()
