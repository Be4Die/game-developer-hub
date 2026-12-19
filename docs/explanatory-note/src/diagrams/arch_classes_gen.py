#!/usr/bin/env python3
"""Генератор чистых ортогональных SVG-диаграмм:
1) docs/c4/components-orchestrator.{svg,png} (вертикальный A4)
2) docs/classes/orchestrator-services.{svg,png} (без паутины, шинная разводка)
3) docs/classes/moderation.{svg,png} (плотная 3-колоночная сетка)
"""
import subprocess
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path('/home/michael/Projects/game-developer-hub/docs')


class Svg:
    def __init__(self, w, h):
        self.w = w
        self.h = h
        self.els = []

    def add(self, s):
        self.els.append(s)

    def group(self, x, y, w, h, title, fill='#fafafa', dashed='7 5', title_size=17):
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="8" ry="8" '
            f'fill="{fill}" stroke="#333" stroke-width="1.5" stroke-dasharray="{dashed}"/>'
        )
        self.add(
            f'<text x="{x + 14}" y="{y + 23}" font-size="{title_size}" '
            f'font-weight="bold" fill="#111">{escape(title)}</text>'
        )

    def box(self, x, y, w, h, title, tech=None, desc=None, fill='#ffffff', title_size=16, desc_size=13.5):
        self.add(
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="6" ry="6" '
            f'fill="{fill}" stroke="#111" stroke-width="1.7"/>'
        )
        cx = x + w / 2
        lines = [(title, title_size, 'bold', '#000')]
        if tech:
            lines.append((tech, desc_size, 'italic', '#333'))
        if desc:
            for d in (desc if isinstance(desc, list) else [desc]):
                lines.append((d, desc_size, 'normal', '#222'))
        total_h = sum(sz + 4 for _, sz, _, _ in lines) - 4
        cy = y + (h - total_h) / 2 + lines[0][1] * 0.82
        for text, sz, weight, color in lines:
            st = ' font-style="italic"' if weight == 'italic' else f' font-weight="{weight}"'
            self.add(
                f'<text x="{cx}" y="{cy:.1f}" text-anchor="middle" '
                f'font-size="{sz}"{st} fill="{color}">{escape(text)}</text>'
            )
            cy += sz + 4

    def uml_class(self, x, y, w, title, stereotype=None, attrs=None, methods=None, fill='#ffffff', head_fill='#f2f2f2', font_size=13.5):
        attrs = attrs or []
        methods = methods or []
        lh = font_size + 4.5
        pad = 9
        head_h = (22 if stereotype else 0) + 26
        attrs_h = (len(attrs) * lh + 10) if attrs else 0
        meth_h = (len(methods) * lh + 10) if methods else 0
        total_h = head_h + attrs_h + meth_h
        if attrs_h == 0 and meth_h == 0:
            total_h = head_h + 6

        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{total_h:.1f}" rx="4" ry="4" fill="{fill}" stroke="#111" stroke-width="1.6"/>')
        self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{head_h}" rx="4" ry="4" fill="{head_fill}" stroke="#111" stroke-width="1.6"/>')
        cx = x + w / 2
        if stereotype:
            self.add(f'<text x="{cx}" y="{y + 17}" text-anchor="middle" font-size="{font_size - 1}" font-style="italic" fill="#333">{escape(stereotype)}</text>')
            self.add(f'<text x="{cx}" y="{y + 38}" text-anchor="middle" font-size="{font_size + 1.5}" font-weight="bold" fill="#000">{escape(title)}</text>')
        else:
            self.add(f'<text x="{cx}" y="{y + 19}" text-anchor="middle" font-size="{font_size + 1.5}" font-weight="bold" fill="#000">{escape(title)}</text>')

        cur_y = y + head_h
        if attrs:
            self.add(f'<line x1="{x}" y1="{cur_y}" x2="{x + w}" y2="{cur_y}" stroke="#111" stroke-width="1.3"/>')
            ty = cur_y + 16
            for a in attrs:
                self.add(f'<text x="{x + pad}" y="{ty:.1f}" font-size="{font_size}" fill="#111">{escape(a)}</text>')
                ty += lh
            cur_y += attrs_h
        if methods:
            self.add(f'<line x1="{x}" y1="{cur_y}" x2="{x + w}" y2="{cur_y}" stroke="#111" stroke-width="1.3"/>')
            ty = cur_y + 16
            for m in methods:
                self.add(f'<text x="{x + pad}" y="{ty:.1f}" font-size="{font_size}" fill="#111">{escape(m)}</text>')
                ty += lh
        return total_h

    def path(self, pts, dashed=False, arrow_end=True, stroke='#111', sw=1.5, label=None, lx=None, ly=None, size=13):
        d = 'M ' + ' L '.join(f'{x},{y}' for x, y in pts)
        dash = ' stroke-dasharray="6 4"' if dashed else ''
        me = ' marker-end="url(#arr)"' if arrow_end else ''
        self.add(f'<path d="{d}" fill="none" stroke="{stroke}" stroke-width="{sw}"{dash}{me}/>')
        if label:
            pw = len(label) * size * 0.54 + 10
            ph = size + 6
            self.add(f'<rect x="{lx - pw/2:.1f}" y="{ly - size + 1:.1f}" width="{pw:.1f}" height="{ph:.1f}" rx="3" fill="#fff" fill-opacity="0.93"/>')
            self.add(f'<text x="{lx}" y="{ly}" text-anchor="middle" font-size="{size}" fill="#111">{escape(label)}</text>')

    def dot(self, x, y, r=3.2, fill='#111'):
        self.add(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}"/>')

    def save(self, rel_path):
        svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" height="{self.h}" viewBox="0 0 {self.w} {self.h}">
