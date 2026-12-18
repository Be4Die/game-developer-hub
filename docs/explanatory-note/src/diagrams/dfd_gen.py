"""Генератор DFD-диаграмм (уровень 0 и уровень 1) в нотации Гейна — Сарсона (SVG -> PNG).

Нотация Гейна — Сарсона:
  - Внешняя сущность: прямоугольник с двойной левой и верхней границей (тенью).
  - Процесс: скруглённый прямоугольник с горизонтальной линией под номером процесса.
  - Хранилище данных: открытый справа прямоугольник с вертикальной линией для кода (D1..D6).
  - Потоки данных: направленные стрелки с короткими подписями.
"""
import pathlib
import subprocess
from xml.sax.saxutils import escape

OUT = pathlib.Path(__file__).resolve().parent
FONT = 'Times New Roman'


class Svg:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.els = []

    def add(self, s):
        self.els.append(s)

    def text_lines(self, x, y, lines, size=18, bold=False, anchor='middle', lh=1.22):
        w_attr = ' font-weight="bold"' if bold else ''
        n = len(lines)
        start_y = y - (n - 1) * size * lh / 2 + size * 0.34
        for i, line in enumerate(lines):
            yy = start_y + i * size * lh
            self.add(
                f'<text x="{x:.1f}" y="{yy:.1f}" font-family="{FONT}" font-size="{size}"'
                f'{w_attr} text-anchor="{anchor}" fill="#000000">{escape(line)}</text>'
            )

    def ext(self, x, y, w, h, lines, num, size=19):
        """Внешняя сущность по методичке (рис. 3–4): прямоугольник с номером в левом верхнем углу."""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#FFFFFF" stroke="#000000" stroke-width="1.8"/>')
        self.text_lines(x + 8, y + 15, [str(num)], size=15, bold=True, anchor='start')
        self.text_lines(x + w / 2, y + h / 2 + 5, lines, size=size, bold=True)

    def proc(self, x, y, w, h, num, lines, size=19):
        """Процесс по методичке (рис. 3–4): скруглённый прямоугольник, в углах «0р.» и номер."""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" ry="18" fill="#FFFFFF" stroke="#000000" stroke-width="2"/>')
        self.text_lines(x + 12, y + 18, ['0р.'], size=15, bold=True, anchor='start')
        self.text_lines(x + w - 12, y + 18, [str(num)], size=15, bold=True, anchor='end')
        self.text_lines(x + w / 2, y + h / 2 + 6, lines, size=size, bold=True)

    def store(self, x, y, w, h, code, lines, size=16, code_w=46):
        """Хранилище данных (Гейн — Сарсон): открытый справа прямоугольник с ячейкой кода."""
        self.add(
            f'<path d="M {x + w},{y} L {x},{y} L {x},{y + h} L {x + w},{y + h}" '
            f'fill="#FFFFFF" stroke="#000000" stroke-width="1.8"/>'
        )
        self.add(f'<line x1="{x + code_w}" y1="{y}" x2="{x + code_w}" y2="{y + h}" stroke="#000000" stroke-width="1.5"/>')
        self.text_lines(x + code_w / 2, y + h / 2, [code], size=size, bold=True)
        self.text_lines(x + code_w + 10, y + h / 2, lines, size=size, anchor='start')

    def arrow(self, pts, label=None, lx=None, ly=None, size=17, anchor='middle', bidir=False):
        d = ' '.join(('M' if i == 0 else 'L') + f' {px:.1f},{py:.1f}' for i, (px, py) in enumerate(pts))
        m_start = ' marker-start="url(#arrow-start)"' if bidir else ''
        self.add(f'<path d="{d}" fill="none" stroke="#000000" stroke-width="1.6"{m_start} marker-end="url(#arrow-end)"/>')
        if label:
            lines = label if isinstance(label, list) else [label]
            # белая подложка только если метка прямо на линии, иначе чистый текст
            self.text_lines(lx, ly, lines, size=size, anchor=anchor)

    def save(self, name):
        svg_path = OUT / f'{name}.svg'
        png_path = OUT / f'{name}.png'
        body = '\n  '.join(self.els)
        content = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">
  <defs>
    <marker id="arrow-end" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" orient="auto">
      <path d="M 0 1 L 10 5 L 0 9 z" fill="#000000"/>
    </marker>
    <marker id="arrow-start" viewBox="0 0 10 10" refX="1" refY="5" markerWidth="8" markerHeight="8" orient="auto">
      <path d="M 10 1 L 0 5 L 10 9 z" fill="#000000"/>
    </marker>
  </defs>
  <rect width="{self.w}" height="{self.h}" fill="#FFFFFF"/>
  {body}
