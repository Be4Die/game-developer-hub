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
        self.text_lines(x + 8, y + 15, [str(num)], size=17, bold=True, anchor='start')
        self.text_lines(x + w / 2, y + h / 2 + 5, lines, size=size, bold=True)

    def proc(self, x, y, w, h, num, lines, size=19):
        """Процесс по методичке (рис. 3–4): скруглённый прямоугольник, в углах «0р.» и номер."""
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="18" ry="18" fill="#FFFFFF" stroke="#000000" stroke-width="2"/>')
        self.text_lines(x + 12, y + 18, ['0р.'], size=17, bold=True, anchor='start')
        self.text_lines(x + w - 12, y + 18, [str(num)], size=17, bold=True, anchor='end')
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
    """Первый уровень. Повтор номера означает тот же внешний объект или накопитель."""
    s = Svg(900, 1100)
    # Повторные изображения 1 и 6 сокращают длину линий.
    def ext(n, y, *name):
        s.ext(5, y - 36, 184, 72, list(name), n, size=19)
    def proc(n, y, *name):
        s.proc(343, y - 45, 205, 90, n, list(name), size=20)
    def store(n, y, *name):
        s.store(696, y - 31, 200, 62, n, list(name), size=18, code_w=29)
    def pair(y, toward, back):
        s.arrow([(189, y - 13), (343, y - 13)], toward, 266, y - 27, size=18)
        s.arrow([(343, y + 13), (189, y + 13)], back, 266, y + 28, size=18)
    def data(y, label):
        s.arrow([(548, y), (696, y)], label, 622, y - 15, size=18, bidir=True)

    ext(3, 43, 'Администратор')
    ext(1, 142, 'Разработчик')
    proc('1', 93, 'Аутентификация', 'и доступ')
    store('1', 93, 'Пользователи', 'и сеансы')
    s.arrow([(189, 30), (315, 30), (315, 63), (343, 63)], 'Роли, запреты', 253, 15, size=18)
    s.arrow([(343, 82), (285, 82), (285, 58), (189, 58)], 'Реестр', 235, 74, size=18)
    s.arrow([(189, 130), (315, 130), (315, 104), (343, 104)], 'Данные входа', 244, 110, size=17)
    s.arrow([(343, 127), (300, 127), (300, 157), (189, 157)], 'Токены', 242, 173, size=18)
    data(93, 'Учётные данные')
    s.ext(696, 168, 193, 72, ['Смежные', 'системы'], 6)
    s.arrow([(523, 138), (523, 182), (696, 182)], 'Письма', 610, 166, size=18)
    s.arrow([(696, 218), (600, 218), (600, 246), (548, 246)], 'Показатели', 643, 204, size=18)
    s.arrow([(548, 270), (661, 270), (661, 230), (696, 230)], 'Товары', 606, 256, size=18)
    ext(1, 275, 'Разработчик')
    proc('2', 275, 'Ведение проекта', 'и черновика')
    pair(275, 'Сборка, заявка', 'Отчёт, статус')
    store('2', 304, 'Проекты', 'и версии')
    data(304, 'Карточка')
    store('5', 395, 'Файлы', 'и сборки')
    s.arrow([(522, 320), (522, 395), (696, 395)], 'Архив', 605, 378, size=18)
    s.arrow([(412, 320), (412, 438)], 'Заявка', 397, 371, size=18, anchor='end')
    ext(2, 483, 'Модератор')
    proc('3', 483, 'Модерация', 'заявок')
    pair(483, 'Решение, квота', 'Заявка, снимок')
    store('3', 483, 'Заявки и аудит')
    data(483, 'Решение')
    proc('4', 637, 'Публикация', 'веб-игры')
    s.arrow([(445, 528), (445, 592)], 'Одобрение', 455, 560, size=18, anchor='start')
    store('2', 605, 'Проекты', 'и версии')
    store('5', 684, 'Файлы', 'и сборки')
    data(605, 'Релиз')
    s.arrow([(548, 660), (616, 660), (616, 684), (696, 684)], 'Файлы', 578, 645, size=18, bidir=True)
    s.arrow([(365, 528), (365, 548), (246, 548), (246, 754), (409, 754), (409, 780)], 'Квота', 230, 635, size=18, anchor='end')
    proc('5', 825, 'Оркестрация', 'серверов')
    ext(5, 825, 'Вычислительный', 'узел')
    pair(825, 'Статус узла', 'Команды')
    store('4', 814, 'Узлы, политики', 'и экземпляры')
    data(814, 'Состояние')
    s.ext(696, 862, 190, 65, ['Разработчик'], 1, size=18)
    s.arrow([(696, 879), (608, 879), (608, 854), (548, 854)], 'Сборка, политика', 618, 901, size=17)
    s.arrow([(548, 840), (688, 840), (688, 856), (765, 856), (765, 862)], 'Журнал', 650, 858, size=16)
    ext(4, 1018, 'Игрок')
    proc('6', 1018, 'Выдача адреса', 'и очередь')
    pair(1018, 'Запрос сервера', 'Адрес, очередь')
    s.arrow([(446, 973), (446, 870)], 'Холодный запуск', 432, 923, size=18, anchor='end')
    store('4', 968, 'Узлы, политики', 'и экземпляры')
    store('6', 1060, 'Очереди', 'и статусы')
    s.arrow([(696, 968), (615, 968), (615, 993), (548, 993)], 'Адрес', 654, 952, size=18)
    s.arrow([(548, 1040), (615, 1040), (615, 1060), (696, 1060)], 'Бронь', 590, 1024, size=18, bidir=True)
    s.save('dfd-0')


if __name__ == '__main__':
    build_context()
    build_level1()
