// Разбор src/<сервис>/migrations/init.sql и описание столбцов для подраздела 2.5.1.
// Описание таблиц собирается из самих файлов схемы, поэтому записка не расходится с кодом.
const fs = require('fs');
const path = require('path');

const SERVICES = [
  ['sso', 'учётных записей'],
  ['project-manager', 'управления проектами'],
  ['moderation', 'модерации'],
  ['orchestrator', 'оркестрации'],
];

const TABLES = {
  users: 'Пользователи системы',
  sessions: 'Сеансы пользователей',
  projects: 'Проекты игр',
  project_drafts: 'Черновики проектов',
  project_builds: 'Веб-сборки проектов',
  project_releases: 'Опубликованные версии проектов',
  deployments: 'Развёртывания веб-сборок',
  project_members: 'Участники проектов',
  project_invitations: 'Приглашения в проекты',
  user_access_blocks: 'Чёрный список пользователей',
  moderation_requests: 'Заявки на модерацию',
  moderation_messages: 'Сообщения по проектам',
  moderation_attachments: 'Вложения сообщений',
  moderation_snapshots: 'Аудит-снимки заявок',
  nodes: 'Вычислительные узлы',
  server_builds: 'Серверные сборки игр',
  instances: 'Экземпляры игровых серверов',
  game_policies: 'Политики оркестрации игр',
  queue_events: 'События очереди игроков',
  node_services: 'Сервисы данных на узлах',
  node_service_backups: 'Резервные копии сервисов данных',
  platform_access_requests: 'Заявки на доступ к серверам платформы',
  platform_grants: 'Квоты на серверы платформы',
};