</svg>
'''
        svg_path.write_text(content, encoding='utf-8')
        subprocess.run(['rsvg-convert', '-d', '220', '-p', '220', '-o', str(png_path), str(svg_path)], check=True)
        print(f'ok: {svg_path.name}, {png_path.name}')


def build_context():
    """Контекстная DFD (уровень 0) в нотации Гейна — Сарсона."""
    s = Svg(1120, 620)
    # Центр: процесс 0 (в углах 0р. и 0 по методичке)
    px, py, pw, ph = 420, 175, 280, 270
    s.proc(px, py, pw, ph, '0', ['Публикация', 'и сопровождение', 'веб-игр'], size=22)

    # Слева: 3 внешние сущности (номера 1–3 в левом верхнем углу)
    ew, eh = 190, 90
    s.ext(24, 55, ew, eh, ['Разработчик', 'игр'], 1, size=20)
    s.ext(24, 265, ew, eh, ['Модератор'], 2, size=20)
    s.ext(24, 475, ew, eh, ['Администратор'], 3, size=20)

    # Справа: 3 внешние сущности (номера 4–6 в левом верхнем углу)
    rx = 906
    s.ext(rx, 55, ew, eh, ['Игрок', '(клиент игры)'], 4, size=20)
    s.ext(rx, 265, ew, eh, ['Вычислительный', 'узел'], 5, size=20)
    s.ext(rx, 475, ew, eh, ['Смежные', 'системы'], 6, size=20)

    # Потоки слева <-> процесс 0
    # Разработчик
    s.arrow([(214, 84), (360, 84), (360, 215), (420, 215)],
            ['Сборки, карточка,', 'заявки, политика'], 288, 56, size=17)
    s.arrow([(420, 245), (332, 245), (332, 122), (214, 122)],
            ['Статусы, отчёты,', 'журналы'], 272, 160, size=17)

    # Модератор
    s.arrow([(214, 294), (420, 294)], 'Решения, квоты', 317, 278, size=17)
    s.arrow([(420, 326), (214, 326)], 'Заявки, аудит-снимки', 317, 348, size=17)

    # Администратор
    s.arrow([(214, 502), (332, 502), (332, 385), (420, 385)],
            ['Роли и', 'блокировки'], 272, 466, size=17)
    s.arrow([(420, 415), (360, 415), (360, 540), (214, 540)],
            ['Реестр пользователей'], 296, 564, size=17)

    # Потоки процесс 0 <-> справа
    # Игрок
    s.arrow([(906, 84), (760, 84), (760, 215), (700, 215)],
            ['Запрос сервера'], 832, 66, size=17)
    s.arrow([(700, 245), (788, 245), (788, 122), (906, 122)],
            ['Адрес сервера', 'или очередь'], 848, 160, size=17)

    # Вычислительный узел
    s.arrow([(700, 294), (906, 294)], 'Команды оркестрации', 803, 278, size=17)
    s.arrow([(906, 326), (700, 326)], 'Статусы, нагрузка', 803, 348, size=17)

    # Смежные системы
    s.arrow([(700, 385), (788, 385), (788, 502), (906, 502)],
            ['Письма,', 'товары'], 848, 466, size=17)
    s.arrow([(906, 540), (760, 540), (760, 415), (700, 415)],
            ['Показатели игр'], 828, 564, size=17)

    s.save('dfd-context')


def build_level1():
    """DFD первого уровня (приложение) в нотации Гейна — Сарсона (альбомная ориентация)."""
    s = Svg(1380, 880)

    # Внешние сущности (слева и справа, номера 1–4 в левом верхнем углу по методичке)
    s.ext(22, 160, 165, 80, ['Разработчик'], 1, size=18)
    s.ext(22, 430, 165, 80, ['Модератор'], 2, size=18)
    s.ext(1193, 240, 165, 80, ['Вычислительный', 'узел'], 3, size=17)
    s.ext(1193, 620, 165, 80, ['Игрок'], 4, size=18)

    # Процессы (2 колонки по 3 процесса, в углах 0р. и номер 1..6)
    pw, ph = 225, 115
    # Левая колонка: P1, P2, P3
    s.proc(290, 40, pw, ph, '1', ['Аутентификация', 'и доступ'], size=17)
    s.proc(290, 240, pw, ph, '2', ['Ведение проекта', 'и черновика'], size=17)
    s.proc(290, 460, pw, ph, '3', ['Модерация', 'заявок'], size=17)

    # Правая колонка: P4, P5, P6
    s.proc(860, 40, pw, ph, '4', ['Публикация', 'веб-игры'], size=17)
    s.proc(860, 240, pw, ph, '5', ['Оркестрация', 'серверов'], size=17)
    s.proc(860, 600, pw, ph, '6', ['Выдача адреса', 'и очередь'], size=17)

    # Хранилища данных (центр, открытый справа прямоугольник с номером 1..6 по методичке)
    sw, sh = 235, 58
    s.store(550, 55, sw, sh, '1', ['Пользователи', 'и сеансы'], size=15, code_w=36)
    s.store(550, 175, sw, sh, '2', ['Проекты, черновики', 'и версии'], size=15, code_w=36)
    s.store(550, 315, sw, sh, '5', ['Файлы и сборки', '(SeaweedFS)'], size=15, code_w=36)
    s.store(550, 488, sw, sh, '3', ['Заявки, переписка', 'и аудит-снимки'], size=15, code_w=36)
    s.store(550, 625, sw, sh, '4', ['Узлы, экземпляры', 'и политики'], size=15, code_w=36)
    s.store(550, 755, sw, sh, '6', ['Очереди и статусы', '(Valkey)'], size=15, code_w=36)

    # ── Потоки ──
    # Разработчик <-> P1
    s.arrow([(104, 160), (104, 80), (290, 80)], 'Учётные данные', 197, 65, size=15)
    s.arrow([(290, 115), (140, 115), (140, 160)], 'Токены', 218, 134, size=15)

    # Разработчик -> P2
    s.arrow([(187, 206), (242, 206), (242, 290), (290, 290)], ['Карточка,', 'веб-сборка'], 234, 286, size=15, anchor='end')

    # Разработчик -> P5 (серверная сборка и политика) по чистому коридору y=412
    s.arrow([(187, 228), (212, 228), (212, 412), (915, 412), (915, 355)], 'Серверная сборка, политика', 495, 400, size=15)

    # Модератор <-> P3
    s.arrow([(187, 462), (290, 462)], 'Решения', 238, 448, size=15)
    s.arrow([(290, 495), (187, 495)], 'Заявки', 238, 514, size=15)

    # P1 <-> D1
    s.arrow([(515, 84), (550, 84)], None, bidir=True)

    # P2 -> D2, D5, P3
    s.arrow([(515, 268), (532, 268), (532, 204), (550, 204)], None)
    s.arrow([(515, 315), (532, 315), (532, 344), (550, 344)], None)
    s.arrow([(402, 355), (402, 460)], 'Заявка', 412, 434, size=15, anchor='start')

    # P3 <-> D3
    s.arrow([(515, 517), (550, 517)], None, bidir=True)
    # P3 -> P4 (одобренная версия) и P3 -> P5 (квота)
    s.arrow([(515, 480), (532, 480), (532, 134), (860, 134)], 'Одобренная версия', 670, 122, size=15)
    s.arrow([(460, 575), (460, 592), (890, 592), (890, 355)], 'Квота платформы', 670, 580, size=15)

    # P4 -> D2, D5
    s.arrow([(860, 95), (812, 95), (812, 204), (785, 204)], None)
    s.arrow([(860, 115), (824, 115), (824, 344), (785, 344)], None)

    # P5 <-> D4, D6 (чистый коридор слева от P6, без пересечения блока P6)
    s.arrow([(860, 310), (828, 310), (828, 642), (785, 642)], None, bidir=True)
    s.arrow([(860, 330), (812, 330), (812, 770), (785, 770)], None, bidir=True)

    # P5 <-> Вычислительный узел
    s.arrow([(1085, 268), (1193, 268)], 'Команды', 1139, 254, size=15)
    s.arrow([(1193, 302), (1085, 302)], 'Статусы', 1139, 322, size=15)

    # Игрок <-> P6
    s.arrow([(1193, 645), (1085, 645)], 'Запрос', 1139, 631, size=15)
    s.arrow([(1085, 678), (1193, 678)], ['Адрес /', 'очередь'], 1139, 706, size=15)

    # P6 <-> D4, D6 и P6 -> P5
    s.arrow([(860, 666), (785, 666)], None)
    s.arrow([(860, 695), (842, 695), (842, 795), (785, 795)], None, bidir=True)
    s.arrow([(972, 600), (972, 355)], ['Холодный', 'запуск'], 982, 485, size=15, anchor='start')

    s.save('dfd-0')


if __name__ == '__main__':
    build_context()
    build_level1()
