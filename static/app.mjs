import { parseISO, age, nextBirthday, group, GROUPS, beltRank } from "./logic.mjs";

const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => `&#${c.charCodeAt(0)};`);
const fmt = (d) => d.toLocaleDateString("de-AT", { day: "2-digit", month: "2-digit", year: "numeric" });
const fmtDM = (d) => d.toLocaleDateString("de-AT", { weekday: "short", day: "2-digit", month: "2-digit" });
const name = (m) => `${m.vorname ?? ""} ${m.nachname ?? ""}`.trim();
const wann = (days) => (days === 0 ? "heute" : days === 1 ? "morgen" : `in ${days} Tagen`);
const RANGES = { Minis: "unter 6", Kinder: "6–11", Jugendliche: "12–15", Erwachsene: "ab 16" };

let members = [];
let sort = { key: "geburtsdatum", dir: 1 };

// build.py embeds the data as <script id="daten">; ages are computed when the page opens.
function load() {
  const el = $("daten");
  if (!el) {
    $("fehler").textContent = "Keine Daten eingebettet. Bitte die Seite mit build.py erzeugen und dist/index.html öffnen.";
    $("fehler").hidden = false;
    return;
  }
  const data = JSON.parse(el.textContent);
  const today = new Date();
  members = data.mitglieder.map((m) => {
    const b = parseISO(m.geburtsdatum);
    return b ? { ...m, b, alter: age(b, today), next: nextBirthday(b, today) } : { ...m, b: null, alter: null, next: null };
  });
  $("quelle").textContent = `Stand: ${data.erstellt} · Quelle: ${data.quelle} · ${members.length} aktive Mitglieder`;
  render();
}

const withDate = () => members.filter((m) => m.b);
const upcoming = () => withDate().sort((a, b) => a.next.days - b.next.days);

function render() {
  renderHero();
  renderStats();
  renderGroups();
  renderLists();
  renderBelts();
  renderTable();
}

function renderHero() {
  const list = upcoming();
  if (!list.length) return ($("hero").innerHTML = "<p class='hero__info'>Keine Geburtsdaten vorhanden.</p>");
  const first = list.filter((m) => m.next.days === list[0].next.days);
  $("hero").innerHTML = first.map((m) => `
    <p class="hero__name">${esc(name(m))}</p>
    <p class="hero__info"><strong>${wann(m.next.days)}</strong>, ${fmtDM(m.next.date)} · wird <strong>${m.next.turns}</strong> · ${esc(m.guertel ?? "kein Gürtel eingetragen")}</p>`).join("");
}

function renderStats() {
  const ds = withDate();
  const avg = ds.length ? ds.reduce((s, m) => s + m.alter, 0) / ds.length : 0;
  const thisMonth = ds.filter((m) => m.b.m === new Date().getMonth() + 1).length;
  const male = members.filter((m) => m.maennlich === true).length;
  const female = members.filter((m) => m.maennlich === false).length;
  const tiles = [
    ["Aktive Mitglieder", members.length],
    ["Durchschnittsalter", avg.toLocaleString("de-AT", { maximumFractionDigits: 1 })],
    ["Geburtstage diesen Monat", thisMonth],
    ["Männlich / weiblich", `${male} / ${female}`],
  ];
  $("stats").innerHTML = tiles.map(([l, v]) => `<div class="stat"><p class="kicker">${l}</p><span class="stat__value">${v}</span></div>`).join("");
}

function bars(rows) {
  const max = Math.max(1, ...rows.map((r) => r.n));
  return `<dl class="bars">${rows.map((r) => `
    <dt title="${esc(r.tip)}">${r.label}</dt>
    <dd title="${esc(r.tip)}"><span class="bar" style="width:${(r.n / max) * 100}%"></span></dd>
    <dd class="val">${r.n}</dd>`).join("")}</dl>`;
}

function renderGroups() {
  const ds = withDate();
  $("gruppen").innerHTML = bars(GROUPS.map((g) => {
    const inG = ds.filter((m) => group(m.alter) === g);
    const mm = inG.filter((m) => m.maennlich === true).length;
    return { label: `${g} <span>${RANGES[g]}</span>`, n: inG.length, tip: `${g}: ${inG.length} (${mm} m, ${inG.length - mm} w)` };
  }));
}