<defs>
  <marker id="arr" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto">
    <path d="M 0 1 L 10 5 L 0 9 z" fill="#111"/>
  </marker>
</defs>
<style>
  text {{ font-family: "Liberation Serif", "Times New Roman", serif; }}
</style>
<rect width="100%" height="100%" fill="#ffffff"/>
''' + '\n'.join(self.els) + '\n</svg>\n'
        svg_p = ROOT / f'{rel_path}.svg'
        png_p = ROOT / f'{rel_path}.png'
        svg_p.write_text(svg, encoding='utf-8')
        subprocess.run(['rsvg-convert', '-z', '2', '-o', str(png_p), str(svg_p)], check=True)
        print(f'Generated {rel_path}.svg & .png ({self.w}x{self.h})')


def build_components_orchestrator():
    # Вертикальный формат под портретную страницу A4 (1120x1460)
    s = Svg(1120, 1460)

    # Top: внешние вызывающие контейнеры (3 равных блока)
    s.box(70, 20, 290, 96, 'API-шлюз', '[Контейнер, grpc-gateway]',
          ['Запросы разработчиков', 'и клиентов игр'], fill='#f7f7f7')
    s.box(415, 20, 290, 96, 'Сервис модерации', '[Контейнер, gRPC]',
          ['Выдача квот доступа', 'к серверам платформы'], fill='#f7f7f7')
    s.box(760, 20, 290, 96, 'Агент узла', '[Контейнер, gRPC]',
          ['Объявление узла и', 'передача состояния'], fill='#f7f7f7')

    # Main boundary: Сервис оркестрации
    s.group(30, 155, 1060, 1130, 'Сервис оркестрации (Go, gRPC)', fill='#fafafa', title_size=18)

    # Layer 1: Транспортный слой (2 блока в 1 ряд — экономим высоту и убираем пустоту!)
    s.group(60, 198, 1000, 160, 'Транспортный слой', fill='#f3f3f3', dashed='4 4', title_size=16)
    s.box(85, 236, 440, 102, 'Перехватчики gRPC', '[JWT / RBAC / Error Mapper]',
          ['Проверка токена, роли, прав доступа', 'к проекту и преобразование ошибок'])
    s.box(595, 236, 440, 102, 'Обработчики gRPC', '[gRPC Handlers]',
          ['Узлы, серверные сборки, экземпляры,', 'политики, обнаружение и очередь'])

    # Layer 2: Слой бизнес-логики (2 ровных ряда: 4 сверху, 3 снизу)
    s.group(60, 410, 1000, 430, 'Слой бизнес-логики (service)', fill='#f3f3f3', dashed='4 4', title_size=16)
    # Row 2A
    s.box(85, 450, 222, 118, 'Обнаружение', '[DiscoveryService]',
          ['Подбор сервера,', 'защита холодного старта'], title_size=15, desc_size=13)
    s.box(327, 450, 222, 118, 'Наблюдение', '[HeartbeatService]',
          ['Фоновый цикл 15 с,', 'применение политик'], title_size=15, desc_size=13)
    s.box(569, 450, 222, 118, 'Узлы и квоты', '[NodeService]',
          ['Подключение, роли,', 'службы данных, копии'], title_size=15, desc_size=13)
    s.box(811, 450, 224, 118, 'Конвейер сборок', '[BuildPipeline]',
          ['Приём архива и', 'сборка образа на узле'], title_size=15, desc_size=13)
    # Row 2B
    s.box(145, 650, 260, 118, 'Политики игр', '[PolicyService]',
          ['Настройка правил', 'автомасштабирования'], title_size=15, desc_size=13)
    s.box(430, 650, 260, 118, 'Очередь игроков', '[QueueService]',
          ['Постановка в очередь', 'и закрепление мест'], title_size=15, desc_size=13)
    s.box(715, 650, 260, 118, 'Экземпляры', '[InstanceService]',
          ['Запуск, остановка,', 'выбор узла и квоты'], title_size=15, desc_size=13)

    # Layer 3: Слой доступа к данным и внешним системам (5 ровных блоков)
    s.group(60, 915, 1000, 340, 'Слой доступа к данным и внешним системам (storage / infrastructure)', fill='#f3f3f3', dashed='4 4', title_size=16)
    ad_w = 180
    ad_xs = [80, 275, 470, 665, 860]
    ad_data = [
        ('Состояние', '[Valkey]', ['Игроки, загрузка,', 'очередь, маршруты']),
        ('Репозитории', '[PostgreSQL, pgx]', ['Узлы, сборки, квоты,', 'экземпляры, политики']),
        ('Клиент агента', '[gRPC Client]', ['Команды контейнеру,', 'потоки журналов']),
        ('Сборки', '[SeaweedFS S3]', ['Архивы серверных', 'образов игр']),
        ('Клиент проектов', '[gRPC Client]', ['Проверка владельца', 'и прав участника']),
    ]
    for x, (t, tc, ds) in zip(ad_xs, ad_data):
        s.box(x, 1095, ad_w, 132, t, tc, ds, title_size=15, desc_size=12.5)

    # Inside Layer 3 top: clean horizontal bus description
    s.box(210, 965, 700, 52, 'Шина портов (интерфейсы домена)', None,
          'Все сервисы бизнес-логики обращаются к хранилищам и клиентам через интерфейсы domain',
          fill='#ffffff', title_size=14.5, desc_size=12.5)

    # Bottom: внешние системы / БД (прямо под своими адаптерами!)
    ext_data = [
        ('Valkey 8', '[RESP]', '#f5f5f5'),
        ('PostgreSQL 17', '[SQL]', '#f5f5f5'),
        ('Агент узла', '[Docker API]', '#ffffff'),
        ('SeaweedFS', '[S3 API]', '#f5f5f5'),
        ('Project Manager', '[gRPC]', '#ffffff'),
    ]
    for x, (t, tc, fl) in zip(ad_xs, ext_data):
        s.box(x, 1340, ad_w, 92, t, tc, None, fill=fl, title_size=15, desc_size=13)

    # --- Clean orthogonal bus connections (ZERO spaghetti) ---
    # External callers -> Interceptors via clean bus y=135
    s.path([(215, 116), (215, 135), (305, 135), (305, 236)])
    s.path([(560, 116), (560, 135), (305, 135)], arrow_end=False)
    s.path([(905, 116), (905, 135), (305, 135)], arrow_end=False)
    s.dot(305, 135)

    # Interceptors -> Handlers
    s.path([(525, 287), (595, 287)])
    # Interceptors -> ProjectClient (правая шина x=1048 снаружи подслоя)
    s.path([(305, 338), (305, 378), (1048, 378), (1048, 991), (910, 991)], label='Проверка прав', lx=760, ly=372)

    # Handlers -> Business logic bus (y=394)
    s.path([(815, 338), (815, 394)], arrow_end=False)
    s.path([(196, 394), (923, 394)], arrow_end=False)
    for cx in [196, 438, 680, 923]:
        s.path([(cx, 394), (cx, 450)])
        s.dot(cx, 394)

    # Row 2A -> Row 2B via clean bus y=608
    s.path([(196, 568), (196, 608)], arrow_end=False)
    s.path([(438, 568), (438, 608)], arrow_end=False)
    s.path([(680, 568), (680, 608)], arrow_end=False)
    s.path([(196, 608), (845, 608)], arrow_end=False)
    for cx in [275, 560, 845]:
        s.path([(cx, 608), (cx, 650)])
        s.dot(cx, 608)

    # Row 2B + BuildPipeline -> Ports bus (y=875 -> Ports box)
    for cx in [275, 560, 845]:
        s.path([(cx, 768), (cx, 875)], arrow_end=False)
        s.dot(cx, 875)
    s.path([(923, 568), (923, 608), (1015, 608), (1015, 875), (275, 875)], arrow_end=False)
    s.path([(560, 875), (560, 965)])

    # Ports bus -> 5 Adapters
    s.path([(560, 1017), (560, 1055)], arrow_end=False)
    s.path([(170, 1055), (950, 1055)], arrow_end=False)
    for x in ad_xs:
        cx = x + ad_w / 2
        s.path([(cx, 1055), (cx, 1095)])
        s.dot(cx, 1055)
        # Adapter -> External DB/Service directly down
        s.path([(cx, 1227), (cx, 1340)])

    s.save('c4/components-orchestrator')


def build_orchestrator_services():
    # Две строгие классические UML 2.5 диаграммы классов (без шинных костылей и без лапши):
    # 1) Обнаружение, очередь, политики и цикл наблюдения
    # 2) Узлы, экземпляры, квоты платформы и конвейер сборок

    def uml_dep(svg, pts):
        d = 'M ' + ' L '.join(f'{x},{y}' for x, y in pts)
        svg.add(f'<path d="{d}" fill="none" stroke="#111" stroke-width="1.5" stroke-dasharray="6 4" marker-end="url(#uml-open)"/>')

    def save_uml(svg, rel_path):
        content = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{svg.w}" height="{svg.h}" viewBox="0 0 {svg.w} {svg.h}">
<defs>
  <marker id="uml-open" viewBox="0 0 12 12" refX="10" refY="6" markerWidth="9" markerHeight="9" orient="auto">
    <path d="M 1 1 L 10 6 L 1 11" fill="none" stroke="#111" stroke-width="1.6"/>
  </marker>
</defs>
<style>
  text {{ font-family: "Liberation Serif", "Times New Roman", serif; }}
</style>
<rect width="100%" height="100%" fill="#ffffff"/>
''' + '\n'.join(svg.els) + '\n</svg>\n'
        svg_p = ROOT / f'{rel_path}.svg'
        png_p = ROOT / f'{rel_path}.png'
        svg_p.write_text(content, encoding='utf-8')
        subprocess.run(['rsvg-convert', '-z', '2', '-o', str(png_p), str(svg_p)], check=True)
        print(f'Generated {rel_path}.svg & .png ({svg.w}x{svg.h})')

    # --- Диаграмма 1: Обнаружение, очередь, политики и цикл контроля (1340x1120) ---
    s1 = Svg(1340, 1120)
    # Верхний ряд: 4 прикладных сервиса (в 2х2 или 1х4 — сделаем 2 ряда по 2 сверху и 2 снизу? Нет: 4 сервиса сверху в 2 пары, 5 интерфейсов снизу в 1 ряд — или классический 2-уровневый граф!)
    # Классический 2-уровневый UML: сервисы сверху (2 ряда по 2? нет, 4 в 1 ряд — слишком узко; лучше 2 колонки: слева 4 сервиса, справа 5 портов с ЧИСТЫМИ разведёнными ортогональными каналами!)
    # Проверяем: всего 10 связей между 4 сервисами и 5 интерфейсами — легко укладываются в 5 чистых вертикальных каналов без единого наложения!
    s1.uml_class(30, 30, 500, 'DiscoveryService', methods=[
        '+DiscoverServers(gameID, playerID) : DiscoveryResult',
        '-tryAcquirePendingStart(gameID) : bool',
    ], font_size=14)
    s1.uml_class(30, 210, 500, 'QueueService', methods=[
        '+Join(gameID, playerID, mode) : QueueStatusResult',
        '+Heartbeat(gameID, playerID) : QueueStatusResult',
        '+Leave(gameID, playerID)',
        '+ProcessQueue(gameID)',
        '+CleanupExpired(gameID, policy) : []string',
    ], font_size=14)
    s1.uml_class(30, 495, 500, 'PolicyService', methods=[
        '+GetPolicy(gameID) : GamePolicy',
        '+UpsertPolicy(gameID, policy) : GamePolicy',
        '+EvaluateScaling(gameID, state) : ScalingAction',
    ], font_size=14)
    s1.uml_class(30, 745, 500, 'HeartbeatService', methods=[
        '+Run(ctx)',
        '+PollNodes(ctx)',
        '+RestoreInstanceStatuses(ctx)',
        '+EnforcePolicies(ctx)',
    ], font_size=14)

    # Правая колонка: 5 стандартных UML-интерфейсов
    s1.uml_class(810, 30, 500, 'InstanceStateStore', stereotype='«интерфейс»', methods=[
        '+SetStatus(instanceID, status)',
        '+SetPlayerCount(instanceID, count)',
        '+GetQueueSize(instanceID) : uint32',
        '+SetUsage(instanceID, usage)',
    ], font_size=14)
    s1.uml_class(810, 235, 500, 'QueueStore', stereotype='«интерфейс»', methods=[
        '+Enqueue(gameID, playerID)',
        '+ReserveSlot(gameID, playerID, ttl)',
        '+GetPosition(gameID, playerID) : int',
        '+RemoveExpired(gameID) : []string',
    ], font_size=14)
    s1.uml_class(810, 445, 500, 'PolicyRepo', stereotype='«интерфейс»', methods=[
        '+GetByGame(gameID) : GamePolicy',
        '+Upsert(policy)',
        '+ListActive() : []GamePolicy',
    ], font_size=14)
    s1.uml_class(810, 640, 500, 'InstanceRepo', stereotype='«интерфейс»', methods=[
        '+Create(instance) / Update(instance)',
        '+ListByGame(gameID) : []Instance',
        '+ListByNode(nodeID) : []Instance',
        '+CountByGame(gameID) : int',
    ], font_size=14)
    s1.uml_class(810, 865, 500, 'NodeStateStore', stereotype='«интерфейс»', methods=[
        '+UpdateHeartbeat(nodeID, usage)',
        '+GetUsage(nodeID) : ResourceUsage',
        '+GetActiveInstanceCount(nodeID) : int',
    ], font_size=14)

    # Чистые ортогональные UML-зависимости ..> по выделенным вертикальным дорожкам (x = 580, 620, 660, 700, 740)
    # DiscoveryService (y=30..103 -> 4 вых: 52, 68, 84, 96)
    uml_dep(s1, [(530, 52), (810, 52)])
    uml_dep(s1, [(530, 68), (745, 68), (745, 285), (810, 285)])
    uml_dep(s1, [(530, 84), (705, 84), (705, 480), (810, 480)])
    uml_dep(s1, [(530, 96), (665, 96), (665, 680), (810, 680)])
    # QueueService (y=210..340 -> 3 вых: 245, 285, 325)
    uml_dep(s1, [(530, 245), (625, 245), (625, 110), (810, 110)])
    uml_dep(s1, [(530, 285), (665, 285), (665, 315), (810, 315)])
    uml_dep(s1, [(530, 325), (625, 325), (625, 505), (810, 505)])
    # PolicyService (y=495..587 -> 1 вых: 540)
    uml_dep(s1, [(530, 540), (810, 540)])
    # HeartbeatService (y=745..855 -> 3 вых: 775, 805, 835)
    uml_dep(s1, [(530, 775), (585, 775), (585, 555), (810, 555)])
    uml_dep(s1, [(530, 805), (625, 805), (625, 730), (810, 730)])
    uml_dep(s1, [(530, 835), (705, 835), (705, 940), (810, 940)])

    save_uml(s1, 'classes/orchestrator-services-scaling')

    # --- Диаграмма 2: Узлы, экземпляры, квоты платформы и сборки (1340x1140) ---
    s2 = Svg(1340, 1140)
    s2.uml_class(30, 40, 500, 'NodeService', methods=[
        '+RegisterNode(params) : Node',
        '+AnnounceNode(params) : AnnounceResult',
        '+ListNodes(ownerID, status) : []EnrichedNode',
        '+SyncInstances(nodeID, activeIDs)',
        '+UpdateIngress(ownerID, nodeID, mode)',
    ], font_size=14)
    s2.uml_class(30, 305, 500, 'InstanceService', methods=[
        '+StartInstance(params) : Instance',
        '+StopInstance(ownerID, gameID, instanceID)',
        '+RestartInstance(ownerID, gameID, instanceID)',
        '+DeleteInstance(ownerID, gameID, instanceID)',
        '+StreamInstanceLogs(ownerID, instanceID) : LogStream',
    ], font_size=14)
    s2.uml_class(30, 610, 500, 'PlatformAccessService', methods=[
        '+GrantAccess(projectID, limits) : PlatformGrant',
        '+RevokeAccess(projectID)',
        '+GetGrant(projectID) : PlatformGrant',
    ], font_size=14)
    s2.uml_class(30, 845, 500, 'BuildPipeline', methods=[
        '+UploadBuild(params) : ServerBuild',
        '+ListBuilds(gameID) : []ServerBuild',
        '+GetBuild(gameID, version) : ServerBuild',
        '+DeleteBuild(gameID, version)',
    ], font_size=14)

    # Правая колонка: 5 стандартных UML-интерфейсов
    s2.uml_class(810, 30, 500, 'NodeRepo', stereotype='«интерфейс»', methods=[
        '+Create(node) / Update(node)',
        '+GetByID(id) / GetByAddress(addr) : Node',
        '+UpdateLastPing(id) / UpdateRole(id, role)',
    ], font_size=14)
    s2.uml_class(810, 225, 500, 'ManagedServiceRepo & BackupRepo', stereotype='«интерфейс»', methods=[
        '+CreateService(s) / ListByNode(nodeID)',
        '+CreateBackup(b) / DeleteBackup(id)',
    ], font_size=14)
    s2.uml_class(810, 400, 500, 'InstanceRepo', stereotype='«интерфейс»', methods=[
        '+Create(instance) / Update(instance)',
        '+ListByGame(gameID) / Delete(id)',
        '+CountByGame(gameID) : int',
    ], font_size=14)
    s2.uml_class(810, 595, 500, 'PlatformAccessRepo', stereotype='«интерфейс»', methods=[
        '+SaveGrant(g) / RevokeGrant(gameID)',
        '+HasApprovedAccess(gameID) : bool',
        '+CountPlatformInstances(gameID) : int',
    ], font_size=14)
    s2.uml_class(810, 795, 500, 'BuildStorage', stereotype='«интерфейс»', methods=[
        '+Create(build) / Delete(id)',
        '+GetByVersion(gameID, version) : ServerBuild',
        '+CountActiveInstancesByBuild(id) : int',
    ], font_size=14)
    s2.uml_class(810, 980, 500, 'NodeClient', stereotype='«интерфейс gRPC»', methods=[
        '+BuildImage(addr, key, archive)',
        '+StartInstance / StopInstance / DeleteInstance',
        '+StreamLogs(addr, key, instanceID)',
    ], font_size=14)

    # Чистые ортогональные UML-зависимости ..>
    # NodeService (y=40..170 -> 3 вых: 85, 120, 155)
    uml_dep(s2, [(530, 85), (810, 85)])
    uml_dep(s2, [(530, 120), (670, 120), (670, 285), (810, 285)])
    uml_dep(s2, [(530, 155), (755, 155), (755, 1020), (810, 1020)])
    # InstanceService (y=305..435 -> 4 вых: 335, 365, 395, 422)
    uml_dep(s2, [(530, 335), (620, 335), (620, 130), (810, 130)])
    uml_dep(s2, [(530, 365), (710, 365), (710, 445), (810, 445)])
    uml_dep(s2, [(530, 395), (660, 395), (660, 645), (810, 645)])
    uml_dep(s2, [(530, 422), (710, 422), (710, 1055), (810, 1055)])
    # PlatformAccessService (y=610..702 -> 1 вых: 660)
    uml_dep(s2, [(530, 675), (810, 675)])
    # BuildPipeline (y=845..955 -> 2 вых: 890, 930)
    uml_dep(s2, [(530, 890), (810, 890)])
    uml_dep(s2, [(530, 930), (660, 930), (660, 1085), (810, 1085)])

    save_uml(s2, 'classes/orchestrator-services-nodes')


