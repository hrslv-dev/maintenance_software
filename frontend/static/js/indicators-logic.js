// Lógica pura dos indicadores (sem DOM e sem rede): período, meses e percentuais.
// Testada em tests/indicators-logic.test.mjs.

const MAX_MONTHS = 24;

/** "AAAA-MM" de um Date (mês local do aparelho; a API já conta em São Paulo). */
export function monthKey(date) {
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}`;
}

/** Período padrão: últimos 6 meses terminando no mês de ``now``. */
export function defaultPeriod(now) {
  const end = new Date(now.getFullYear(), now.getMonth(), 1);
  const start = new Date(end.getFullYear(), end.getMonth() - 5, 1);
  return { from: monthKey(start), to: monthKey(end) };
}

/** Lista de meses "AAAA-MM" do intervalo, inclusivo. Vazia se o intervalo for inválido. */
export function monthsBetween(from, to) {
  const [fy, fm] = from.split("-").map(Number);
  const [ty, tm] = to.split("-").map(Number);
  const months = (ty - fy) * 12 + (tm - fm) + 1;
  if (!Number.isFinite(months) || months < 1 || months > MAX_MONTHS) return [];
  const out = [];
  for (let i = 0; i < months; i += 1) {
    out.push(monthKey(new Date(fy, fm - 1 + i, 1)));
  }
  return out;
}

/** Garante uma linha por mês do período, com zeros onde não houve manutenção. */
export function fillMonths(points, from, to) {
  const byMonth = new Map(points.map((p) => [p.month, p]));
  return monthsBetween(from, to).map((month) => {
    const p = byMonth.get(month);
    return { month, corrective: p?.corrective ?? 0, preventive: p?.preventive ?? 0 };
  });
}

/** Percentual inteiro (0–100); 0 quando não há total. */
export function percent(part, total) {
  return total > 0 ? Math.round((part / total) * 100) : 0;
}

/** Largura de barra (0–100) relativa ao maior valor. */
export function barWidth(value, max) {
  return max > 0 ? Math.max(0, Math.round((value / max) * 100)) : 0;
}

/** Rótulo de subconjunto no padrão "Máquina › Subconjunto". */
export function subsetLabel(item) {
  return `${item.machine_name} › ${item.name}`;
}

/** Só os N primeiros itens; o restante fica para "ver todos". */
export function topN(items, n) {
  return { shown: items.slice(0, n), hidden: Math.max(0, items.length - n) };
}
