import { html, svg, nothing } from "lit";
import type { BasketPanel } from "./src";
import { rows, ratio, icon, retailer, type Row } from "./format";

const palette = ["#159b79", "#4273ae", "#df983d", "#896bb6", "#86cfb2", "#bb6170"];
function trend(p: BasketPanel, data: Row[], currency: string, key: string, period = "daily") {
  const points = data
    .slice()
    .reverse()
    .filter((r) => r[key] != null);
  if (!points.length) return p.t("empty");
  const values = points.map((r) => Number(r[key]));
  const max = Math.max(0, ...values) || 1,
    min = Math.min(0, ...values);
  const scale = (v: number) => (100 * (v - min)) / (max - min);
  const money = (v: unknown) => p.value(v, key, currency);
  return html`<section>
    <div class="line">
      <h3>${p.t(key === "receipts" ? "frequency" : "trend")}</h3>
      <small>${key === "receipts" ? p.t("receipts") : currency} · ${p.t(period)}</small>
    </div>
    <div class="plot">
      <div class="axis">
        ${[4, 3, 2, 1, 0].map(
          (n) =>
            html`<span
              >${new Intl.NumberFormat("pl-PL", { maximumFractionDigits: 2 }).format(
                (min + ((max - min) * n) / 4) / (key === "receipts" ? 1 : 100),
              )}</span
            >`,
        )}
      </div>
      <div class="bars">
        ${points.map((r, i) => {
          const text = p.date(r.period) + " · " + money(r[key]);
          return html`<button
            aria-label=${text}
            title=${text}
            @focus=${() => (p.hint = text)}
            @blur=${() => (p.hint = "")}
            @mouseenter=${() => (p.hint = text)}
            @mouseleave=${() => (p.hint = "")}
            @click=${() => {
              const start = new Date(String(r.period)),
                end = new Date(start);
              if (period === "weekly") end.setUTCDate(end.getUTCDate() + 6);
              p.navigate("receipts", {
                ...p.filters,
                start: String(r.period) < String(p.filters.start) ? p.filters.start : r.period,
                end:
                  end.toISOString().slice(0, 10) > String(p.filters.end)
                    ? p.filters.end
                    : end.toISOString().slice(0, 10),
                ...(currency ? { currency } : {}),
              });
            }}
          >
            <i
              style="height:${Math.abs(scale(values[i]) - scale(0))}%;position:absolute;bottom:${Math.min(
                scale(0),
                scale(values[i]),
              )}%;margin:0;left:0;right:0;margin-inline:auto;background:${values[i] < 0 ? "#bb6170" : ""}"
            ></i>
            ${i % Math.ceil(points.length / 5) === 0
              ? html`<small>${p.date(r.period).slice(0, 5)}</small>`
              : nothing}
          </button>`;
        })}
      </div>
    </div>
    <small style="min-height:18px;padding-top:8px"
      >${p.hint || [p.date(points[0].period), p.date(points.at(-1)?.period)].join(" – ")}</small
    >
  </section>`;
}
function breakdown(p: BasketPanel, data: Row[], currency: string, key: string) {
  const series = data.filter((r) => r.amount != null).slice(0, 6);
  const total = series.reduce((sum, r) => sum + Math.max(0, Number(r.amount)), 0);
  let start = 0;
  const name = (r: Row) => (key === "retailer" ? retailer(r.target) : p.lookup(key, r.target));
  return html`<section>
    <div class="line">
      <h3>${p.t(key === "retailer" ? "stores" : "by_category")}${data.length > 6 ? " · Top 6" : ""}</h3>
      <small>${currency}</small>
    </div>
    <div class="breakdown">
      ${total && series.every((r) => Number(r.amount) >= 0)
        ? html`<svg viewBox="0 0 120 120" aria-hidden="true">
            ${series.map((r, i) => {
              const fraction = (Number(r.amount) / total) * 100,
                offset = start;
              start += fraction;
              return svg`<circle cx="60" cy="60" r="48" transform="rotate(-90 60 60)" fill="none" stroke=${palette[i]} stroke-width="16" pathLength="100" stroke-dasharray="${fraction} ${100 - fraction}" stroke-dashoffset=${-offset} />`;
            })}
          </svg>`
        : nothing}
      <div class="legend">
        ${series.length
          ? series.map(
              (r, i) =>
                html`<button
                  class="row"
                  @click=${() =>
                    r.target
                      ? p.navigate("receipts", {
                          ...p.filters,
                          [key]: r.target,
                          ...(currency ? { currency } : {}),
                        })
                      : p.navigate("mapping", p.filters)}
                >
                  <span><i class="dot" style="background:${palette[i]}"></i>${name(r)}</span
                  ><strong>${p.value(r.amount, "amount", currency)}</strong>
                </button>`,
            )
          : p.t("empty")}
      </div>
    </div>
  </section>`;
}
export function receiptList(p: BasketPanel, data: Row[], compact = false) {
  const columns = ["date", "store_name", "account", "entries", "known_savings", "total", "receipt"];
  return data.length
    ? html`<div class="table responsive">
        <table>
          <thead>
            <tr>
              ${columns.map((c) => html`<th>${p.t(c)}</th>`)}
            </tr>
          </thead>
          <tbody>
            ${data.map(
              (r) =>
                html`<tr style="cursor:pointer" @click=${() => p.openReceipt(r)}>
                  ${[
                    p.date(r.purchased),
                    html`<b>${retailer(r.retailer)}</b><small>${r.store_name}</small>`,
                    r.account_name,
                    r.item_count ?? "—",
                    p.value(r.savings, "savings", String(r.currency ?? "")),
                    html`<b>${p.value(r.total, "total", String(r.currency ?? ""))}</b>${!r.complete
                        ? html`<small class="error">${p.t("incomplete")}</small>`
                        : nothing}`,
                    html`<button class="link">${p.t("receipt")}</button>`,
                  ].map(
                    (v, i) =>
                      html`<td
                        data-label=${(compact && i !== 3 && i !== 4 && i !== 5) || i === 6
                          ? ""
                          : p.t(columns[i])}
                      >
                        ${v}
                      </td>`,
                  )}
                </tr>`,
            )}
          </tbody>
        </table>
      </div>`
    : html`<p>${p.t("no_data")}</p>`;
}
export function dashboard(p: BasketPanel, result: Row) {
  const totals = rows(result.currency_totals),
    analytic = p.view === "analytics",
    up = (p.extra.upcoming as Row) ?? {};
  const header = (key: string, view: string) =>
    html`<div class="line">
      <h3>${p.t(key)}</h3>
      <button
        class="link"
        @click=${() =>
          p.navigate(
            view,
            ["receipts", "products", "prices"].includes(view) ? p.filters : {},
            key === "frequent" ? "frequent" : key === "impact" ? "highest" : "newest",
          )}
      >
        ${p.t("all")} →
      </button>
    </div>`;
  return html`${p.stale()
      ? html`<button class="link" @click=${() => p.navigate("accounts")}>${p.t("stale")} →</button>`
      : nothing}
    ${!totals.length ? html`<section>${p.t("no_data")}</section>` : nothing}
    ${totals.map((total) => {
      const c = String(total.currency ?? ""),
        subset = (k: string) => rows(result[k]).filter((r) => r.currency === total.currency);
      const period = subset("daily").length > 45 ? "weekly" : "daily";
      const change = subset("comparison")[0]?.change_percent;
      return html`${total.incomplete ||
        (total.known_totals !== undefined && total.known_totals !== total.receipts)
          ? html`<p class="error">${p.t("incomplete")} · ${c}</p>`
          : nothing}
        <div class="kpis">
          ${["actual_paid", "known_savings", "receipts", "average_basket"].map(
            (key, i) =>
              html`<button
                class="kpi"
                @click=${() => p.navigate("receipts", { ...p.filters, ...(c ? { currency: c } : {}) })}
              >
                <span>${p.t(key)}</span
                ><b class="symbol">${icon(["wallet", "coupons", "receipts", "shopping"][i])}</b
                ><strong>${p.value(total[key], key, c)}</strong> ${i === 0 && change != null
                  ? html`<small
                      >${ratio(change) > 0 ? "+" : ""}${ratio(change).toLocaleString("pl-PL", {
                        maximumFractionDigits: 1,
                      })}%
                      ${p.t("previous_window")}</small
                    >`
                  : nothing}
              </button>`,
          )}
        </div>
        <div class="grid">
          ${trend(p, subset(period), c, "actual_paid", period)}${breakdown(
            p,
            subset("category"),
            c,
            "category",
          )}
        </div>
        <div class="grid">
          ${analytic
            ? trend(p, subset(period), c, "receipts", period)
            : budgetCards(
                p,
                rows(p.extra.budgets).filter((r) => r.currency === total.currency),
              )}${breakdown(p, subset("retailer"), c, "retailer")}
        </div> `;
    })}
    ${!totals.length || analytic
      ? budgetCards(p, rows(p.extra.budgets))
      : rows(p.extra.budgets).some((b) => !totals.some((t) => t.currency === b.currency))
        ? budgetCards(
            p,
            rows(p.extra.budgets).filter((b) => !totals.some((t) => t.currency === b.currency)),
          )
        : nothing}
    <small>${p.t("info_lines")}</small>
    ${analytic
      ? html`<div class="grid">
            ${["frequent", "impact"].map(
              (key) =>
                html`<section>
                  ${header(key, "products")}${rows(p.extra[key]).map(
                    (row) =>
                      html`<button class="row" @click=${() => p.openProduct(row)}>
                        <span>${row.canonical_name || row.name}<small>${retailer(row.retailer)}</small></span
                        ><strong
                          >${key === "frequent"
                            ? (row.visits ?? row.occurrences)
                            : p.value(row.amount, "amount", String(row.currency ?? ""))}</strong
                        >
                      </button>`,
                  )}
                </section>`,
            )}
          </div>
          <section>
            ${header("price_index", "prices")}${p.table(p.indexResult, [
              "currency",
              "index",
              "coverage_percent",
              "comparable",
            ])}
            ${header("shrinkflation", "prices")}${p.shrinkage.length
              ? p.table(p.shrinkage, ["name", "status", "old_size", "new_size", "unit"])
              : p.t("insufficient_evidence")}
          </section>`
      : html`<section>${header("recent", "receipts")}${receiptList(p, rows(p.extra.recent), true)}</section>
          <div class="grid">
            ${["suggestions", "coupons"].map(
              (key) =>
                html`<section>
                  ${header(key === "coupons" ? "expires" : "upcoming", key)}
                  ${rows(up[key]).length
                    ? rows(up[key]).map(
                        (r) =>
                          html`<button
                            class="row"
                            @click=${() => {
                              if (r.account) p.account = String(r.account);
                              p.navigate(key);
                            }}
                          >
                            <span
                              >${r.title || r.name}<small
                                >${r.retailer ? retailer(r.retailer) : [r.quantity, r.unit].join(" ")}</small
                              ></span
                            >${p.date(r.end ?? r.predicted)}
                          </button>`,
                      )
                    : p.t("empty")}
                </section>`,
            )}
          </div>`}`;
}
function budgetCards(p: BasketPanel, data: Row[]) {
  return html`<section>
    <div class="line">
      <h3>${p.t("monthly_budget")}</h3>
      <button class="link" @click=${() => p.navigate("budgets")}>${p.t("budgets")} →</button>
    </div>
    ${data.length
      ? data.map((r) => {
          const money = (v: unknown) => p.value(v, "amount", String(r.currency)),
            pct = ratio(r.utilized_percent);
          return html`<div class="line">
              <span>${r.name}</span><b>${money(r.actual)} / ${money(r.amount)}</b>
            </div>
            <progress aria-label=${r.name} value=${Math.max(0, pct)} max="100"></progress>
            <div class="line">
              <small>${p.t("remaining")} · ${money(r.remaining)}</small
              ><b>${pct.toLocaleString("pl-PL", { maximumFractionDigits: 1 })}%</b>
            </div>
            <small
              >${p.t("forecast")} · ${money(r.forecast)} ${r.unknown_lines ? p.t("incomplete") : ""}</small
            >`;
        })
      : html`<button @click=${() => p.navigate("budgets")}>${p.t("no_budget")}</button>`}
  </section>`;
}
export function priceCharts(p: BasketPanel, series: Row[]) {
  const groups = new Map<string, Row[]>();
  for (const r of series) {
    const key = r.currency + " / " + String(r.unit);
    groups.set(key, [...(groups.get(key) ?? []), r]);
  }
  return [...groups].map(([key, items]) => {
    const points = items.flatMap((r) => rows(r.history)),
      dates = points.map((r) => Date.parse(String(r.date))),
      values = points.map((r) => ratio(r.price));
    if (!points.length) return nothing;
    const start = Math.min(...dates),
      end = Math.max(...dates),
      min = Math.min(...values),
      max = Math.max(...values);
    const x = (r: Row) =>
      start === end ? 300 : 10 + (580 * (Date.parse(String(r.date)) - start)) / (end - start);
    const y = (r: Row) => (max === min ? 80 : 150 - (140 * (ratio(r.price) - min)) / (max - min));
    return html`<section>
      <div class="line"><h3>${p.t("historical_prices")} · ${key}</h3></div>
      ${items.map(
        (r, i) =>
          html`<span
            ><i class="dot" style="background:${palette[i % 6]}"></i>${retailer(r.retailer)} · ${r.name}
            ${r.package_size ? [r.package_count, "×", r.package_size, r.package_unit].join(" ") : ""}
          </span>`,
      )}
      <small>${p.t("price_window")}</small>
      <div class="line">
        <small>${p.t("min")} · ${p.value(min, "price", String(items[0].currency))}</small
        ><small>${p.t("max")} · ${p.value(max, "price", String(items[0].currency))}</small>
      </div>
      <svg class="pricechart" viewBox="0 0 600 160" preserveAspectRatio="none">
        ${items.map((r, i) => {
          const history = rows(r.history),
            color = palette[i % 6];
          return svg`<polyline stroke=${color} fill="none" stroke-width="2.5" points=${history.map((v) => x(v) + "," + y(v)).join(" ")} />
 ${history.map((v) => {
   const text =
     retailer(r.retailer) + " · " + p.date(v.date) + " · " + p.value(v.price, "price", String(r.currency));
   return svg`<circle tabindex="0" role="button" aria-label=${text} cx=${x(v)} cy=${y(v)} r="5" fill=${color} @focus=${() => (p.hint = text)} @mouseenter=${() => (p.hint = text)} @click=${() => p.openReceipt(v)} @keydown=${(
     e: KeyboardEvent,
   ) => {
     if (e.key === "Enter") p.openReceipt(v);
   }}><title>${text}</title></circle>`;
 })}`;
        })}
      </svg>
      <div class="line">
        <small>${p.date(new Date(start).toISOString()).slice(0, 10)}</small><b>${p.hint}</b
        ><small>${p.date(new Date(end).toISOString()).slice(0, 10)}</small>
      </div>
      ${p.table(items, ["retailer", "last", "min", "max", "average", "median", "observations"], {
        money: true,
        run: () => {},
      })}
    </section>`;
  });
}