def build_discovery_activity():
    # Компактная 2-ярусная UML Activity Diagram (1440x680) — крупный шрифт, высота ~78 мм на A4!
    s = Svg(1440, 680)

    def start_node(cx, cy):
        s.add(f'<circle cx="{cx}" cy="{cy}" r="11" fill="#111"/>')

    def end_node(cx, cy):
        s.add(f'<circle cx="{cx}" cy="{cy}" r="11" fill="#fff" stroke="#111" stroke-width="1.8"/>')
        s.add(f'<circle cx="{cx}" cy="{cy}" r="6.5" fill="#111"/>')

    def action(x, y, w, h, lines, fill='#ffffff', size=14.5):
        s.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" ry="12" fill="{fill}" stroke="#111" stroke-width="1.7"/>')
        cx = x + w / 2
        th = len(lines) * (size + 4) - 4
        cy = y + (h - th) / 2 + size * 0.82
        for line in lines:
            s.add(f'<text x="{cx}" y="{cy:.1f}" text-anchor="middle" font-size="{size}" fill="#111">{escape(line)}</text>')
            cy += size + 4

    def diamond(cx, cy, rw, rh, lines, size=13.5):
        pts = f'{cx},{cy - rh} {cx + rw},{cy} {cx},{cy + rh} {cx - rw},{cy}'
        s.add(f'<polygon points="{pts}" fill="#f7f7f7" stroke="#111" stroke-width="1.7"/>')
        th = len(lines) * (size + 3) - 3
        ty = cy - th / 2 + size * 0.82
        for line in lines:
            s.add(f'<text x="{cx}" y="{ty:.1f}" text-anchor="middle" font-size="{size}" fill="#111">{escape(line)}</text>')
            ty += size + 3

    # --- ЯРУС 1 (слева направо, y_center = 90) ---
    start_node(32, 90)
    action(72, 56, 190, 68, ['Получить запрос', 'клиента игры'])
    diamond(415, 90, 112, 46, ['За игроком', 'закреплено место?'])
    action(318, 178, 194, 62, ['Ответ «Место', 'закреплено»'])
    end_node(415, 272)

    action(575, 56, 200, 68, ['Получить активные', 'экземпляры и игроков'])
    diamond(930, 90, 112, 46, ['Есть экземпляр', 'со свободными?'])
    action(830, 178, 200, 62, ['Ответ «Готов»:', 'адреса серверов'])
    end_node(930, 272)

    diamond(1245, 90, 108, 46, ['Есть запускаемые', 'экземпляры?'])
    action(1152, 178, 186, 62, ['Ответ', '«Запускается»'])
    end_node(1245, 272)

    # Стрелки Яруса 1
    s.path([(43, 90), (72, 90)])
    s.path([(262, 90), (303, 90)])
    s.path([(415, 136), (415, 178)], label='да', lx=432, ly=160)
    s.path([(415, 240), (415, 261)])
    s.path([(527, 90), (575, 90)], label='нет', lx=550, ly=78)
    s.path([(775, 90), (818, 90)])
    s.path([(930, 136), (930, 178)], label='да', lx=947, ly=160)
    s.path([(930, 240), (930, 261)])
    s.path([(1042, 90), (1137, 90)], label='нет', lx=1088, ly=78)
    s.path([(1245, 136), (1245, 178)], label='да', lx=1262, ly=160)
    s.path([(1245, 240), (1245, 261)])

    # Переход Ярус 1 -> Ярус 2 (от правой грани ромба 3 по чистому коридору y=325 к левому ромбу яруса 2)
    s.path([(1353, 90), (1405, 90), (1405, 325), (165, 325), (165, 384)], label='нет', lx=1380, ly=78)

    # --- ЯРУС 2 (слева направо, y_center = 430) ---
    diamond(165, 430, 112, 46, ['Автоматическая', 'политика игры?'])
    action(72, 520, 186, 60, ['Ответ', '«Недоступно»'])
    end_node(165, 616)

    diamond(510, 430, 122, 48, ['Предел не достигнут', 'и сборка есть?'])
    # Ветка «нет» -> под-ромб «политика с очередью?»
    diamond(510, 560, 108, 42, ['Политика с', 'очередью?'])
    action(285, 530, 105, 60, ['Ответ', '«Очередь»'], size=13.5)
    end_node(337, 622)
    action(635, 530, 115, 60, ['Ответ', '«Нет мест»'], size=13.5)
    end_node(692, 622)

    diamond(875, 430, 118, 46, ['Все заполнены и', 'политика очереди?'])
    action(782, 520, 186, 60, ['Ответ', '«Очередь»'])
    end_node(875, 616)

    action(1060, 396, 200, 68, ['Запустить новый', 'экземпляр в фоне'])
    action(1060, 515, 200, 60, ['Ответ', '«Запускается»'])
    end_node(1160, 616)

    # Стрелки Яруса 2
    s.path([(165, 476), (165, 520)], label='нет', lx=186, ly=502)
    s.path([(165, 580), (165, 605)])
    s.path([(277, 430), (388, 430)], label='да', lx=330, ly=418)

    s.path([(510, 478), (510, 518)], label='нет', lx=532, ly=500)
    s.path([(402, 560), (390, 560)], label='да', lx=400, ly=544)
    s.path([(337, 590), (337, 611)])
    s.path([(618, 560), (635, 560)], label='нет', lx=624, ly=544)
    s.path([(692, 590), (692, 611)])

    s.path([(632, 430), (757, 430)], label='да', lx=692, ly=418)
    s.path([(875, 476), (875, 520)], label='да', lx=893, ly=502)
    s.path([(875, 580), (875, 605)])

    s.path([(993, 430), (1060, 430)], label='нет', lx=1025, ly=418)
    s.path([(1160, 464), (1160, 515)])
    s.path([(1160, 575), (1160, 605)])

    s.save('uml/discovery-activity')


