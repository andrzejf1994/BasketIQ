import { html, nothing } from "lit";
import type { BasketPanel } from "./src";
import { rows, retailer, type Row } from "./format";
import { lineItems } from "./sections";
import { receiptList } from "./dashboard";
export function receiptView(p: BasketPanel) {
  if (p.detail)
    return html`<section>
      <button
        @click=${() => {
          p.detail = null;
        }}
      >
        ${p.t("close")}
      </button>
      <div class="line">
        <h3>${p.date(p.detail.purchased)}</h3>
        <div>
          <small>${p.t("total")}</small>
          <h2>${p.value(p.detail.total, "total", String(p.detail.currency ?? ""))}</h2>
        </div>
      </div>
      <p>
        ${[
          ...new Set(
            [p.detail.account_name, retailer(p.detail.retailer), p.detail.store_name].filter(Boolean),
          ),
        ].join(" · ")}
      </p>
      ${p.detail.receipt_points!=null?html`<p>${p.t("receipt_points")} · ${p.detail.receipt_points}</p>`:nothing}
      ${p.detail.fiscal_total!=null?html`<p>${p.t("fiscal_total")} · ${p.value(p.detail.fiscal_total,"total",String(p.detail.currency))}</p>`:nothing}
      ${p.detail.extraction==="pdf_candidate"?html`<small>${p.t("pdf_candidate")}</small>`:nothing}
      <div class="cards">${Object.entries((p.detail.coverage as Row) ?? {}).map(([name,value])=>html`<small>${p.t(name)} · ${p.t(value?"yes":"no")}</small>`)}</div>
      <details>
        <summary>${p.t("receipt_exclusion")}</summary>
        <form
          @submit=${(event: SubmitEvent) => {
            const { purpose, enabled } = p.formData(event);
            void p.edit("rule", {
              scope: "receipt",
              target: p.detail?.id,
              purpose,
              enabled: enabled === "inherit" ? null : enabled === "enabled",
            });
          }}
        >
          ${p.select(
            "purpose",
            p.choices([
              "spending",
              "budgets",
              "frequency",
              "inventory",
              "predictions",
              "prices",
              "todo",
              "index",
              "notifications",
              "restricted",
              "ai",
            ]),
            "spending",
            false,
          )}
          ${p.select("enabled", p.choices(["excluded", "enabled", "inherit"]), "excluded", false)}
          <button>${p.t("save")}</button>
        </form>
      </details>
      ${p.detail.reconciliation
        ? p.table(
            [{ ...(p.detail.reconciliation as Row), currency: p.detail.currency }],
            ["status", "difference", "product_expenditure", "deposits", "returns"],
            { money: true, run: () => {} },
          )
        : nothing}
      ${!p.detail.complete
        ? html`<button
            @click=${async () => {
              const row = p.detail!;
              await p.edit("retry_receipt", { account: row.account, external: row.external }, false);
              if (!p.error) await p.receipt(row);
            }}
          >
            ${p.t("retry")}
          </button>`
        : nothing}
      ${!p.detail.document_html && !p.detail.document_pdf ? html`<p>${p.t("reconstructed")}</p>` : nothing}
      <p>${p.t("known_savings")} · ${p.value(p.detail.savings, "amount", String(p.detail.currency ?? ""))}</p>
      ${["returning_period","warranty_years"].map(k=>p.detail?.[k]!=null?html`<small>${p.t(k)} · ${p.detail?.[k]}</small>`:nothing)}
      ${lineItems(p, p.detail)}
      ${p.editor?.id
        ? html`<form
            @submit=${async (event: SubmitEvent) => {
              const values = p.formData(event);
              if (values.effect === "inspect") {
                p.effective =
                  (await p.edit("effective_rule", { item: p.editor?.id, purpose: values.purpose }, false)) ??
                  null;
              } else {
                await p.edit(
                  "rule",
                  {
                    scope: "item",
                    target: p.editor?.id,
                    purpose: values.purpose,
                    enabled: values.effect === "inherit" ? null : values.effect === "enabled",
                  },
                  false,
                );
                p.effective =
                  (await p.edit("effective_rule", { item: p.editor?.id, purpose: values.purpose }, false)) ??
                  null;
              }
            }}
          >
            <strong>${p.editor.name}</strong>
            ${p.select(
              "purpose",
              p.choices([
                "spending",
                "budgets",
                "frequency",
                "inventory",
                "predictions",
                "prices",
                "todo",
                "index",
                "notifications",
                "restricted",
                "ai",
              ]),
              "spending",
              false,
            )}
            ${p.select("effect", p.choices(["inspect", "enabled", "excluded", "inherit"]), "inspect", false)}
            <button>${p.t("effective_rule")}</button>
          </form>`
        : nothing}
      ${p.effective
        ? p.table(
            [{ ...p.effective, target: p.lookup(String(p.effective.scope), p.effective.target) }],
            ["purpose", "included", "scope", "target"],
          )
        : nothing}
      ${rows(p.detail.adjustments).length
        ? p.table(
            rows(p.detail.adjustments).map((r) => ({ ...r, currency: p.detail?.currency })),
            ["kind", "name", "amount"],
            { money: true, run: () => {} },
          )
        : nothing}
      ${p.detail.document_pdf
        ? html`<details>
            <summary>${p.t("original_pdf")}</summary>
            <form
              @submit=${async (event: SubmitEvent) => {
                const page = Number(p.formData(event).page_number);
                const canvas = p.renderRoot.querySelector<HTMLCanvasElement>("#receipt-pdf");
                const data = String(p.detail?.document_pdf ?? "");
                if (!canvas || !data || p.busy) return;
                p.busy = true;
                p.error = false;
                try {
                  const { renderPdf } = await import("./pdf");
                  p.pdfPages = await renderPdf(data, page, canvas);
                  canvas.hidden = false;
                } catch {
                  p.error = true;
                } finally {
                  p.busy = false;
                }
              }}
            >
              <label
                >${p.t("page_number")}<input
                  name="page_number"
                  type="number"
                  value="1"
                  min="1"
                  max=${p.pdfPages || 1}
                  required
              /></label>
              <button>${p.t("render_pdf")}</button>
              ${p.pdfPages ? html`<span>${p.pdfPages}</span>` : nothing}
            </form>
            <canvas id="receipt-pdf" hidden style="max-width:100%;height:auto"></canvas>
            <button
              @click=${() =>
                p.download(
                  Uint8Array.from(atob(String(p.detail?.document_pdf)), (value) => value.charCodeAt(0)),
                  "basketiq-receipt.pdf",
                )}
            >
              ${p.t("download_pdf")}
            </button>
          </details>`
        : nothing}
      ${p.detail.document_html
        ? html`<details>
            <summary>${p.t("document_layout")}</summary>
            <iframe
              title=${p.t("document_layout")}
              sandbox
              .srcdoc=${String(p.detail.document_html)}
              style="background:white;color-scheme:light;width:100%;height:24rem;border:0"
            ></iframe>
            <button
              @click=${() => {
                p.download(String(p.detail?.document_html), "basketiq-receipt.html");
              }}
            >
              ${p.t("download_safe")}
            </button>
          </details>`
        : nothing}
      ${p.detail.document_text
        ? html`<details>
            <summary>${p.t("document_text")}</summary>
            <pre>${p.detail.document_text}</pre>
          </details>`
        : nothing}
    </section>`;
  return html`<details>
      <summary>${p.t("add_receipt")}</summary>
      ${p.manualForm()}${p.importForm()}${p.imageForm()}
    </details>
    ${receiptList(p, rows(p.result))}`;
}