// общие описания столбцов; ключ «таблица.столбец» уточняет описание для конкретной таблицы
const COLS = {
  id: 'Идентификатор записи',
  created_at: 'Дата и время создания',
  updated_at: 'Дата и время изменения',
  email: 'Адрес электронной почты, уникален',
  password_hash: 'Хеш пароля bcrypt с солью',
  display_name: 'Отображаемое имя',
  'users.role': 'Роль: 1 – разработчик, 2 – модератор, 3 – администратор',
  'users.status': 'Статус: 1 – активен, 2 – заблокирован, 3 – удалён',
  email_verified: 'Признак подтверждения почты',
  user_id: 'Идентификатор пользователя',
  user_agent: 'Программа клиента',
  ip_address: 'Адрес клиента',
  refresh_token_hash: 'Хеш токена обновления',
  last_used_at: 'Время последнего использования',
  expires_at: 'Срок действия',
  revoked: 'Признак отзыва',
  revoked_at: 'Время отзыва',
  owner_id: 'Идентификатор владельца',
  'projects.status': 'Статус: 1 – черновик, 2 – на проверке, 3 – опубликован, 4 – отклонён',
  is_online: 'Признак онлайн-игры с игровым сервером',
  is_under_review: 'Признак открытой заявки на модерацию',
  project_id: 'Идентификатор проекта',
  title_ru: 'Название на русском языке',
  title_en: 'Название на английском языке',
  seo_ru: 'Краткое описание для поисковых систем на русском языке',
  seo_en: 'Краткое описание для поисковых систем на английском языке',
  about_ru: 'Описание игры на русском языке',
  about_en: 'Описание игры на английском языке',
  icon_path: 'Путь к иконке в хранилище',
  cover_path: 'Путь к обложке в хранилище',
  video_path: 'Путь к промо-видео в хранилище',
  active_build_version: 'Версия веб-сборки, выбранная для песочницы и публикации',
  dev_url: 'Адрес тестовой версии',
  version: 'Версия сборки',
  file_path: 'Путь к архиву в хранилище',
  file_size: 'Размер файла, байт',
  is_unpacked: 'Признак распаковки архива',
  unpacked_path: 'Путь к распакованной сборке',
  prod_url: 'Адрес опубликованной игры',
  is_active: 'Признак действующей записи',
  published_by: 'Кто опубликовал',
  published_at: 'Дата и время публикации',
  unpublish_at: 'Дата и время снятия с публикации',
  environment: 'Окружение: 1 – тестовое, 2 – рабочее',
  'deployments.status': 'Результат: 1 – выполняется, 2 – успешно, 3 – ошибка',
  error_message: 'Текст ошибки',
  deployed_at: 'Дата и время развёртывания',
  user_email: 'Почта участника (копия из сервиса учётных записей)',
  user_name: 'Имя участника (копия)',
  permissions: 'Набор прав: черновик, серверы, аналитика, покупки, доступ',
  inviter_id: 'Идентификатор пригласившего',
  inviter_email: 'Почта пригласившего',
  inviter_name: 'Имя пригласившего',
  invitee_id: 'Идентификатор приглашённого',
  invitee_email: 'Почта приглашённого',
  'project_invitations.status': 'Статус: 1 – ожидает, 2 – принято, 3 – отклонено, 4 – отменено',
  blocked_user_id: 'Идентификатор заблокированного пользователя',
  blocked_user_email: 'Почта заблокированного пользователя',
  blocked_user_name: 'Имя заблокированного пользователя',
  'moderation_requests.status': 'Статус: 1 – в очереди, 2 – на проверке, 3 – одобрена, 4 – отклонена, 5 – отменена',
  request_type: 'Тип: 1 – публикация, 2 – доступ к серверам, 3 – обновление',
  moderator_id: 'Идентификатор модератора',
  rejection_reason: 'Причина отказа',
  moderator_comment: 'Комментарий модератора',
  reason: 'Обоснование заявки',
  snapshot_meta: 'Краткие сведения о версии на момент подачи',
  submitted_at: 'Дата и время подачи',
  started_review_at: 'Начало проверки',
  resolved_at: 'Дата и время решения',
  max_instances: 'Предел числа экземпляров',
  max_instance_cpu_millis: 'Предел процессора на экземпляр, тысячных ядра',
  max_instance_memory_mb: 'Предел памяти на экземпляр, МБ',
  max_total_cpu_millis: 'Суммарный предел процессора, тысячных ядра',
  max_total_memory_mb: 'Суммарный предел памяти, МБ',
  request_id: 'Идентификатор заявки',
  sender_id: 'Идентификатор отправителя или «system»',
  sender_role: 'Роль отправителя: 1 – разработчик, 2 – модератор, 3 – система',
  message_type: 'Тип: 1 – текст, 2 – подача, 3 – смена статуса, 4 – одобрение, 5 – отказ',
  content: 'Текст сообщения',
  payload: 'Дополнительные данные сообщения',
  message_id: 'Идентификатор сообщения',
  uploader_id: 'Кто загрузил',
  uploader_role: 'Роль загрузившего',
  file_name: 'Исходное имя файла',
  mime_type: 'Тип содержимого',
  storage_path: 'Путь в хранилище',
  is_purged: 'Признак удаления файла после публикации',
  'moderation_snapshots.status': 'Итог заявки: 3 – одобрена, 4 – отклонена, 5 – отменена',
  format_version: 'Версия формата снимка',
  snapshot_json: 'Снимок карточки и сборки в формате JSON',
  snapshot_blob: 'Сжатая копия снимка для долговременного хранения',
  address: 'Адрес агента gRPC, уникален',
  token_hash: 'Хеш ключа доступа узла',
  api_token: 'Ключ для обращений оркестратора к агенту',
  region: 'Регион размещения',
  'nodes.status': 'Статус: 1 – не подтверждён, 2 – в сети, 3 – не в сети, 4 – обслуживание',
  'nodes.role': 'Роль: 1 – смешанная, 2 – вычисления, 3 – хранение',
  backups_enabled: 'Признак резервного копирования',
  ingress_mode: 'Входящий трафик: 1 – через прокси платформы, 2 – напрямую',
  custom_domain: 'Собственный домен узла',
  is_platform: 'Признак узла платформы',
  cpu_cores: 'Число ядер процессора',
  total_memory: 'Объём памяти, байт',
  total_disk: 'Объём диска, байт',
  agent_version: 'Версия агента',
  last_ping_at: 'Время последнего ответа',
  game_id: 'Идентификатор игры (проекта)',
  uploaded_by: 'Кто загрузил',
  image_tag: 'Тег образа контейнера',
  protocol: 'Протокол: 1 – TCP, 2 – UDP, 3 – WebSocket, 4 – WebRTC',
  internal_port: 'Порт внутри контейнера',
  max_players: 'Вместимость, игроков',
  file_url: 'Путь к архиву образа в хранилище',
  node_id: 'Идентификатор узла',
  server_build_id: 'Идентификатор серверной сборки',
  'instances.name': 'Имя экземпляра',
  build_version: 'Версия серверной сборки',
  host_port: 'Порт на узле',
  'instances.status': 'Статус: 1 – запускается, 2 – работает, 3 – останавливается, 4 – остановлен, 5 – сбой',
  allocated_cpu_millis: 'Выделено процессора, тысячных ядра',
  allocated_memory_bytes: 'Выделено памяти, байт',
  developer_payload: 'Произвольные данные разработчика',
  server_address: 'Адрес подключения для клиентов',
  started_at: 'Время запуска',
  'game_policies.game_id': 'Идентификатор игры, первичный ключ',
  mode: 'Режим: 1 – выключено, 2 – поддержание, 3 – масштабирование до нуля',
  target_instances: 'Целевое число экземпляров n*',
  max_instances_per_game: 'Предел числа экземпляров N',
  scale_to_zero_timeout: 'Допустимое время простоя, мин',
  auto_restart: 'Признак автоматического перезапуска r',
  default_build_version: 'Версия сборки для автоматического запуска',
  max_players_per_instance: 'Вместимость экземпляра c',
  scale_behavior: 'При заполнении: 1 – запуск экземпляра, 2 – очередь',
  node_preference: 'Предпочтение узлов: свои или платформы',
  queue_location: 'Очередь: 1 – на стороне клиента, 2 – на стороне сервера',
  queue_scale_up_threshold: 'Длина очереди для запуска нового экземпляра',
  queue_heartbeat_timeout: 'Тайм-аут подтверждения присутствия, с',
  queue_max_wait_seconds: 'Предельное время ожидания, с',
  queue_reservation_seconds: 'Время закрепления места, с',
  player_id: 'Идентификатор игрока',
  instance_id: 'Идентификатор экземпляра',
  event_type: 'Событие: 1 – вход, 2 – закрепление, 3 – подключение, 4 – истечение, 5 – выход, 6 – отмена',
  wait_seconds: 'Время ожидания, с',
  'node_services.name': 'Имя сервиса, уникально на узле',
  service_type: 'Тип: 1 – PostgreSQL, 2 – Redis, 3 – MySQL, 4 – S3, 5 – том',
  'node_services.status': 'Статус: 1 – запускается, 2 – работает, 3 – остановлен, 4 – ошибка',
  container_id: 'Идентификатор контейнера',
  connection_uri: 'Строка подключения',
  credentials: 'Учётные данные сервиса',
  volume_path: 'Путь к тому данных',
  allowed_game_ids: 'Игры, которым разрешён доступ',
  auto_backup_enabled: 'Признак автоматического копирования',
  service_id: 'Идентификатор сервиса данных',
  service_name: 'Имя сервиса (копия)',
  backup_id: 'Идентификатор копии на узле',
  backup_type: 'Вид: 1 – вручную, 2 – загружена, 3 – по расписанию',
  'node_service_backups.status': 'Статус: 1 – создаётся, 2 – готова, 3 – ошибка, 4 – восстановление',
  size_bytes: 'Размер, байт',
  checksum: 'Контрольная сумма',
  developer_id: 'Идентификатор разработчика',
  'platform_access_requests.status': 'Статус: 1 – ожидает, 2 – одобрена, 3 – отклонена, 4 – отозвана',
  reviewer_id: 'Идентификатор модератора',
  reviewer_comment: 'Комментарий модератора',
};

