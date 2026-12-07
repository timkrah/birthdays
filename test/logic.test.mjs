// node --test test/
import { test } from "node:test";
import assert from "node:assert/strict";
import { parseISO, age, nextBirthday, group, beltRank } from "../static/logic.mjs";

const day = (s) => { const { y, m, d } = parseISO(s); return new Date(y, m - 1, d, 15, 30); };

test("age changes on the birthday itself", () => {
  const b = parseISO("2010-12-08");
  assert.equal(age(b, day("2026-12-07")), 15);
  assert.equal(age(b, day("2026-12-08")), 16);
});

test("next birthday: today counts, otherwise next year", () => {
  assert.deepEqual(
    [nextBirthday(parseISO("2000-12-07"), day("2026-12-07")).days, nextBirthday(parseISO("2000-12-07"), day("2026-12-07")).turns],
    [0, 26]);
  const n = nextBirthday(parseISO("2000-01-03"), day("2026-12-07"));
  assert.equal(n.date.getFullYear(), 2027);
  assert.equal(n.days, 27);
  assert.equal(n.turns, 27);
});

test("Feb 29 falls on Feb 28 in non-leap years", () => {
  const b = parseISO("2008-02-29");
  assert.equal(nextBirthday(b, day("2027-02-01")).date.getDate(), 28);
  assert.equal(age(b, day("2027-02-28")), 19);
  assert.equal(nextBirthday(b, day("2028-02-01")).date.getDate(), 29);
});

test("age group boundaries", () => {
  assert.deepEqual([5, 6, 11, 12, 15, 16].map(group),
    ["Minis", "Kinder", "Kinder", "Jugendliche", "Jugendliche", "Erwachsene"]);
});

test("belt order as defined by the dojo (ascending)", () => {
  const order = [null, "10. Kup", "10.1 Kup", "9. Kup", "9.1 Kup", "9.2 Kup", "8. Kup", "8.1 Kup", "7. Kup", "6. Kup",
    "5. Kup", "4. Kup", "3. Kup", "2. Kup", "1. Kup", "1. Dan", "2. Dan", "3. Dan", "4. Dan", "5. Dan", "6. Dan"]
    .map((g) => g && `x Gurt, ${g}`);
  const ranks = order.map(beltRank);
  for (let i = 1; i < ranks.length; i++) assert.ok(ranks[i - 1] < ranks[i], `${order[i - 1]} < ${order[i]}`);
});
