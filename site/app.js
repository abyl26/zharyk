"use strict";

// ---- Сверка адреса: та же логика, что в zharyk/match.py ----
const KAZ = { "ә": "а", "ғ": "г", "қ": "к", "ң": "н", "ө": "о", "ұ": "у", "ү": "у", "һ": "х", "і": "и", "ё": "е" };
const STOP = new Set([
  "ул", "улица", "пр", "пр-т", "проспект", "мкр", "м-он", "мкрн", "микрорайон", "д", "дом",
  "пер", "переулок", "г", "город", "алматы", "кв", "квартира", "уг", "угол", "р-н", "район",
  "к", "корпус", "с", "т", "тупик", "бульвар", "б-р", "шоссе", "трасса",
  "көшесі", "кошеси", "даңғылы", "дангылы", "ш", "ы", "ж",
]);
const DISTRICTS = /(айгерим|самал|орбита|аксай|алмагуль|таугуль|жетысу|коктем|калкаман|шугыла|мамыр|тастак|кулагер|нурлытау|акбулак|зердели|алатау|курылысшы|кокжиек)[\s-]*(\d)/g;

function norm(text) {
  return text.toLowerCase().replace(/[әғқңөұүһіё]/g, (c) => KAZ[c]);
}
function words(text) {
  const t = norm(text).replace(DISTRICTS, "$1$2").replace(/([a-zа-я])-(\d)/g, "$1$2");
  return (t.match(/[a-zа-я0-9]+/g) || []).filter((w) => !STOP.has(w));
}
function stem(w) {
  if (/^\d+$/.test(w)) return w;
  const s = w.replace(/[аяйыиоеуьъ]+$/, "");
  return s.length >= 2 ? s : w;
}
function queryStems(q) {
  return words(q).filter((w) => !/^\d+$/.test(w) && w.length >= 3).map(stem);
}
function matches(qs, outage) {
  return qs.length > 0 && qs.every((s) => outage.stems.includes(s));
}