function list(el, items, empty) {
  $(el).innerHTML = items.length ? items.join("") : `<li class="leer">${empty}</li>`;
}

function renderLists() {
  const up = upcoming();
  list("bald", up.filter((m) => m.next.days <= 30).map((m) =>
    `<li><span>${esc(name(m))} <span class="wann">wird ${m.next.turns}</span></span><span class="wann">${fmtDM(m.next.date)} · ${wann(m.next.days)}</span></li>`),
    "Keine Geburtstage in den nächsten 30 Tagen.");
  list("wechsel", up.filter((m) => m.next.days <= 90 && group(m.next.turns) !== group(m.alter)).map((m) =>
    `<li><span>${esc(name(m))} <span class="wann">${group(m.alter)} → ${group(m.next.turns)}</span></span><span class="wann">${fmtDM(m.next.date)}</span></li>`),
    "Niemand wechselt in den nächsten 90 Tagen die Gruppe.");
  list("rund", up.filter((m) => m.next.turns === 18 || m.next.turns % 10 === 0).map((m) =>
    `<li><span>${esc(name(m))} <span class="wann">wird ${m.next.turns}</span></span><span class="wann">${fmt(m.next.date)}</span></li>`),
    "Keine runden Geburtstage in den nächsten 12 Monaten.");
}

function renderBelts() {
  const counts = new Map();
  for (const m of members) counts.set(m.guertel ?? "", (counts.get(m.guertel ?? "") ?? 0) + 1);
  // ascending, "no belt recorded" first
  const rows = [...counts].sort((a, b) => beltRank(a[0]) - beltRank(b[0])).map(([belt, n]) => ({
    label: belt ? esc(belt) : "<span>kein Gürtel eingetragen</span>", n, tip: `${belt || "kein Gürtel eingetragen"}: ${n}`,
  }));
  $("guertel").innerHTML = bars(rows);
}

const sorters = {
  vorname: (a, b) => (a.vorname ?? "").localeCompare(b.vorname ?? "", "de"),
  nachname: (a, b) => (a.nachname ?? "").localeCompare(b.nachname ?? "", "de"),
  // calendar order (day/month); the year is already covered by the age column.
  geburtsdatum: (a, b) => a.b.m - b.b.m || a.b.d - b.b.d || a.b.y - b.b.y,
  alter: (a, b) => a.alter - b.alter,
};

function renderTable() {
  const { key, dir } = sort;
  const needsDate = key === "geburtsdatum" || key === "alter";
  const rows = [...members].sort((a, b) => {
    if (needsDate && !a.b !== !b.b) return a.b ? -1 : 1; // rows without a date always go last
    return needsDate && !a.b ? 0 : dir * sorters[key](a, b) || sorters.nachname(a, b);
  });
  const minDays = Math.min(...withDate().map((m) => m.next.days));

  $("rows").innerHTML = rows.map((m) => {
    const isNext = m.next && m.next.days === minDays;
    return `<tr tabindex="-1" title="Gürtel: ${esc(m.guertel ?? "kein Gürtel eingetragen")}"${isNext ? ' class="is-next" aria-current="true"' : ""}>
      <td>${esc(m.vorname)}</td>
      <td>${esc(m.nachname)}</td>
      <td>${m.b ? fmt(new Date(m.b.y, m.b.m - 1, m.b.d)) : "–"}${isNext ? `<span class="zen-badge zen-badge--ink">${wann(m.next.days)}</span>` : ""}</td>
      <td class="num">${m.alter ?? "–"}</td>
    </tr>`;
  }).join("");

  document.querySelectorAll("thead th").forEach((th) => {
    th.setAttribute("aria-sort", th.querySelector("button").dataset.key === key ? (dir > 0 ? "ascending" : "descending") : "none");
  });
  focusNext();
}

// Always focus the next birthday: scroll it to the middle of the table and focus it.
function focusNext() {
  const row = document.querySelector("#rows tr.is-next");
  if (!row) return;
  const box = $("scroll");
  box.scrollTop = row.offsetTop - box.clientHeight / 2 + row.offsetHeight / 2;
  row.focus({ preventScroll: true });
}

document.querySelector("thead").addEventListener("click", (e) => {
  const key = e.target.closest("button")?.dataset.key;
  if (!key) return;
  sort = { key, dir: sort.key === key ? -sort.dir : 1 };
  renderTable();
});
load();
