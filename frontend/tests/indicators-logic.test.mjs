import { test } from "node:test";
import assert from "node:assert/strict";
import {
  barWidth, defaultPeriod, fillMonths, monthsBetween, percent, subsetLabel, topN,
} from "../static/js/indicators-logic.js";

test("default period is the last six months ending in the current month", () => {
  assert.deepEqual(defaultPeriod(new Date(2026, 11, 10)), { from: "2026-07", to: "2026-12" });
  assert.deepEqual(defaultPeriod(new Date(2026, 0, 15)), { from: "2025-08", to: "2026-01" });
});

test("monthsBetween is inclusive across years and rejects bad ranges", () => {
  assert.deepEqual(monthsBetween("2026-11", "2027-02"), ["2026-11", "2026-12", "2027-01", "2027-02"]);
  assert.deepEqual(monthsBetween("2026-11", "2026-11"), ["2026-11"]);
  assert.deepEqual(monthsBetween("2026-11", "2026-10"), []);
  assert.deepEqual(monthsBetween("2024-01", "2026-01"), []); // mais de 24 meses
});

test("fillMonths adds zero rows for months without maintenance", () => {
  const rows = fillMonths([{ month: "2026-10", corrective: 1, preventive: 0 }], "2026-10", "2026-12");
  assert.deepEqual(rows, [
    { month: "2026-10", corrective: 1, preventive: 0 },
    { month: "2026-11", corrective: 0, preventive: 0 },
    { month: "2026-12", corrective: 0, preventive: 0 },
  ]);
});

test("percent and bar width handle zero totals", () => {
  assert.equal(percent(1, 3), 33);
  assert.equal(percent(0, 0), 0);
  assert.equal(barWidth(5, 10), 50);
  assert.equal(barWidth(0, 0), 0);
});

test("subset label uses the machine › subset pattern and topN reports hidden items", () => {
  assert.equal(subsetLabel({ machine_name: "Nova Bloc", name: "Motor" }), "Nova Bloc › Motor");
  const { shown, hidden } = topN([1, 2, 3, 4], 2);
  assert.deepEqual(shown, [1, 2]);
  assert.equal(hidden, 2);
});