// ---- Тексты на трёх языках ----
const I18N = {
  ru: {
    title: "Отключение света в Алматы по улице — график на неделю | Жарық",
    logo: "жарық", h1: "Когда отключат свет на моей улице?",
    lead: "Плановые отключения света в Алматы на эту и следующую неделю. Напишите улицу или микрорайон — покажем дни без света.",
    label: "Улица или микрорайон", ph: "Абая или Айгерим-1", check: "Проверить",
    hint: "Номер дома не нужен: найдём все строки графика с вашей улицей. Адрес запоминается на этом устройстве.",
    botText: "Хотите, чтобы предупреждали заранее? Telegram-бот пишет накануне в 19:00 и утром в день отключения.",
    botBtn: "Открыть бота в Telegram",
    allH: "Все плановые отключения", allHint: "По дням. Нажмите на день, чтобы открыть список улиц.",
    src: "Данные:", srcName: "график АО «Алатау Жарық Компаниясы»", upd: "Обновлено",
    foot2: "Работы могут перенести или провести без отключения. Номер дома не проверяем: если ваша улица в списке, посмотрите полный текст строки.",
    foot3: "Аварии и вопросы: контакт-центр АЖК", made: "Жарық делает", author: "Абылай",
    family: "Ещё проект:", arzan: "Арзан — самый дешёвый тариф связи и домашний интернет",
    waiting: "Напишите улицу — здесь появится ответ и неделя: тёмное окно значит день без света.",
    short: "Напишите название улицы или микрорайона, например «Абая» или «Айгерим-1».",
    yes1: "По «{q}» в графике есть отключение.", yesN: "По «{q}» в графике есть отключения: {n}.",
    no: "По «{q}» плановых отключений в графике нет.",
    legend: "Ближайшие 7 дней. Тёмное окно — день с отключением.", offSr: " — отключение",
    noneAll: "В опубликованном графике больше нет плановых отключений.",
    loadErr: "Не удалось загрузить график. Проверьте интернет и обновите страницу.",
    today: "Сегодня", tomorrow: "Завтра", at: "в",
    days: ["Вс", "Пн", "Вт", "Ср", "Чт", "Пт", "Сб"],
    weekdays: ["Воскресенье", "Понедельник", "Вторник", "Среда", "Четверг", "Пятница", "Суббота"],
    months: ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"],
  },
  kk: {
    title: "Алматыда көше бойынша жарық өшіру — апталық кесте | Жарық",
    logo: "жарық", h1: "Менің көшемде жарық қашан өшеді?",
    lead: "Алматыдағы осы және келесі аптадағы жоспарлы жарық өшіру. Көшені не шағын ауданды жазыңыз — жарықсыз күндерді көрсетеміз.",
    label: "Көше немесе шағын аудан", ph: "Абай немесе Айгерім-1", check: "Тексеру",
    hint: "Үй нөмірі керек емес: кестеден көшеңіз бар барлық жолды табамыз. Мекенжай осы құрылғыда сақталады.",
    botText: "Алдын ала ескерту керек пе? Telegram-бот өшіру алдындағы күні 19:00-де және сол күні таңертең жазады.",
    botBtn: "Telegram-ботты ашу",
    allH: "Барлық жоспарлы өшірулер", allHint: "Күндер бойынша. Көшелер тізімін ашу үшін күнді басыңыз.",
    src: "Дерек көзі:", srcName: "«Алатау Жарық Компаниясы» АҚ кестесі", upd: "Жаңартылды",
    foot2: "Жұмыстар кейінге шегерілуі немесе өшірусіз өтуі мүмкін. Үй нөмірін тексермейміз: көшеңіз тізімде болса, жолдың толық мәтінін қараңыз.",
    foot3: "Апат пен сұрақтар: АЖК байланыс орталығы", made: "Жарық жобасын жасаған —", author: "Абылай",
    family: "Тағы бір жоба:", arzan: "Арзан — ең арзан байланыс тарифі мен үй интернеті",
    waiting: "Көшені жазыңыз — мұнда жауап пен апта шығады: қараңғы терезе — жарықсыз күн.",
    short: "Көшенің не шағын ауданның атын жазыңыз, мысалы «Абай» немесе «Айгерім-1».",
    yes1: "«{q}» бойынша кестеде өшіру бар.", yesN: "«{q}» бойынша кестеде өшірулер бар: {n}.",
    no: "«{q}» бойынша кестеде жоспарлы өшіру жоқ.",
    legend: "Алдағы 7 күн. Қараңғы терезе — өшіру болатын күн.", offSr: " — өшіру",
    noneAll: "Жарияланған кестеде жоспарлы өшіру енді жоқ.",
    loadErr: "Кестені жүктеу мүмкін болмады. Интернетті тексеріп, бетті жаңартыңыз.",
    today: "Бүгін", tomorrow: "Ертең", at: "",
    days: ["Жс", "Дс", "Сс", "Ср", "Бс", "Жм", "Сн"],
    weekdays: ["Жексенбі", "Дүйсенбі", "Сейсенбі", "Сәрсенбі", "Бейсенбі", "Жұма", "Сенбі"],
    months: ["қаңтар", "ақпан", "наурыз", "сәуір", "мамыр", "маусым", "шілде", "тамыз", "қыркүйек", "қазан", "қараша", "желтоқсан"],
  },
  en: {
    title: "Almaty power outages by street — weekly schedule | Zharyq",
    logo: "zharyq", h1: "When will the power go off on my street?",
    lead: "Planned power outages in Almaty this week and next. Type your street or district and we will show the days without power.",
    label: "Street or district", ph: "Abay or Aigerim-1", check: "Check",
    hint: "No house number needed: we find every schedule line with your street. The address is saved on this device.",
    botText: "Want a warning in advance? The Telegram bot writes the evening before at 19:00 and on the morning of the outage.",
    botBtn: "Open the Telegram bot",
    allH: "All planned outages", allHint: "By day. Tap a day to see the streets.",
    src: "Source:", srcName: "Alatau Zharyq Company schedule", upd: "Updated",
    foot2: "Work may be postponed or done without an outage. We don't check house numbers: if your street is listed, read the full line.",
    foot3: "Emergencies and questions: AZhK contact centre", made: "Zharyq is made by", author: "Abylai",
    family: "Another project:", arzan: "Arzan — the cheapest mobile plan and home internet",
    waiting: "Type a street and the answer appears here, with the week: a dark window means a day without power.",
    short: "Type a street or district name, for example “Abay” or “Aigerim-1”.",
    yes1: "There is an outage for “{q}” in the schedule.", yesN: "Outages for “{q}” in the schedule: {n}.",
    no: "No planned outages for “{q}” in the schedule.",
    legend: "Next 7 days. A dark window is a day with an outage.", offSr: ": outage",
    noneAll: "The published schedule has no more planned outages.",
    loadErr: "Could not load the schedule. Check your internet and reload the page.",
    today: "Today", tomorrow: "Tomorrow", at: "at",
    days: ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"],
    weekdays: ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
    months: ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"],
  },
};
let lang = "ru";
const T = (k, v = {}) => {
  const s = I18N[lang][k] ?? I18N.ru[k];
  return typeof s === "string" ? s.replace(/\{(\w+)\}/g, (_, x) => v[x] ?? "") : s;
};

