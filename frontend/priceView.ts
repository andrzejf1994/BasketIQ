import { html, nothing } from "lit";
import type { BasketPanel } from "./src";
import { type Row } from "./format";
import { products } from "./sections";
export function priceView(p: BasketPanel, data: Row[]) {
  const accounts = (p.directory.accounts ?? []).filter(
    (row) => row.retailer === "biedronka" && row.enabled !== false,
  );
  return html` ${accounts.length
      ? html`<details ?open=${!!p.priceBarcode}>
          <summary>${p.t("current_price")}</summary>
          <form
            @submit=${async (event: SubmitEvent) => {
              const rows = await p.edit("product_search", p.formData(event), false);
              p.priceProducts = (rows as unknown as Row[]) ?? [];
            }}
          >
            ${p.select("account", accounts, "", false)}
            <label>${p.t("search")}<input name="query" maxlength="191" required /></label>
            <button>${p.t("product_search")}</button>
          </form>
          ${p.table(p.priceProducts, ["name", "ean", "retailer_code"], {
            action: "current_price",
            run: (row) => {
              if (row.ean) p.priceBarcode = String(row.ean);
            },
          })}
          <form
            @submit=${async (event: SubmitEvent) => {
              p.priceResult = (await p.edit("current_price", p.formData(event), false)) ?? null;
            }}
          >
            ${p.select("account", accounts, "", false)}
            <label>${p.t("store_name")}<input name="store" required maxlength="24" /></label>
            <label
              >${p.t("ean")}<input
                name="ean"
                .value=${p.priceBarcode}
                required
                inputmode="numeric"
                pattern="[0-9]{8,14}"
            /></label>
            <button>${p.t("current_price")}</button>
          </form>
          ${p.priceResult
            ? p.table(
                [p.priceResult],
                ["store", "observed", "currency", "current", "regular", "promotional", "available"],
                { money: true, run: () => {} },
              )
            : nothing}
        </details>`
      : nothing}
    ${["increase", "decrease"].includes(p.sort) ? products(p, data) : nothing}
    <h3>${p.t("historical_prices")}</h3>
    ${p.table(
      data,
      [
        "name",
        "retailer",
        "currency",
        "unit",
        "last_observed",
        "last",
        "min",
        "max",
        "median",
        "average",
        "change_percent",
        "observations",
      ],
      {
        money: true,
        action: "history_price",
        run: (row) => {
          p.editor = row;
        },
      },
    )}
    ${p.editor?.history
      ? p.table(
          (p.editor.history as Row[]).map((row) => ({ ...row, currency: p.editor?.currency })),
          ["date", "price"],
          { money: true, run: () => {} },
        )
      : nothing}
    <h3>${p.t("shrinkflation")}</h3>
    ${p.shrinkage.length
      ? p.table(
          p.shrinkage,
          [
            "name",
            "status",
            "currency",
            "unit",
            "before",
            "after",
            "old_size",
            "new_size",
            "old_price",
            "new_price",
          ],
          {
            money: true,
            action: "confirm_package",
            run: (row) => {
              p.editor = row;
            },
          },
        )
      : html`<p>${p.t("insufficient_evidence")}</p>`}
    ${p.editor?.old_size
      ? html`<form
          @submit=${(event: SubmitEvent) => {
            const { confirmed } = p.formData(event);
            void p.edit("confirm_shrinkflation", {
              key: p.editor?.id,
              confirmed: confirmed === "on",
              filters: p.filters,
            });
          }}
        >
          <label
            ><input type="checkbox" name="confirmed" .checked=${p.editor.status === "confirmed_reduction"} />
            ${p.t("confirm_replacement")}</label
          ><button>${p.t("save")}</button>
        </form>`
      : nothing}
    <h3>${p.t("price_index")}</h3>
    <p>${p.t("index_note")}</p>
    ${p.table(p.indexResult, [
      "currency",
      "reference_start",
      "reference_end",
      "index",
      "coverage_percent",
      "reference_products",
      "comparable",
    ])}`;
}
