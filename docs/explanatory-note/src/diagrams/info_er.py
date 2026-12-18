"""Генератор инфологической ER-модели (нотация Crow's Foot / «воронья лапка») на один альбомный лист А4.

Особенность: каждая связь ортогональна и строго привязана к Y-координате конкретного атрибута PK -> FK.
Запуск: python3 info_er.py -> пишет info.svg и info.png.
"""
import pathlib
import subprocess
from xml.sax.saxutils import escape

OUT = pathlib.Path(__file__).resolve().parent
FONT = 'Times New Roman'


class ErSvg:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.els = []
        self.ents = {}  # id -> dict(x, y, w, h, rows: {key: cy})

    def add(self, s):
        self.els.append(s)

    def entity(self, eid, x, y, w, title, pks, attrs):
        """pks: [(key, label)], attrs: [(key, label)]"""
        hdr_h = 28
        row_h = 20
        pad = 6
        pk_h = len(pks) * row_h + pad
        at_h = len(attrs) * row_h + pad
        h = hdr_h + pk_h + at_h
        rows = {}

        # Карточка сущности (стиль architecture-labs/er.png)
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="5" ry="5" fill="#F7F7F7" stroke="#000000" stroke-width="1.6"/>')
        self.add(f'<path d="M {x},{y + hdr_h} L {x + w},{y + hdr_h}" stroke="#000000" stroke-width="1.4"/>')
        self.add(f'<path d="M {x},{y + hdr_h + pk_h} L {x + w},{y + hdr_h + pk_h}" stroke="#000000" stroke-width="1.2"/>')
        self.add(
            f'<text x="{x + w / 2:.1f}" y="{y + hdr_h / 2 + 5:.1f}" font-family="{FONT}" font-size="14" '
            f'font-weight="bold" text-anchor="middle" fill="#000000">{escape(title)}</text>'
        )

        cy = y + hdr_h + pad / 2 + row_h / 2
        for key, lbl in pks:
            rows[key] = cy
            self.add(
                f'<text x="{x + 8:.1f}" y="{cy + 4.5:.1f}" font-family="{FONT}" font-size="12.5" '
                f'font-weight="bold" text-anchor="start" fill="#000000">• {escape(lbl)}</text>'
            )
            cy += row_h

        cy = y + hdr_h + pk_h + pad / 2 + row_h / 2
        for key, lbl in attrs:
            rows[key] = cy
            is_fk = '«FK»' in lbl
            prefix = '• ' if is_fk else '   '
            self.add(
                f'<text x="{x + 8:.1f}" y="{cy + 4.5:.1f}" font-family="{FONT}" font-size="12.5" '
                f'text-anchor="start" fill="#000000">{prefix}{escape(lbl)}</text>'
            )
            cy += row_h

        self.ents[eid] = dict(x=x, y=y, w=w, h=h, rows=rows)
        return y + h

    def _crows_foot(self, x, y, direction, card):
        """Рисует нотацию Crow's Foot в точке (x, y) у границы сущности.
        direction: +1 (линия уходит вправо), -1 (влево).
        card: '1' (||), '01' (o|), '0m' (o{), '1m' (|{).
        """
        d = direction
        # Базовая короткая ножка 18 px
        if card == '1':
            self.add(f'<line x1="{x + 6 * d}" y1="{y - 6}" x2="{x + 6 * d}" y2="{y + 6}" stroke="#000" stroke-width="1.4"/>')
            self.add(f'<line x1="{x + 11 * d}" y1="{y - 6}" x2="{x + 11 * d}" y2="{y + 6}" stroke="#000" stroke-width="1.4"/>')
        elif card == '01':
            self.add(f'<line x1="{x + 6 * d}" y1="{y - 6}" x2="{x + 6 * d}" y2="{y + 6}" stroke="#000" stroke-width="1.4"/>')
            self.add(f'<circle cx="{x + 13 * d}" cy="{y}" r="4" fill="#FFFFFF" stroke="#000" stroke-width="1.3"/>')
        elif card == '0m':
            self.add(f'<line x1="{x}" y1="{y - 6}" x2="{x + 10 * d}" y2="{y}" stroke="#000" stroke-width="1.4"/>')
            self.add(f'<line x1="{x}" y1="{y + 6}" x2="{x + 10 * d}" y2="{y}" stroke="#000" stroke-width="1.4"/>')
            self.add(f'<circle cx="{x + 15 * d}" cy="{y}" r="4" fill="#FFFFFF" stroke="#000" stroke-width="1.3"/>')
        elif card == '1m':
            self.add(f'<line x1="{x}" y1="{y - 6}" x2="{x + 10 * d}" y2="{y}" stroke="#000" stroke-width="1.4"/>')
            self.add(f'<line x1="{x}" y1="{y + 6}" x2="{x + 10 * d}" y2="{y}" stroke="#000" stroke-width="1.4"/>')
            self.add(f'<line x1="{x + 12 * d}" y1="{y - 6}" x2="{x + 12 * d}" y2="{y + 6}" stroke="#000" stroke-width="1.4"/>')

    def rel(self, e1, attr1, side1, card1, e2, attr2, side2, card2, via=None, label='', lx=None, ly=None):
        """Ортогональная связь строго от строки attr1 к строке attr2."""
        a = self.ents[e1]
        b = self.ents[e2]
        y1 = a['rows'][attr1]
        y2 = b['rows'][attr2]
        x1 = a['x'] + a['w'] if side1 == 'r' else a['x']
        x2 = b['x'] + b['w'] if side2 == 'r' else b['x']
        d1 = 1 if side1 == 'r' else -1
        d2 = 1 if side2 == 'r' else -1

        p0 = (x1, y1)
        p1 = (x2, y2)
        if via:
            pts = [p0, *via, p1]
        else:
            mx = (x1 + x2) / 2
            pts = [p0, (mx, y1), (mx, y2), p1] if abs(y1 - y2) > 1 else [p0, p1]

        d_str = ' '.join(('M' if i == 0 else 'L') + f' {px:.1f},{py:.1f}' for i, (px, py) in enumerate(pts))
        self.add(f'<path d="{d_str}" fill="none" stroke="#000000" stroke-width="1.3"/>')
        self._crows_foot(x1, y1, d1, card1)
        self._crows_foot(x2, y2, d2, card2)
        if label and lx is not None:
            tw = len(label) * 6.4 + 8
            self.add(f'<rect x="{lx - tw / 2:.1f}" y="{ly - 10:.1f}" width="{tw:.1f}" height="14" fill="#FFFFFF"/>')
            self.add(
                f'<text x="{lx:.1f}" y="{ly:.1f}" font-family="{FONT}" font-size="11.5" '
                f'font-style="italic" text-anchor="middle" fill="#000000">{escape(label)}</text>'
            )

    def save(self, name):
        svg_path = OUT / f'{name}.svg'
        png_path = OUT / f'{name}.png'
        body = '\n  '.join(self.els)
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">
  <rect width="{self.w}" height="{self.h}" fill="#FFFFFF"/>
  {body}
