#!/usr/bin/env python3
"""Перевод нумерованных формул статьи в объекты Microsoft Equation 3.0 (требование Приложения 2 приказа № 653-Т).

LibreOffice при сохранении в формат Word 97 (.doc) записывает свои формулы как объекты Equation.3.
Вход — .docx, собранный build_article_conf.js с OMML=1; выход — .doc.
Запуск: OMML=1 NODE_PATH=../../presentation/src/node_modules node build_article_conf.js /tmp/omml.docx &&
        python3 make_equation3.py /tmp/omml.docx ../Наследсков_Морозов.doc [оттиск.pdf]   (нужны LibreOffice и модуль uno)
"""
import os
import shutil
import subprocess
import sys
import tempfile
import time

import uno
from com.sun.star.beans import PropertyValue

FONT = 'Times New Roman'
PORT = 2002

# Формулы в записи LibreOffice Math: латинские буквы — курсив, греческие, цифры и слова — прямые.
# Знаки и скобки заданы текстом (в кавычках), чтобы они рисовались шрифтом Times New Roman, а не OpenSymbol,
# которого нет в Windows: иначе в Word изображение формулы может потерять знаки.
FORMULAS = {
    'pi': '"π = (" m ", " n "*, " N ", " c ", " b ", " T_"idle" ", " r "),"',
    'F': 'F "(" t ") = 1, если " p_i "(" t ") < " c " хотя бы для одного " i " из " A "(" t "), иначе 0."',
    'off': 'T_"off" " ≤ " t_"off" " < " T_"off" " + Δ,"',
    'idle': 'T_"idle" " ≤ " t_"idle" " < " T_"idle" " + 2Δ."',
}


def pick(imported):
    """Определить, какая это формула, по тексту, полученному при чтении .docx."""
    if 'π' in imported:
        return 'pi'
    if imported.startswith('F'):
        return 'F'
    return 'off' if 'off' in imported else 'idle'


def prop(name, value):
    p = PropertyValue()
    p.Name, p.Value = name, value
    return p


def main(src, dst, pdf=None):
    work = tempfile.mkdtemp(prefix='equation3_')
    profile = os.path.join(work, 'profile')
    # Работаем с копией: файл блокировки LibreOffice не должен мешать повторному запуску
    copy = os.path.join(work, 'in.docx')
    shutil.copy(src, copy)
    src = copy
    office = subprocess.Popen([
        'soffice', f'-env:UserInstallation=file://{profile}', '--headless', '--norestore',
        f'--accept=socket,host=localhost,port={PORT};urp;',
    ])
    local = uno.getComponentContext()
    resolver = local.ServiceManager.createInstanceWithContext('com.sun.star.bridge.UnoUrlResolver', local)
    ctx = None
    for _ in range(120):
        try:
            ctx = resolver.resolve(f'uno:socket,host=localhost,port={PORT};urp;StarOffice.ComponentContext')
            break
        except Exception:
            time.sleep(0.5)
    if ctx is None:
        office.kill()
        sys.exit('не удалось подключиться к LibreOffice')
    desktop = ctx.ServiceManager.createInstanceWithContext('com.sun.star.frame.Desktop', ctx)
    try:
        doc = desktop.loadComponentFromURL(uno.systemPathToFileUrl(src), '_blank', 0, (prop('Hidden', True),))
        objects = doc.getEmbeddedObjects()
        done = []
        for name in objects.getElementNames():
            shape = objects.getByName(name)
            model = shape.getEmbeddedObject()
            if not hasattr(model, 'Formula'):
                continue
            key = pick(model.Formula)
            # Кегли по Приложению 2: основной — 14, индекс — 11 (79 % от основного)
            model.BaseFontHeight = 14
            model.RelativeFontHeightIndices = 79
            for kind in ('Variables', 'Functions', 'Numbers', 'Text'):
                setattr(model, f'FontName{kind}', FONT)
                setattr(model, f'Font{kind}IsBold', False)
                setattr(model, f'Font{kind}IsItalic', kind == 'Variables')
            model.Formula = FORMULAS[key]
            # Подогнать рамку объекта под новый размер формулы
            area = shape.ExtendedControlOverEmbeddedObject.getVisualAreaSize(1)
            size = shape.getSize()
            size.Width, size.Height = area.Width, area.Height
            shape.setSize(size)
            done.append(key)
        if sorted(done) != sorted(FORMULAS):
            sys.exit(f'ожидались формулы {sorted(FORMULAS)}, найдены {sorted(done)}')
        doc.storeToURL(uno.systemPathToFileUrl(dst), (prop('FilterName', 'MS Word 97'),))
        if pdf:  # контрольный оттиск для проверки вёрстки
            doc.storeToURL(uno.systemPathToFileUrl(pdf), (prop('FilterName', 'writer_pdf_Export'),))
        doc.close(True)
    finally:
        try:
            desktop.terminate()
        except Exception:
            pass
        try:
            office.wait(timeout=30)
        except subprocess.TimeoutExpired:
            office.kill()
        shutil.rmtree(work, ignore_errors=True)


if __name__ == '__main__':
    main(*[os.path.abspath(a) for a in sys.argv[1:4]])
