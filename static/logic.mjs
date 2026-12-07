// Pure date logic without DOM, so it can be tested (test/logic.test.mjs).

const DAY = 86400000;

export function parseISO(iso) {
  if (!iso) return null;
  const [y, m, d] = iso.split("-").map(Number);
  return { y, m, d };
}

const isLeap = (y) => (y % 4 === 0 && y % 100 !== 0) || y % 400 === 0;

// People born on Feb 29 celebrate on Feb 28 in non-leap years.
function birthdayIn(b, year) {
  const d = b.m === 2 && b.d === 29 && !isLeap(year) ? 28 : b.d;
  return new Date(year, b.m - 1, d);
}

const midnight = (t) => new Date(t.getFullYear(), t.getMonth(), t.getDate());

export function age(b, today) {
  const t = midnight(today);
  const a = t.getFullYear() - b.y;
  return t < birthdayIn(b, t.getFullYear()) ? a - 1 : a;
}

// Next birthday from today on (today counts).
export function nextBirthday(b, today) {
  const t = midnight(today);
  let next = birthdayIn(b, t.getFullYear());
  if (next < t) next = birthdayIn(b, t.getFullYear() + 1);
  return { date: next, days: Math.round((next - t) / DAY), turns: next.getFullYear() - b.y };
}

export function group(a) {
  if (a < 6) return "Minis";
  if (a < 12) return "Kinder";
  if (a < 16) return "Jugendliche";
  return "Erwachsene";
}
export const GROUPS = ["Minis", "Kinder", "Jugendliche", "Erwachsene"];

// Higher value = higher belt. "schwarz Gurt, 4. Dan" > "rot Gurt, 2. Kup" > "weiß Gurt, 10. Kup".
export function beltRank(belt) {
  const m = belt && belt.match(/([\d.]+)\.?\s*(Kup|Dan)/i);
  if (!m) return -1;
  const n = parseFloat(m[1]);
  if (m[2].toLowerCase() === "dan") return 100 + n;
  const whole = Math.floor(n); // 10.1 Kup (stripe) ranks above 10. Kup
  return 20 - whole + (n - whole);
}
