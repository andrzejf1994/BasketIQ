import { html, nothing } from "lit";
import type { BasketPanel } from "./src";
import { type Row } from "./format";
import { shopping } from "./sections";
export function suggestionsView(p: BasketPanel, data: Row[]) {
  return html`<div class="actions">
      <button @click=${() => p.navigate("lists")}>${p.t("advanced")}</button
      ><button class="primary" @click=${() => void p.edit("generate", {})}>${p.t("generate")}</button>
    </div>
    ${shopping(p, data)}
    ${p.checked.size
      ? html`<form
          @submit=${(event: SubmitEvent) => {
            const { status } = p.formData(event);
            void p.edit("suggestions", { keys: [...p.checked], status });
          }}
        >
          ${p.select("status", p.choices(["accepted", "rejected", "added"]), "accepted", false)}
          <button class="primary">${p.t("bulk_shopping")} (${p.checked.size})</button>
        </form>`
      : nothing}
    ${p.editor
      ? html`<dialog id="suggestion" @close=${() => (p.editor = null)}>
          <div class="line">
            <h3>${p.editor.name}</h3>
            <button @click=${() => (p.editor = null)}>${p.t("close")}</button>
          </div>
          <p>
            ${p.value(p.editor.status, "status")} · ${p.value(p.editor.quantity, "quantity")}
            ${p.value(p.editor.unit, "unit")}
          </p>
          ${p.editor?.equivalent
            ? html`<button @click=${() => p.navigate("prices", { equivalent: p.editor?.equivalent })}>
                ${p.t("show_prices")}
              </button>`
            : nothing}
          ${p.editor?.coupons
            ? html`<h3>${p.t("applicable_coupons")}</h3>
                ${p.table(p.editor.coupons as Row[], ["title", "retailer", "status", "start", "end"])}`
            : nothing}
          ${p.editor && ["pending", "accepted", "snoozed"].includes(String(p.editor.status))
            ? html` <form
                @submit=${(event: SubmitEvent) => {
                  const values = p.formData(event);
                  void p.edit("suggestions", {
                    keys: [p.editor?.id],
                    name: values.name,
                    quantity: values.quantity.replace(",","."),
                    status: values.status,
                    ...(values.todo_destination ? { destination: values.todo_destination } : {}),
                    ...(values.snooze ? { snooze: values.snooze } : {}),
                  });
                }}
              >
                <label
                  >${p.t("name")}<input name="name" required maxlength="191" .value=${String(p.editor.name)}
                /></label>
                <label
                  >${p.t("quantity")}<input name="quantity" required .value=${String(p.editor.quantity)}
                /></label>
                ${p.select("status", p.choices(["added", "accepted", "rejected", "snoozed"]), "added", false)}
                ${p.select("todo_destination", p.todoChoices(),"",true,"default")}
                <label>${p.t("snoozed")}<input name="snooze" type="date" /></label>
                <button class="primary">${p.t("save")}</button>
              </form>`
            : nothing}
        ${p.error?html`<p class="error" role="alert">${p.t("failed")}</p>`:nothing}</dialog>`
      : nothing}`;
}