// ---- Вывод ----
function parseDay(iso) { const [y, m, d] = iso.split("-").map(Number); return new Date(y, m - 1, d); }
function isoDay(dt) { return `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, "0")}-${String(dt.getDate()).padStart(2, "0")}`; }
function almatyToday() {
  // день по времени Алматы (UTC+5), а не по часам телефона в другом поясе
  const now = new Date(Date.now() + (new Date().getTimezoneOffset() + 300) * 60000);
  return new Date(now.getFullYear(), now.getMonth(), now.getDate());
}
function dateText(d) {
  const m = T("months")[d.getMonth()];
  return lang === "en" ? `${m} ${d.getDate()}` : `${d.getDate()} ${m}`;
}
function dayTitle(iso, today) {
  const d = parseDay(iso);
  const diff = Math.round((d - today) / 86400000);
  const head = diff === 0 ? T("today") : diff === 1 ? T("tomorrow") : T("weekdays")[d.getDay()];
  return `${head}, ${dateText(d)}`;
}
function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }
function highlight(place, qs) {
  if (!qs.length) return esc(place);
  return place.split(/([A-Za-zА-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІі0-9]+)/).map((part, i) =>
    i % 2 && qs.includes(stem(norm(part))) ? `<mark>${esc(part)}</mark>` : esc(part)).join("");
}
function itemHtml(o, qs) {
  return `<div class="item"><span class="time">${esc(o.time.replace("-", "–"))}</span><span class="unit">${esc(o.unit)}</span><p>${highlight(o.place, qs)}</p></div>`;
}
function groupByDay(list) {
  const map = new Map();
  for (const o of list) { if (!map.has(o.day)) map.set(o.day, []); map.get(o.day).push(o); }
  return map;
}

let DATA = null;
let lastQuery = "";