const TYPES = {
  BIGSERIAL: 'BIGSERIAL', SERIAL: 'SERIAL', UUID: 'UUID', TEXT: 'TEXT', BYTEA: 'BYTEA', SMALLINT: 'SMALLINT', INTEGER: 'INTEGER', INT: 'INTEGER',
  BIGINT: 'BIGINT', BOOLEAN: 'BOOLEAN', JSONB: 'JSONB', TIMESTAMP: 'TIMESTAMP', REAL: 'REAL', DOUBLE: 'DOUBLE PRECISION',
};

function parse(srcRoot) {
  const out = [];
  for (const [svc, svcName] of SERVICES) {
    const sql = fs.readFileSync(path.join(srcRoot, svc, 'migrations', 'init.sql'), 'utf8');
    const re = /CREATE TABLE IF NOT EXISTS (\w+)\s*\(([\s\S]*?)\n\);/g;
    let m;
    while ((m = re.exec(sql))) {
      const table = m[1];
      const cols = [];
      const uniques = [];
      for (let line of m[2].split('\n')) {
        line = line.replace(/--.*$/, '').trim().replace(/,$/, '');
        if (!line) continue;
        const u = /^UNIQUE\s*\(([^)]+)\)/i.exec(line);
        if (u) { uniques.push(u[1].replace(/\s+/g, '')); continue; }
        if (/^(PRIMARY|CONSTRAINT|CHECK|FOREIGN)\b/i.test(line)) continue;
        const c = /^(\w+)\s+([A-Z]+(?:\s*\(\d+\))?(?:\[\])?)(.*)$/.exec(line);
        if (!c) continue;
        const [, name, rawType, rest] = c;
        let type = rawType.replace(/\s+/g, '').replace(/^INT$/, 'INTEGER');
        const base = type.replace(/\(.*\)|\[\]/g, '');
        if (TYPES[base] && base !== type.replace(/\[\]/, '')) { /* VARCHAR(n) и т.п. остаются как есть */ }
        if (/TIMESTAMP/.test(rawType) && /WITH TIME ZONE/i.test(rest)) type = 'TIMESTAMPTZ';
        const keys = [];
        if (/PRIMARY KEY/i.test(rest) || /SERIAL/.test(type) && name === 'id') keys.push('PK');
        const fk = /REFERENCES (\w+)/i.exec(rest);
        if (fk) keys.push('FK (' + fk[1] + ')');
        if (/\bUNIQUE\b/i.test(rest)) keys.push('UQ');
        const notNull = /NOT NULL|PRIMARY KEY/i.test(rest) || /SERIAL/.test(type);
        const desc = COLS[`${table}.${name}`] || COLS[name];
        if (!desc) throw new Error(`нет описания столбца ${table}.${name}`);
        cols.push({ name, type, keys, notNull, desc });
      }
      for (const u of uniques) if (!u.includes(',')) { const c = cols.find((x) => x.name === u); if (c && !c.keys.includes('UQ')) c.keys.push('UQ'); }
      out.push({ svc, svcName, table, title: TABLES[table] || table, cols, uniques: uniques.filter((u) => u.includes(',')) });
    }
  }
  return out;
}

module.exports = { parse, TABLES };