def build_moderation_classes():
    # Плотная 3-колоночная ортогональная сетка (1360x1540), без пустых провалов, крупный шрифт!
    s = Svg(1360, 1540)

    # Top row: ModerationService (во всю ширину по центру)
    s.uml_class(180, 22, 1000, 'ModerationService', stereotype='«прикладной сервис»', methods=[
        '+SubmitDraft(projectID, ownerID, snapshot, reqType) : ModerationRequest   |   +SubmitServerAccess(projectID, ownerID, reason)',
        '+ClaimRequest(requestID, moderatorID)   |   +Approve(projectID, moderatorID, comment) : ModerationRequest',
        '+Reject(projectID, moderatorID, reason, violations)   |   +ReviewServerAccess(requestID, moderatorID, approved, limits)',
        '+SendMessage(projectID, senderID, role, text, attachments) : ChatMessage   |   +ListMessages(projectID, limit, offset)',
    ], font_size=13.5)

    # Row 2: 3 колонки — Порты и внешние клиенты (6 интерфейсов в 2 компактных ряда по 3!)
    s.group(25, 195, 1310, 345, 'Порты хранилищ и клиенты смежных сервисов (domain)', fill='#fafafa', title_size=16)
    s.uml_class(45, 232, 410, 'RequestRepo', stereotype='«интерфейс»', methods=[
        '+Create(req) : int64   |   +Get(id) : ModerationRequest',
        '+GetLatestByProject(projectID) : ModerationRequest',
        '+Claim(id, moderatorID)   |   +Resolve(id, status, reason)',
    ], font_size=13)
    s.uml_class(475, 232, 410, 'SnapshotRepo', stereotype='«интерфейс»', methods=[
        '+Save(snapshot)',
        '+GetByRequestID(requestID) : ModerationSnapshot',
        '+GetByProjectID(projectID) : []ModerationSnapshot',
    ], font_size=13)
    s.uml_class(905, 232, 410, 'MessageRepo & AttachmentRepo', stereotype='«интерфейс»', methods=[
        '+CreateMessage(msg) : int64   |   +ListByProject(id)',
        '+CreateAttachment(att)   |   +BindToMessage(ids, msgID)',
        '+PurgeByProjectID(projectID) : []string',
    ], font_size=13)

    s.uml_class(185, 395, 460, 'ProjectClient', stereotype='«интерфейс gRPC»', methods=[
        '+PublishRelease(projectID, version, approvedBy, comment) : string',
        '+RejectDraft(projectID, reason)',
    ], font_size=13)
    s.uml_class(715, 395, 460, 'OrchestratorClient', stereotype='«интерфейс gRPC»', methods=[
        '+GrantPlatformAccess(projectID, maxInstances, maxCPU, maxRAM)',
        '+RevokePlatformAccess(projectID)',
    ], font_size=13)

    # Row 3–4: Сущности и перечисления предметной области (плотная 3-колоночная сетка)
    s.group(25, 585, 1310, 930, 'Сущности и перечисления домена модерации (domain)', fill='#fafafa', title_size=16)

    # Col 1 (x=45, w=410)
    s.uml_class(45, 625, 410, 'ModerationRequest', attrs=[
        '+ID : int64   |   +ProjectID : int64',
        '+OwnerID : string   |   +ModeratorID : string',
        '+Type : RequestType   |   +Status : RequestStatus',
        '+Reason : string   |   +Snapshot : ProjectSnapshot',
        '+MaxInstances : int32   |   +MaxCPUMillis : uint32',
        '+MaxMemoryMB : uint64   |   +CreatedAt : Time',
    ], font_size=13)
    s.uml_class(45, 855, 410, 'ProjectSnapshot', attrs=[
        '+ProjectID : int64   |   +TitleRu / TitleEn : string',
        '+SeoRu / SeoEn : string   |   +AboutRu / AboutEn : string',
        '+IconPath / CoverPath / VideoPath : string',
        '+ActiveBuildVersion : string   |   +DevURL : string',
    ], font_size=13)
    s.uml_class(45, 1050, 410, 'GameItemSnapshot', attrs=[
        '+GameItemID : string   |   +Name : string',
        '+Description : string   |   +PriceCoins : int64',
        '+ImageURL : string   |   +IsActive : bool',
    ], font_size=13)
    s.uml_class(45, 1225, 410, 'RequestType / RequestStatus', stereotype='«перечисления»', attrs=[
        'RequestType: ProjectPublication, ServerAccess, ProjectUpdate',
        'RequestStatus: Pending, InReview, Approved,',
        '               Rejected, Cancelled',
    ], font_size=13)

    # Col 2 (x=475, w=410)
    s.uml_class(475, 625, 410, 'ModerationSnapshot', attrs=[
        '+ID : int64   |   +RequestID : int64',
        '+ProjectID : int64   |   +Status : RequestStatus',
        '+FormatVersion : int   |   +SnapshotJSON : string',
        '+SnapshotBlob : []byte   |   +CreatedAt : Time',
    ], font_size=13)
    s.uml_class(475, 825, 410, 'SnapshotPayload', attrs=[
        '+Project : SnapshotProjectData',
        '+Media : SnapshotMediaData',
        '+Verdict : SnapshotVerdictData',
        '+ChatTranscript : []SnapshotMessageItem',
    ], font_size=13)
    s.uml_class(475, 1015, 410, 'ModeratorStats', attrs=[
        '+ModeratorID : string   |   +TotalAssigned : int32',
        '+InReviewCount : int32   |   +ApprovedCount : int32',
        '+RejectedCount : int32   |   +ApprovalRate : float64',
        '+AvgReviewDurationSeconds : int64',
    ], font_size=13)
    s.uml_class(475, 1225, 410, 'ViolationItem', attrs=[
        '+RuleCode : string',
        '+RuleTitle : string',
        '+Description : string',
        '+AttachmentIDs : []string',
    ], font_size=13)

    # Col 3 (x=905, w=410)
    s.uml_class(905, 625, 410, 'ChatMessage', attrs=[
        '+ID : int64   |   +ProjectID : int64',
        '+RequestID : int64   |   +SenderID : string',
        '+SenderRole : SenderRole   |   +Type : MessageType',
        '+Content : string   |   +Payload : map[string]any',
        '+Attachments : []Attachment   |   +CreatedAt : Time',
    ], font_size=13)
    s.uml_class(905, 845, 410, 'Attachment', attrs=[
        '+ID : string   |   +ProjectID : int64',
        '+MessageID : int64   |   +UploaderID : string',
        '+UploaderRole : SenderRole   |   +FileName : string',
        '+MimeType : string   |   +StoragePath : string',
        '+SizeBytes : int64   |   +IsPurged : bool',
    ], font_size=13)
    s.uml_class(905, 1070, 410, 'MessageType / SenderRole', stereotype='«перечисления»', attrs=[
        'MessageType: Text, Submitted, StatusChanged,',
        '             Approved, Rejected',
        'SenderRole: Developer, Moderator, System',
    ], font_size=13)

    # Clean orthogonal connectors
    # Service -> Ports group
    s.path([(680, 152), (680, 195)], dashed=True)
    # Ports group -> Domain entities group
    s.path([(250, 540), (250, 585)], dashed=True)
    s.path([(680, 540), (680, 585)], dashed=True)
    s.path([(1110, 540), (1110, 585)], dashed=True)

    # Domain relations (clean vertical / short horizontal arrows, zero overlaps)
    s.path([(250, 811), (250, 855)])               # Request -> ProjectSnapshot
    s.path([(250, 1007), (250, 1050)])             # ProjectSnapshot -> GameItemSnapshot
    s.path([(250, 1185), (250, 1225)], dashed=True)
    s.path([(455, 705), (475, 705)], label='1..0..1', lx=465, ly=693, size=11)  # Request -> Snapshot
    s.path([(680, 777), (680, 825)], label='содержит', lx=725, ly=804, size=12)
    s.path([(1110, 793), (1110, 845)], label='0..*', lx=1132, ly=824, size=12)  # ChatMessage -> Attachment
    s.path([(1110, 1013), (1110, 1070)], dashed=True)

    s.save('classes/moderation')


if __name__ == '__main__':
    build_components_orchestrator()
    build_orchestrator_services()
    build_moderation_classes()
    build_discovery_activity()
