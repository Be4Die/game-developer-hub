from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

src = Path(__file__).resolve().parent
docs = src.parents[1]
g = docs/'explanatory-note/src/diagrams'
with ZipFile(src.parent/'Схемы_и_проверки_КП.zip', 'w', compression=ZIP_DEFLATED) as z:
    for f in sorted((src/'diagrams').iterdir()):
        if f.suffix in ('.puml','.iuml','.svg') and f.stem not in {'physical','physical-detail'}:
            z.write(f,'diagrams/'+f.name)
    for f in [g/'print/landscape-as-is.svg',g/'org.svg',g/'dfd-context.svg',g/'dfd-0.svg',docs/'c4/context.svg']:
        z.write(f,'diagrams/'+f.name)
    for f in sorted(g.glob('wf-*.png')):
        z.write(f,'prototypes/'+f.name)
    z.writestr('prototypes/wf_gen.cjs',(g/'wf_gen.cjs').read_text().replace('/home/michael/Projects/game-developer-hub/src/frontend/node_modules/playwright-core','playwright-core'))
    contracts = docs.parent/'src/protos'
    for f in sorted(contracts.rglob('*.proto')):
        z.write(f,'src/protos/'+f.relative_to(contracts).as_posix())
    for f in ['check.sh','workflow_test.go','results.txt']:
        z.write(src/'checks'/f,'checks/'+f)
    z.writestr('README.txt','''М. В. Наследсков, ДИПРБ-41
Автоматизированная система управления процессом публикации и сопровождения веб-игр

В каталоге diagrams находятся редактируемые схемы. Файлы SVG открываются в векторном редакторе. Для PlantUML рядом с исходниками нужен style.iuml.

Рисунки основной части
1.1 org, 1.2 ontology-map, 1.3 state, 1.4 landscape-as-is, 1.5 context, 1.6 use.

Приложения
П1.1 — info.svg.
П2.1 и П2.2 — bpmn-as-is-publication и bpmn-as-is-servers.
П3.1 и П3.2 — bpmn-to-be-publication и bpmn-to-be-servers.
В приложении 4 приведено техническое задание.
П5.1–П5.4 — use-dev, use-mod, use-admin, use-player. П5.5 — sequence.
П6.1 и П6.2 — dfd-context и dfd-0.
П7.1 — deployment.
П8.1 — logical.svg. Характеристики сущностей приведены в таблицах П8.1–П8.4.
Таблицы П9.1–П9.8 составлены по описаниям сообщений в src/protos.
П10.1–П10.8 — эскизы интерфейсов в каталоге prototypes.
П10.9–П10.11 — flow-dev, flow-mod, flow-admin. П10.12 — screens.svg.

Для слайда 20 используются state.puml и state-project.puml.
Укрупнённый фрагмент логической модели выпуска версии находится в logical-detail.svg.
В src/protos собраны описания программных интерфейсов к подразделу 1.3.7. Пути HTTP заданы аннотациями google.api.http. Обработчики потоковой загрузки описаны в src/gateway/uploads.go основного репозитория.

Каталог checks содержит модульные проверки переходов заявки и протокол выполнения. Для повторного запуска нужны Go, Bash, Python 3 и локальная копия game-developer-hub версии 892508c с зависимостями модуля moderation.

bash checks/check.sh /путь/к/game-developer-hub/src/moderation

Тест запускается с помощью go test -overlay. Файл проверки добавляется только на время сборки теста.
''')