</svg>
'''
        svg_path.write_text(svg, encoding='utf-8')
        subprocess.run(['rsvg-convert', '-d', '220', '-p', '220', '-o', str(png_path), str(svg_path)], check=True)
        print(f'ok: {name}.svg, {name}.png ({self.w}x{self.h})')


def main():
    s = ErSvg(1560, 1080)

    # ── Колонка 1 (x=24, w=250): Учётные записи и командный доступ ──
    s.entity('S', 24, 55, 250, 'Сеанс',
             [('pk', 'Код сеанса «PK»')],
             [('fk_u', 'Код пользователя «FK»'), ('h', 'Хеш токена'), ('e', 'Срок действия'), ('r', 'Признак отзыва')])

    s.entity('U', 24, 240, 250, 'Пользователь',
             [('pk', 'Код пользователя «PK»')],
             [('em', 'Электронная почта'), ('nm', 'Отображаемое имя'), ('rl', 'Роль'), ('st', 'Статус')])

    s.entity('M', 24, 520, 250, 'Участник проекта',
             [('pk', 'Код участника «PK»')],
             [('fk_u', 'Код пользователя «FK»'), ('fk_p', 'Код проекта «FK»'), ('pr', 'Права доступа')])

    s.entity('I', 24, 700, 250, 'Приглашение',
             [('pk', 'Код приглашения «PK»')],
             [('fk_p', 'Код проекта «FK»'), ('fk_u', 'Код получателя «FK»'), ('pr', 'Права доступа'), ('st', 'Статус')])

    # ── Колонка 2 (x=400, w=265): Проекты и публикация ──
    s.entity('D', 400, 55, 265, 'Черновик',
             [('pk', 'Код черновика «PK»')],
             [('fk_p', 'Код проекта «FK»'), ('nm', 'Названия и SEO (RU/EN)'), ('md', 'Иконка, обложка, видео'), ('av', 'Активная версия')])

    s.entity('B', 400, 230, 265, 'Веб-сборка',
             [('pk', 'Код веб-сборки «PK»')],
             [('fk_p', 'Код проекта «FK»'), ('v', 'Версия'), ('pt', 'Путь к архиву'), ('sz', 'Размер')])

    s.entity('P', 400, 425, 265, 'Проект игры',
             [('pk', 'Код проекта «PK»')],
             [('fk_u', 'Код владельца «FK»'), ('st', 'Статус публикации'), ('on', 'Признак онлайн-игры'), ('rv', 'Признак проверки')])

    s.entity('R', 400, 650, 265, 'Опубликованная версия',
             [('pk', 'Код версии «PK»')],
             [('fk_p', 'Код проекта «FK»'), ('v', 'Версия и карточка'), ('ur', 'Адрес публикации'), ('ac', 'Признак актуальности')])

    s.entity('DP', 400, 845, 265, 'Развёртывание',
             [('pk', 'Код развёртывания «PK»')],
             [('fk_p', 'Код проекта «FK»'), ('en', 'Окружение'), ('v', 'Версия'), ('rs', 'Результат')])

    # ── Колонка 3 (x=820, w=275): Серверная инфраструктура и модерация ──
    s.entity('N', 820, 55, 275, 'Вычислительный узел',
             [('pk', 'Код узла «PK»')],
             [('fk_u', 'Код владельца «FK»'), ('ad', 'Адрес и статус'), ('rc', 'Ресурсы (ЦП, ОЗУ, диск)'), ('pl', 'Узел платформы')])

    s.entity('SB', 820, 240, 275, 'Серверная сборка',
             [('pk', 'Код серверной сборки «PK»')],
             [('fk_p', 'Код проекта «FK»'), ('v', 'Версия и образ'), ('pr', 'Протокол и порт'), ('mx', 'Предел игроков')])

    s.entity('PL', 820, 425, 275, 'Политика игры',
             [('pk', 'Код политики «PK»')],
             [('fk_p', 'Код проекта «FK»'), ('md', 'Режим масштабирования'), ('lm', 'Целевое / предел экз.'), ('ti', 'Тайм-аут простоя')])

    s.entity('G', 820, 605, 275, 'Квота платформы',
             [('pk', 'Код квоты «PK»')],
             [('fk_p', 'Код проекта «FK»'), ('mx', 'Предел экземпляров'), ('rc', 'Пределы ЦП и ОЗУ'), ('ac', 'Признак действия')])

    s.entity('Q', 820, 800, 275, 'Заявка на модерацию',
             [('pk', 'Код заявки «PK»')],
             [('fk_p', 'Код проекта «FK»'), ('fk_u', 'Код модератора «FK»'), ('tp', 'Тип и статус'), ('rs', 'Причина / ресурсы')])

    # ── Колонка 4 (x=1240, w=290): Зависимые сущности серверов и модерации ──
    s.entity('NS', 1240, 55, 290, 'Служба узла',
             [('pk', 'Код службы «PK»')],
             [('fk_n', 'Код узла «FK»'), ('tp', 'Тип (СУБД, кэш, S3)'), ('st', 'Статус'), ('bk', 'Резервирование')])

    s.entity('X', 1240, 250, 290, 'Экземпляр сервера',
             [('pk', 'Код экземпляра «PK»')],
             [('fk_n', 'Код узла «FK»'), ('fk_sb', 'Код серверной сборки «FK»'), ('nm', 'Имя и статус'), ('pt', 'Порт и ресурсы')])

    s.entity('SN', 1240, 620, 290, 'Аудит-снимок',
             [('pk', 'Код снимка «PK»')],
             [('fk_q', 'Код заявки «FK»'), ('st', 'Итоговый статус'), ('cp', 'Слепок карточки')])

    s.entity('MS', 1240, 770, 290, 'Сообщение',
             [('pk', 'Код сообщения «PK»')],
             [('fk_q', 'Код заявки «FK»'), ('rl', 'Роль отправителя'), ('tp', 'Тип и текст')])

    s.entity('AT', 1240, 920, 290, 'Вложение',
             [('pk', 'Код вложения «PK»')],
             [('fk_ms', 'Код сообщения «FK»'), ('fn', 'Имя и MIME-тип'), ('sz', 'Размер')])

    # ── Связи строго PK -> FK по выделенным чистым коридорам ──
    u_bus = 312   # шина Пользователя (между кол. 1 и 2)
    p_lbus = 352  # левая шина Проекта (между кол. 1 и 2)
    p_rbus = 735  # правая шина Проекта (между кол. 2 и 3)
    top_bus = 24  # верхняя шина Пользователь -> Узел
    bot_bus = 1040  # нижняя шина Пользователь -> Заявка (модератор)

    # 1. Пользователь -> Сеанс (1 : 0..*)
    s.rel('U', 'pk', 'r', '1', 'S', 'fk_u', 'r', '0m',
          via=[(u_bus, s.ents['U']['rows']['pk']), (u_bus, s.ents['S']['rows']['fk_u'])],
          label='открывает', lx=312, ly=190)

    # 2. Пользователь -> Проект игры (владеет, 1 : 0..*)
    s.rel('U', 'pk', 'r', '1', 'P', 'fk_u', 'l', '0m',
          via=[(u_bus, s.ents['U']['rows']['pk']), (u_bus, s.ents['P']['rows']['fk_u'])],
          label='владеет', lx=342, ly=494)

    # 3. Пользователь -> Участник проекта (участвует, 1 : 0..*)
    s.rel('U', 'pk', 'r', '1', 'M', 'fk_u', 'r', '0m',
          via=[(u_bus, s.ents['U']['rows']['pk']), (u_bus, s.ents['M']['rows']['fk_u'])],
          label='участвует', lx=312, ly=560)

    # 4. Пользователь -> Приглашение (получает, 1 : 0..*)
    s.rel('U', 'pk', 'r', '1', 'I', 'fk_u', 'r', '0m',
          via=[(u_bus, s.ents['U']['rows']['pk']), (u_bus, s.ents['I']['rows']['fk_u'])],
          label='получает', lx=312, ly=768)

    # 5. Пользователь -> Вычислительный узел (подключает, 1 : 0..*) по верхней шине
    s.rel('U', 'pk', 'r', '1', 'N', 'fk_u', 'l', '0m',
          via=[(u_bus, s.ents['U']['rows']['pk']), (u_bus, top_bus), (775, top_bus), (775, s.ents['N']['rows']['fk_u'])],
          label='подключает', lx=545, ly=18)

    # 6. Пользователь (модератор) -> Заявка на модерацию (рассматривает, 0..1 : 0..*) по нижней шине
    s.rel('U', 'pk', 'r', '01', 'Q', 'fk_u', 'l', '0m',
          via=[(u_bus, s.ents['U']['rows']['pk']), (u_bus, bot_bus), (775, bot_bus), (775, s.ents['Q']['rows']['fk_u'])],
          label='рассматривает', lx=545, ly=1032)

    # 7. Проект игры -> Черновик (1 : 1)
    s.rel('P', 'pk', 'l', '1', 'D', 'fk_p', 'l', '1',
          via=[(p_lbus, s.ents['P']['rows']['pk']), (p_lbus, s.ents['D']['rows']['fk_p'])],
          label='редактируется', lx=352, ly=150)

    # 8. Проект игры -> Веб-сборка (1 : 0..*)
    s.rel('P', 'pk', 'l', '1', 'B', 'fk_p', 'l', '0m',
          via=[(p_lbus, s.ents['P']['rows']['pk']), (p_lbus, s.ents['B']['rows']['fk_p'])],
          label='содержит', lx=352, ly=310)

    # 9. Проект игры -> Опубликованная версия (1 : 0..*)
    s.rel('P', 'pk', 'l', '1', 'R', 'fk_p', 'l', '0m',
          via=[(p_lbus, s.ents['P']['rows']['pk']), (p_lbus, s.ents['R']['rows']['fk_p'])],
          label='публикуется', lx=352, ly=680)

    # 10. Проект игры -> Развёртывание (1 : 0..*)
    s.rel('P', 'pk', 'l', '1', 'DP', 'fk_p', 'l', '0m',
          via=[(p_lbus, s.ents['P']['rows']['pk']), (p_lbus, s.ents['DP']['rows']['fk_p'])],
          label='развёртывается', lx=352, ly=870)

    # 11. Проект игры -> Участник проекта (1 : 0..*)
    s.rel('P', 'pk', 'l', '1', 'M', 'fk_p', 'r', '0m',
          via=[(p_lbus, s.ents['P']['rows']['pk']), (p_lbus, s.ents['M']['rows']['fk_p'])])

    # 12. Проект игры -> Приглашение (1 : 0..*)
    s.rel('P', 'pk', 'l', '1', 'I', 'fk_p', 'r', '0m',
          via=[(p_lbus, s.ents['P']['rows']['pk']), (p_lbus, s.ents['I']['rows']['fk_p'])])

    # 13–16. Проект игры -> Серверная сборка, Политика игры, Квота платформы, Заявка на модерацию
    s.rel('P', 'pk', 'r', '1', 'SB', 'fk_p', 'l', '0m',
          via=[(p_rbus, s.ents['P']['rows']['pk']), (p_rbus, s.ents['SB']['rows']['fk_p'])],
          label='имеет', lx=778, ly=294)

    s.rel('P', 'pk', 'r', '1', 'PL', 'fk_p', 'l', '01',
          via=[(p_rbus, s.ents['P']['rows']['pk']), (p_rbus, s.ents['PL']['rows']['fk_p'])],
          label='управляется', lx=776, ly=474)

    s.rel('P', 'pk', 'r', '1', 'G', 'fk_p', 'l', '01',
          via=[(p_rbus, s.ents['P']['rows']['pk']), (p_rbus, s.ents['G']['rows']['fk_p'])],
          label='получает', lx=776, ly=654)

    s.rel('P', 'pk', 'r', '1', 'Q', 'fk_p', 'l', '0m',
          via=[(p_rbus, s.ents['P']['rows']['pk']), (p_rbus, s.ents['Q']['rows']['fk_p'])],
          label='подаётся', lx=776, ly=848)

    # 17–21. Связи колонки 3 -> колонки 4 (короткие прямые!)
    s.rel('N', 'pk', 'r', '1', 'NS', 'fk_n', 'l', '0m',
          via=[(1165, s.ents['N']['rows']['pk']), (1165, s.ents['NS']['rows']['fk_n'])],
          label='предоставляет', lx=1165, ly=86)

    s.rel('N', 'pk', 'r', '1', 'X', 'fk_n', 'l', '0m',
          via=[(1150, s.ents['N']['rows']['pk']), (1150, s.ents['X']['rows']['fk_n'])],
          label='размещает', lx=1195, ly=302)

    s.rel('SB', 'pk', 'r', '1', 'X', 'fk_sb', 'l', '0m',
          via=[(1178, s.ents['SB']['rows']['pk']), (1178, s.ents['X']['rows']['fk_sb'])],
          label='запускается', lx=1178, ly=348)

    s.rel('Q', 'pk', 'r', '1', 'SN', 'fk_q', 'l', '01',
          via=[(1165, s.ents['Q']['rows']['pk']), (1165, s.ents['SN']['rows']['fk_q'])],
          label='фиксируется', lx=1165, ly=668)

    s.rel('Q', 'pk', 'r', '01', 'MS', 'fk_q', 'l', '0m',
          via=[(1165, s.ents['Q']['rows']['pk']), (1165, s.ents['MS']['rows']['fk_q'])],
          label='обсуждается', lx=1155, ly=816)

    # Сообщение -> Вложение
    s.rel('MS', 'pk', 'l', '01', 'AT', 'fk_ms', 'l', '0m',
          via=[(1205, s.ents['MS']['rows']['pk']), (1205, s.ents['AT']['rows']['fk_ms'])],
          label='содержит', lx=1195, ly=960)

    s.save('info')


if __name__ == '__main__':
    main()
