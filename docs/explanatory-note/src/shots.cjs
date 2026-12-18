// Снимки экранов стенда http://localhost для раздела 2.6 пояснительной записки.
// node shots.cjs <каталог>
const { chromium } = require('/home/michael/Projects/game-developer-hub/src/frontend/node_modules/playwright-core');
const out = process.argv[2];
const BASE = 'http://localhost';
const USERS = { dev: 'dev@welwise.com', mod: 'moderator@welwise.com', adm: 'admin@welwise.com' };
const SHOTS = [
  ['login', null, '/login'],
  ['projects', 'dev', '/projects'],
  ['draft', 'dev', '/projects/5/draft'],
  ['sandbox', 'dev', '/projects/14/sandbox'],
  ['published', 'dev', '/projects/12/published'],
  ['stats', 'dev', '/projects/12/stats'],
  ['purchases', 'dev', '/projects/12/purchases'],
  ['access', 'dev', '/projects/14/access'],
  ['servers', 'dev', '/projects/14/servers'],
  ['builds', 'dev', '/projects/14/servers/builds'],
  ['instances', 'dev', '/projects/14/servers/instances'],
  ['instance', 'dev', '/projects/14/servers/instances/298'],
  ['nodes', 'dev', '/nodes'],
  ['node', 'dev', '/nodes/1'],
  ['profile', 'dev', '/profile'],
  ['invitations', 'dev', '/access'],
  ['queue', 'mod', '/moderator/queue'],
  ['review', 'mod', '/moderator/projects/14'],
  ['chats', 'mod', '/moderator/chats'],
  ['journal', 'mod', '/moderator/journal'],
  ['platform', 'mod', '/moderator/platform-servers'],
  ['archive', 'mod', '/moderator/archive'],
  ['catalog', 'mod', '/moderator/catalog'],
  ['dashboard', 'adm', '/admin/dashboard'],
  ['developers', 'adm', '/admin/developers'],
  ['moderators', 'adm', '/admin/moderators'],
];
(async () => {
  const b = await chromium.launch();
  const pages = {};
  const mk = async () => {
    const ctx = await b.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.5, colorScheme: 'light', locale: 'ru-RU' });
    return ctx.newPage();
  };
  const login = async (role) => {
    if (pages[role]) return pages[role];
    const p = await mk();
    await p.goto(BASE + '/login', { waitUntil: 'networkidle' });
    await p.evaluate(() => localStorage.setItem('theme', 'light'));
    if (!role) return (pages[role] = p);
    await p.fill('input[type=email]', USERS[role]);
    await p.fill('input[type=password]', 'password123');
    await p.getByRole('button', { name: 'Войти' }).click();
    await p.waitForURL((u) => !u.pathname.startsWith('/login'), { timeout: 15000 });
    return (pages[role] = p);
  };
  for (const [name, role, url] of SHOTS) {
    try {
      const p = await login(role);
      await p.goto(BASE + url, { waitUntil: 'networkidle' });
      await p.waitForTimeout(1500);
      await p.screenshot({ path: `${out}/${name}.png`, type: 'png' });
      console.log(name, p.url());
    } catch (e) { console.log('FAIL', name, e.message.split('\n')[0]); }
  }
  await b.close();
})().catch((e) => { console.error(e); process.exit(1); });
