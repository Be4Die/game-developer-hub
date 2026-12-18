"""Чистая двухъярусная UML-диаграмма состояний экземпляра игрового сервера (SVG -> PNG)."""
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

    def text(self, x, y, lines, size=18, bold=False, anchor='middle', lh=1.18):
        if isinstance(lines, str):
            lines = [lines]
        w_attr = ' font-weight="bold"' if bold else ''
        n = len(lines)
        start_y = y - (n - 1) * size * lh / 2 + size * 0.34
        for i, line in enumerate(lines):
            yy = start_y + i * size * lh
            self.add(
                f'<text x="{x:.1f}" y="{yy:.1f}" font-family="{FONT}" font-size="{size}"'
                f'{w_attr} text-anchor="{anchor}" fill="#000000">{escape(line)}</text>'
            )

    def state(self, x, y, w, h, name, size=21):
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="14" ry="14" fill="#FFFFFF" stroke="#000000" stroke-width="2"/>')
        self.text(x + w / 2, y + h / 2, name, size=size, bold=True)

    def start(self, cx, cy, r=13):
        self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#000000"/>')

    def end(self, cx, cy, r=15):
        self.add(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#FFFFFF" stroke="#000000" stroke-width="2"/>')
        self.add(f'<circle cx="{cx}" cy="{cy}" r="{r - 5}" fill="#000000"/>')

    def arrow(self, pts, label=None, lx=None, ly=None, size=17, anchor='middle'):
        d = ' '.join(('M' if i == 0 else 'L') + f' {px:.1f},{py:.1f}' for i, (px, py) in enumerate(pts))
        self.add(f'<path d="{d}" fill="none" stroke="#000000" stroke-width="1.6" marker-end="url(#arr)"/>')
        if label:
            self.text(lx, ly, label, size=size, anchor=anchor)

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
        print(f'ok: {svg_path.name}, {png_path.name}')


def main():
    s = Svg(1340, 465)

    # Верхний ярус: основной жизненный цикл
    s.start(44, 175)
    s.state(155, 140, 175, 70, 'Запускается')
    s.state(455, 140, 165, 70, 'Работает')
    s.state(735, 140, 210, 70, 'Останавливается')
    s.state(1045, 140, 165, 70, 'Остановлен')
    s.end(1300, 175)

    # Нижний ярус: обработка сбоя
    s.state(605, 345, 165, 70, 'Сбой')

    # ── Прямые переходы верхнего яруса ──
    s.arrow([(57, 175), (155, 175)], 'запуск', 105, 160)
    s.arrow([(330, 175), (455, 175)], ['контейнер', 'запущен'], 392, 152)
    s.arrow([(620, 175), (735, 175)], 'остановить', 677, 160)
    s.arrow([(945, 175), (1045, 175)], 'остановлен', 995, 160)
    s.arrow([(1210, 175), (1285, 175)], 'удалить', 1247, 160)

    # Петля перезапуска над «Работает» (слева-сверху, чтобы не мешать верхним дугам)
    s.arrow([(485, 140), (485, 96), (535, 96), (535, 140)], 'перезапустить', 475, 80)

    # Возврат «Остановлен» -> «Работает» (средний верхний коридор y=74)
    s.arrow([(1127, 140), (1127, 74), (585, 74), (585, 140)], 'возобновить', 855, 58)

    # Удаление из «Работает» -> конец (верхний коридор y=28)
    s.arrow([(555, 140), (555, 28), (1300, 28), (1300, 160)], 'удалить', 930, 16)

    # ── Переходы в «Сбой» и восстановление (нижний ярус) ──
    # Запускается -> Сбой (слева)
    s.arrow([(242, 210), (242, 380), (605, 380)], 'ошибка запуска', 420, 365)

    # Работает -> Сбой (сбой или узел недоступен)
    s.arrow([(565, 210), (565, 295), (635, 295), (635, 345)], ['сбой / узел', 'недоступен'], 612, 260)

    # Сбой -> Работает (автоматический перезапуск, левее стрелки вниз)
    s.arrow([(605, 355), (495, 355), (495, 210)], ['автоматический', 'перезапуск'], 485, 290, anchor='end')

    # Останавливается -> Сбой (справа-вниз)
    s.arrow([(840, 210), (840, 295), (735, 295), (735, 345)], ['ошибка', 'остановки'], 850, 255, anchor='start')

    # Сбой -> Остановлен (остановить)
    s.arrow([(770, 365), (1127, 365), (1127, 210)], 'остановить', 955, 350)

    # Сбой -> конец (удалить)
    s.arrow([(770, 398), (1300, 398), (1300, 190)], 'удалить', 1050, 420)

    s.save('instance-state')


if __name__ == '__main__':
    main()