function showResult(query) {
  lastQuery = query;
  const box = document.getElementById("result");
  box.dataset.empty = T("waiting");
  const qs = queryStems(query);
  if (!query.trim() || !DATA) { box.innerHTML = ""; return; }
  if (!qs.length) { box.innerHTML = `<p class="empty">${esc(T("short"))}</p>`; return; }
  const today = almatyToday();
  const found = DATA.outages.filter((o) => o.day >= isoDay(today) && matches(qs, o));
  const offDays = new Set(found.map((o) => o.day));
  let windows = "";
  for (let i = 0; i < 7; i++) {
    const d = new Date(today); d.setDate(today.getDate() + i);
    const off = offDays.has(isoDay(d));
    windows += `<li><span class="win${off ? " off" : ""}" aria-hidden="true"></span><span>${T("days")[d.getDay()]} ${d.getDate()}</span>` +
      `<span class="sr">${off ? T("offSr") : ""}</span></li>`;
  }
  const q = query.trim();
  const verdict = found.length ? (found.length === 1 ? T("yes1", { q }) : T("yesN", { q, n: found.length })) : T("no", { q });
  let list = "";
  for (const [day, items] of groupByDay(found)) {
    list += `<div class="day"><h3>${esc(dayTitle(day, today))}</h3>${items.map((o) => itemHtml(o, qs)).join("")}</div>`;
  }
  box.innerHTML = `<article class="answer ${found.length ? "off" : "ok"}"><p class="verdict">${esc(verdict)}</p>` +
    `<ul class="windows" aria-label="${esc(T("legend"))}">${windows}</ul><p class="legend">${esc(T("legend"))}</p>${list}</article>`;
}

function showAll() {
  const today = isoDay(almatyToday());
  const upcoming = DATA.outages.filter((o) => o.day >= today);
  const days = document.getElementById("days");
  if (!upcoming.length) { days.innerHTML = `<p class="empty">${esc(T("noneAll"))}</p>`; return; }
  let html = "";
  for (const [day, items] of groupByDay(upcoming)) {
    html += `<details><summary>${esc(dayTitle(day, almatyToday()))}<span class="count">${items.length}</span></summary>${items.map((o) => itemHtml(o, [])).join("")}</details>`;
  }
  days.innerHTML = html;
}

function showUpdated() {
  if (!DATA) return;
  const up = new Date(DATA.updated);
  const hm = `${String(up.getHours()).padStart(2, "0")}:${String(up.getMinutes()).padStart(2, "0")}`;
  document.getElementById("updated").textContent = `${dateText(up)} ${T("at")} ${hm}`.replace("  ", " ");
}

function applyLang(l) {
  lang = I18N[l] ? l : "ru";
  document.documentElement.lang = lang;
  document.title = T("title");
  for (const el of document.querySelectorAll("[data-i18n]")) el.textContent = T(el.dataset.i18n);
  for (const el of document.querySelectorAll("[data-i18n-ph]")) el.placeholder = T(el.dataset.i18nPh);
  for (const b of document.querySelectorAll("[data-lang]")) b.setAttribute("aria-pressed", String(b.dataset.lang === lang));
  if (DATA) { showAll(); showUpdated(); }
  showResult(lastQuery);
}

async function init() {
  let saved = null;
  try { saved = localStorage.getItem("lang"); } catch (e) {}
  applyLang(new URLSearchParams(location.search).get("lang") || saved || "ru");
  for (const b of document.querySelectorAll("[data-lang]")) {
    b.addEventListener("click", () => {
      try { localStorage.setItem("lang", b.dataset.lang); } catch (e) {}
      const url = new URL(location.href);
      url.searchParams.set("lang", b.dataset.lang);
      history.replaceState(null, "", url);
      applyLang(b.dataset.lang);
    });
  }
  const input = document.getElementById("q");
  const q0 = new URLSearchParams(location.search).get("q") || localStorage.getItem("zharyk-q") || "";
  input.value = q0;
  lastQuery = q0;
  document.getElementById("search").addEventListener("submit", (e) => {
    e.preventDefault();
    localStorage.setItem("zharyk-q", input.value.trim());
    showResult(input.value);
  });
  const res = await fetch("data.json", { cache: "no-cache" });
  DATA = await res.json();
  showUpdated();
  showAll();
  showResult(q0);
}

if (typeof document !== "undefined") {
  init().catch(() => {
    document.getElementById("result").innerHTML = `<p class="empty">${esc(T("loadErr"))}</p>`;
  });
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
} else {
  module.exports = { queryStems, words, stem };
}
