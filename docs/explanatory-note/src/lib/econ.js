// Расчёт экономической эффективности по методическим указаниям кафедры (формулы 4.1–4.22).
// Все числа главы 4 берутся отсюда, чтобы текст, таблицы и графики не расходились.
const r2 = (x) => Math.round(x * 100) / 100;

const IN = {
  // этапы разработки, рабочие дни по 8 ч
  stages: [
    ['Анализ предметной области, сбор требований, техническое задание', 15],
    ['Проектирование архитектуры, моделей данных и политик оркестрации', 15],
    ['Реализация сервисов учётных записей, проектов и модерации', 35],
    ['Реализация оркестратора и агента вычислительного узла', 40],
    ['Разработка клиентского веб-приложения', 30],
    ['Тестирование, отладка и нагрузочные испытания', 20],
    ['Подготовка документации и внедрение', 10],
  ],
  salaryDev: 100000, // Зпм, руб./мес. — Go-разработчик в регионе
  fundYear: 1972, // Фд, ч — норма рабочего времени 2026 г. при 40-часовой неделе
  extraPay: 0.10, // доля дополнительной заработной платы
  social: 0.302, // отчисления на социальное страхование
  machineShare: 0.7, // доля машинного времени
  powerKw: 0.35, // Мпр, кВт — рабочая станция с монитором
  tariff: 5.17, // руб./кВт·ч, Астраханская область, 2026 г.
  equipment: 150000, // Соб, руб.
  serviceLife: 5, // Тн, лет
  repairRate: 5, // Нр ремонта, %
  overhead: 0.3, // накладные расходы от Зр
  // экономия
  salaryStaff: 74338, // ЗПи, руб./мес. — средняя начисленная зарплата по Астраханской области, май 2026 г.
  alpha: 1.302,
  operations: [
    // [операция, вид, годовой объём, ед., ч базовый, ч новый]
    ['Подготовка окружения и развёртывание новой игры', 'ввод и корректировка', 24, 'игр', 8, 0.25],
    ['Развёртывание обновлений опубликованных игр', 'ввод и корректировка', 240, 'обновлений', 1.5, 0.1],
    ['Проверка игры модератором', 'поиск и обработка', 264, 'заявок', 4, 2.5],
    ['Переписка по заявке и поиск истории решений', 'поиск и обработка', 264, 'заявок', 1.5, 0.4],
    ['Запуск, перезапуск и журналы игровых серверов по запросам', 'поиск и обработка', 720, 'запросов', 0.75, 0.0625],
    ['Подготовка отчётов разработчикам', 'оформление и вывод', 720, 'отчётов', 0.25, 0.0167],
    ['Выдача и отзыв доступа участникам команд', 'ввод и корректировка', 120, 'обращений', 0.5, 0.05],
  ],
  // эксплуатация
  maintHours: 104, // Тмв, ч/год — 2 ч в неделю
  wd: 1.1, wn: 1.302,
  serverKw: 0.15, // доля мощности сервера, занятая системой
  hoursYear: 8760,
  programLife: 5, // Тс, лет
  En: 0.25,
};

function compute() {
  const days = IN.stages.reduce((s, x) => s + x[1], 0);
  const Tpr = days * 8;
  const Sch = (IN.salaryDev * 12) / IN.fundYear;
  const Zo = Sch * Tpr;
  const Zdop = Zo * IN.extraPay;
  const Osoc = (Zo + Zdop) * IN.social;
  const Zr = Zo + Zdop + Osoc;
  const Tm = Tpr * IN.machineShare;
  const Sen = IN.powerKw * Tm * IN.tariff;
  const Na = 100 / IN.serviceLife;
  const Ao = (Na * IN.equipment * Tm) / (100 * IN.fundYear);
  const Srem = (IN.repairRate * IN.equipment * Tm) / (100 * IN.fundYear);
  const Zop = 0;
  const Re = Sen + Ao + Srem + Zop;
  const Nr = Zr * IN.overhead;
  const C = Zr + Re + Nr;
  // экономия
  const ops = IN.operations.map(([name, kind, vol, unit, hb, hn]) => ({ name, kind, vol, unit, hb, hn, Tb: vol * hb, Tn: vol * hn }));
  const kinds = ['ввод и корректировка', 'поиск и обработка', 'оформление и вывод'];
  const byKind = kinds.map((k) => ({ kind: k, Tb: ops.filter((o) => o.kind === k).reduce((s, o) => s + o.Tb, 0), Tn: ops.filter((o) => o.kind === k).reduce((s, o) => s + o.Tn, 0) }));
  const Tb = ops.reduce((s, o) => s + o.Tb, 0);
  const Tn = ops.reduce((s, o) => s + o.Tn, 0);
  const dT = Tb - Tn;
  const S1 = (IN.salaryStaff * IN.alpha) / (22 * 8);
  const Ezp = dT * S1;
  const Em = 0;
  const Es = Ezp + Em;
  // капитальные вложения и эксплуатация
  const K = C;
  const S1base = IN.salaryStaff / (22 * 8);
  const Zop2 = S1base * IN.maintHours * IN.wd * IN.wn;
  const Ap = K / IN.programLife;
  const SenY = IN.serverKw * IN.hoursYear * IN.tariff;
  const Rexp = Zop2 + Ap + SenY;
  const Ef = Es;
  const Eg = Ef - Rexp - IN.En * K;
  const Tok = K / (Ef - Rexp);
  const Er = (Ef - Rexp) / K;
  return { IN, days, Tpr, Sch, Zo, Zdop, Osoc, Zr, Tm, Sen, Na, Ao, Srem, Zop, Re, Nr, C, ops, byKind, Tb, Tn, dT, S1, Ezp, Em, Es, K, S1base, Zop2, Ap, SenY, Rexp, Ef, Eg, Tok, Er };
}

/** Число в русской записи: пробел между разрядами, запятая перед дробной частью. */
function fmt(x, d = 2) {
  const s = Number(x).toFixed(d);
  const [i, f] = s.split('.');
  const ii = i.replace(/\B(?=(\d{3})+(?!\d))/g, ' ');
  return f ? ii + ',' + f : ii;
}

module.exports = { compute, fmt, r2 };

if (require.main === module) {
  const e = compute();
  for (const k of Object.keys(e)) if (typeof e[k] === 'number') console.log(k.padEnd(6), fmt(e[k]));
}
