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

// ---- Вывод ----
const DAYS = ["Вс", "Пн", "Вт", "Ср", "Чт", "Пт", "Сб"];
const WEEKDAYS = ["воскресенье", "понедельник", "вторник", "среда", "четверг", "пятница", "суббота"];
const MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"];

function parseDay(iso) { const [y, m, d] = iso.split("-").map(Number); return new Date(y, m - 1, d); }
function isoDay(dt) { return `${dt.getFullYear()}-${String(dt.getMonth() + 1).padStart(2, "0")}-${String(dt.getDate()).padStart(2, "0")}`; }
function almatyToday() {
  // день по времени Алматы (UTC+5), а не по часам телефона в другом поясе
  const now = new Date(Date.now() + (new Date().getTimezoneOffset() + 300) * 60000);
  return new Date(now.getFullYear(), now.getMonth(), now.getDate());
}
function dayTitle(iso, today) {
  const d = parseDay(iso);
  const diff = Math.round((d - today) / 86400000);
  const base = `${d.getDate()} ${MONTHS[d.getMonth()]}`;
  if (diff === 0) return `Сегодня, ${base}`;
  if (diff === 1) return `Завтра, ${base}`;
  return `${WEEKDAYS[d.getDay()][0].toUpperCase()}${WEEKDAYS[d.getDay()].slice(1)}, ${base}`;
}
function esc(s) { return s.replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c])); }
function highlight(place, qs) {
  if (!qs.length) return esc(place);
  return place.split(/([A-Za-zА-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІі0-9]+)/).map((part, i) =>
    i % 2 && qs.includes(stem(norm(part))) ? `<mark>${esc(part)}</mark>` : esc(part)).join("");
}
function itemHtml(o, qs) {
  return `<div class="item"><span class="time">${esc(o.time.replace("-", "–"))}</span> <span class="unit">${esc(o.unit)}</span><p>${highlight(o.place, qs)}</p></div>`;
}
function groupByDay(list) {
  const map = new Map();
  for (const o of list) { if (!map.has(o.day)) map.set(o.day, []); map.get(o.day).push(o); }
  return map;
}

let DATA = null;

function showResult(query) {
  const box = document.getElementById("result");
  const qs = queryStems(query);
  if (!query.trim()) { box.innerHTML = ""; return; }
  if (!qs.length) {
    box.innerHTML = `<p class="empty">Напишите название улицы или микрорайона, например «Абая» или «Айгерим-1».</p>`;
    return;
  }
  const today = almatyToday();
  const found = DATA.outages.filter((o) => o.day >= isoDay(today) && matches(qs, o));
  const offDays = new Set(found.map((o) => o.day));
  let windows = "";
  for (let i = 0; i < 7; i++) {
    const d = new Date(today); d.setDate(today.getDate() + i);
    const off = offDays.has(isoDay(d));
    windows += `<li><span class="win${off ? " off" : ""}" aria-hidden="true"></span><span>${DAYS[d.getDay()]} ${d.getDate()}</span>` +
      `<span class="sr">${off ? " — отключение" : ""}</span></li>`;
  }
  const verdict = found.length
    ? `По «${esc(query.trim())}» в графике ${found.length === 1 ? "есть отключение" : `есть отключения: ${found.length}`}.`
    : `По «${esc(query.trim())}» плановых отключений в графике нет.`;
  let list = "";
  for (const [day, items] of groupByDay(found)) {
    list += `<div class="day"><h3>${dayTitle(day, today)}</h3>${items.map((o) => itemHtml(o, qs)).join("")}</div>`;
  }
  box.innerHTML = `<p class="verdict">${verdict}</p><ul class="windows" aria-label="Ближайшие 7 дней">${windows}</ul>${list}`;
}

function showAll() {
  const today = isoDay(almatyToday());
  const upcoming = DATA.outages.filter((o) => o.day >= today);
  const days = document.getElementById("days");
  if (!upcoming.length) { days.innerHTML = `<p class="empty">В опубликованном графике больше нет плановых отключений.</p>`; return; }
  let html = "";
  for (const [day, items] of groupByDay(upcoming)) {
    html += `<details><summary>${dayTitle(day, almatyToday())}<span class="count">${items.length}</span></summary>${items.map((o) => itemHtml(o, [])).join("")}</details>`;
  }
  days.innerHTML = html;
}

async function init() {
  const res = await fetch("data.json", { cache: "no-cache" });
  DATA = await res.json();
  const up = new Date(DATA.updated);
  document.getElementById("updated").textContent =
    `${up.getDate()} ${MONTHS[up.getMonth()]} в ${String(up.getHours()).padStart(2, "0")}:${String(up.getMinutes()).padStart(2, "0")}`;
  showAll();
  const input = document.getElementById("q");
  const saved = new URLSearchParams(location.search).get("q") || localStorage.getItem("zharyk-q") || "";
  input.value = saved;
  showResult(saved);
  document.getElementById("search").addEventListener("submit", (e) => {
    e.preventDefault();
    localStorage.setItem("zharyk-q", input.value.trim());
    showResult(input.value);
  });
}

if (typeof document !== "undefined") {
  init().catch(() => {
    document.getElementById("result").innerHTML = `<p class="empty">Не удалось загрузить график. Проверьте интернет и обновите страницу.</p>`;
  });
  if ("serviceWorker" in navigator) navigator.serviceWorker.register("sw.js");
} else {
  module.exports = { queryStems, words, stem };
}
