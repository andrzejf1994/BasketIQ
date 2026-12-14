import { html, nothing } from "lit";
import type { BasketPanel } from "./src";
import { icon, rows, retailer, type Row } from "./format";
export const settings = [
  "accounts",
  "categories",
  "mapping",
  "settings",
  "budgets",
  "notifications",
  "lists",
  "intelligence",
  "database",
  "diagnostics",
];
export const sections = ["overview", "receipts", "products", "analytics", "coupons", "shopping", "settings"];
const names: Record<string, string> = {
  categories: "catalog",
  mapping: "mappings",
  settings: "rules",
  product_detail: "product",
};
export function sectionOf(view: string) {
  if (settings.includes(view)) return "settings";
  if (["product_detail", "prices"].includes(view)) return "products";
  if (view === "loyalty") return "coupons";
  if (["predictions", "suggestions", "shopping_items"].includes(view)) return "shopping";
  return view;
}
export function nav(p: BasketPanel, view: string, main = false) {
  const target = main
    ? (({ settings: "accounts", shopping: "suggestions" } as Record<string, string>)[view] ?? view)
    : view;
  return html`<button
    aria-current=${(main ? sectionOf(p.view) : p.view) === view ? "page" : "false"}
    @click=${() => p.navigate(target)}
  >
    ${main ? icon(view) : nothing}${p.t(main ? view : (names[view] ?? view))}
  </button>`;
}

export function subnav(p: BasketPanel) {
  const items = (
    {
      products: ["products", "prices"],
      settings,
      coupons: ["coupons", "loyalty"],
      shopping: ["suggestions", "shopping_items", "predictions"],
    } as Record<string, string[]>
  )[sectionOf(p.view)];
  return items ? html`<div class="sub">${items.map((v) => nav(p, v))}</div>` : nothing;
}
function catalogCards(p:BasketPanel, products:Row[]) {
  return products.map(product=>{
    const price=product.price as Row | undefined;
    const value=typeof price==="object"?price?.amount??price?.value:price;
    const image=product.image??(Array.isArray(product.images)?product.images[0]:null);
    return html`<div class="row">
      ${typeof image==="string"&&/^https:\/\/([a-z0-9-]+\.)*action\.(com|eu)\//i.test(image)?html`<a href=${image} target="_blank" rel="noopener noreferrer">${p.t("catalog_image")} ↗</a>`:nothing}
      <span>${product.name??product.title??product.code}<small>${typeof product.category==="string"?product.category:""}</small></span>
      <b>${value??"—"} ${price?.currency??product.currency??""}</b></div>`;
  });
}

function accountOffers(p:BasketPanel,r:Row,disabled:boolean) {
  const account=String(r.id);
  if(r.retailer==="action"){
    const weekly=(r.weekly??{}) as Row;
    return html`<small>${p.t("action_login")}</small>
      <form @submit=${async(e:SubmitEvent)=>{
        const external=p.formData(e).external;
        const result=await p.edit("action_search",{account,external},false);
        if(result)p.inbox={...p.inbox,[account]:rows(result.products)};
      }}>
        <input name="external" required maxlength="191" aria-label=${p.t("action_search")}>
        <button ?disabled=${disabled}>${p.t("action_search")}</button>
      </form>
      ${account in p.inbox?html`<h4>${p.t("catalog_price")}</h4>${catalogCards(p,p.inbox[account])}`:nothing}
      ${["current","upcoming"].map(period=>rows(weekly[period]).length?html`
        <details><summary>${p.t("week_"+period)} · ${p.date(weekly.stamp)}</summary>
        ${catalogCards(p,rows(weekly[period]))}</details>`:nothing)}`;
  }
  return html`${"gift" in r?html`
    <p>${p.t("reward_settings")}</p>
    <button ?disabled=${disabled} @click=${()=>p.edit("gift_status",{account})}>${p.t("gift_status")}</button>
    <form @submit=${(e:SubmitEvent)=>{
      const external=p.formData(e).external;
      void p.edit("scratch_status",external?{account,external}:{account});
    }}>
      <input name="external" maxlength="191" placeholder=${p.t("lottery_id")} aria-label=${p.t("lottery_id")}>
      <button ?disabled=${disabled}>${p.t("scratch_status")}</button>
    </form>
    ${["gift","scratch"].map(kind=>rows(r[kind]).map(choice=>{
      const op=kind==="gift"?"open_gift":"reveal_scratch";
      return html`<p>${p.t(kind)} · ${choice.id} ${choice.blocked?p.t(String(choice.blocked)):html`
        <button ?disabled=${disabled||rows(r.actions).some(a=>a.kind===kind&&["pending","confirmed"].includes(String(a.state))&&a.external===choice.id)}
          @click=${()=>p.edit(op,{account,external:choice.id})}>${p.t(op)}</button>`}</p>`;
    }))}`:nothing}
    ${rows(r.actions).map(a=>html`<small>${p.t(String(a.kind))} · ${p.t(a.state==="pending"?"pending_confirmation":String(a.state))}
      ${a.state==="blocked"?p.t(String(a.decision)):p.date(a.confirmed??a.requested)}</small>`)}`;
}

export function accountCards(p: BasketPanel) {
  const accounts = (p.directory.accounts ?? []).filter((r) => r.retailer !== "manual");
  return html`<div class="cards">
      ${accounts.map((r) => {
        const sync = (r.sync as Row) ?? {},
          err = sync.last_error as Row;
        const busy = p.syncing === r.id || r.busy,
          waiting = Date.parse(String(sync.retry_deadline)) > Date.now();
        return html`<section>
          <div class="line">
            <h3>${r.name}</h3>
            <b>${p.t(busy ? "syncing" : !r.enabled ? "paused" : String(sync.status ?? "pending"))}</b>
          </div>
          ${Object.entries((r.jobs as Row) ?? {}).map(([name,v])=>{
            const job=v as Row;
            return html`<p>${p.t("job_"+name)} · ${p.t(String(job.status??"pending"))} ${job.count??""} ${job.expected!=null?"/ "+job.expected:""} ${job.auth?p.t(String(job.auth)):""}</p>`;
          })}
          ${accountOffers(p,r,!!busy||!r.enabled||waiting||p.busy)}
          ${r.retailer==="dm"?html`<small>${p.t("dm_login")}</small>`:nothing}
          ${["lidl_plus","biedronka"].includes(String(r.retailer))?html`<small>${p.t("portal_login")}</small>`:nothing}
          ${Object.entries(sync.features ?? {}).map(([name, value]) => {
            const row = value as Row;
            return html`<div class="row">
              <span>${p.t(name==="history"?"job_history":name)}<small>${p.t("last_success")} · ${p.date(row.last_success)}</small></span
              >${p.t(String(row.status))}
            </div>`;
          })}
          ${err
            ? html`<p>
                ${p.t("sync_issue")} · ${p.t(String(err.category))} · ${p.t(String(err.stage))} · ${err.code}
                · ${err.exception} · ${err.duration_ms} ms
              </p>`
            : nothing}
          ${waiting
            ? html`<p>
                ${p.t(String(sync.retry_reason))} · ${p.t("retry_at")} ${p.date(sync.retry_deadline)}
              </p>`
            : nothing}
          <button
            class="primary"
            ?disabled=${!!p.syncing || !!busy || !r.enabled || waiting}
            @click=${() => p.syncAccount(String(r.id))}
          >
            ${p.t("synchronize")}
          </button>
          <button ?disabled=${!!busy||!r.enabled||waiting} @click=${()=>p.edit("history",{account:r.id})}>${p.t("job_history")}</button>
          ${r.retailer==="lidl_plus"?html`<button ?disabled=${!!busy||!r.enabled} @click=${()=>p.edit("repair",{account:r.id})}>${p.t("job_repair")}</button>`:nothing}
          ${busy?html`<button @click=${()=>p.edit("pause_history",{account:r.id})}>${p.t("pause_history")}</button>`:nothing}
          ${r.retailer==="biedronka"?html`<button @click=${async()=>{const result=await p.edit("inbox",{account:r.id},false);p.inbox={...p.inbox,[String(r.id)]:rows(result)};}}>${p.t("inbox")}</button>
          ${(p.inbox[String(r.id)]??[]).map(m=>html`<p><b>${m.title}</b> ${m.message}</p>`)}`:nothing}
        </section>`;
      })}
    </div>
    <a style="color:var(--link)" href="/config/integrations/integration/basketiq"
      >${p.t("settings_ha")} →</a
    >`;
}
export function couponCards(p: BasketPanel, data: Row[]) {
  const account = p.directory.accounts?.find((a) => a.id === p.account);
  return data.length
    ? [...new Set(data.map((r) => String(r.status)))].map(
        (status) =>
          html`<h3>${retailer(account?.retailer)} · ${p.t(status)}</h3>
            <div class="cards">
              ${data
                .filter((r) => r.status === status)
                .map((r) => {
                  const info=(r.metadata??{}) as Row;
                  const eligible =
                    r.free === true &&
                    (!r.end || Date.parse(String(r.end)) > Date.now()) &&
                    (!r.start || Date.parse(String(r.start)) <= Date.now()) &&
                    status === "available" &&
                    account?.enabled &&
                    account.activation &&
                    r.external !== "*";
                  return html`<section>
                    <small>${p.t(String(r.kind))} · ${account?.name}</small>
                    <h3>${r.title || "—"}</h3>
                    <p>${p.t("end")} · ${p.date(r.end)}</p>
                    ${info.description?html`<p>${info.description}</p>`:nothing}
                    ${info.points!=null?html`<p>${p.t("points")} · ${info.points}</p>`:nothing}
                    ${info.blocked?html`<small>${p.t(String(info.blocked))}</small>`:status==="available"&&info.verified_zero!==true?html`<small>${p.t("unknown_cost")}</small>`:nothing}
                    ${account?.retailer==="rossmann"?html`<button @click=${()=>p.edit("coupon_products",{account:p.account,external:r.external})}>${p.t("coupon_products")}</button>`:nothing}
                    ${Array.isArray(r.products)&&r.products.length?html`<small>${(r.products as unknown[]).join(", ")}</small>`:nothing}
                    ${eligible
                      ? html`<small>${info.verified_zero===true?p.t("eligible"):p.t("verify_free")}</small
                          ><button
                            class="primary"
                            ?disabled=${p.busy}
                            @click=${() => p.action("activate", { account: p.account, external: r.external })}
                          >
                            ${p.t(info.verified_zero===true?"activate":"activate_if_free")}
                          </button>`
                      : html`<small>${p.t(status === "available" ? "unavailable" : status)}</small>`}
                    <button
                      class="link"
                      @click=${() => {
                        p.editor = r;
                        void p.updateComplete.then(() =>
                          p.renderRoot.querySelector<HTMLDialogElement>("#coupon")?.showModal(),
                        );
                      }}
                    >
                      ${p.t("coupon_link")}
                    </button>
                  </section>`;
                })}
            </div>`,
      )
    : html`<p>${p.t("empty")}</p>`;
}
export function lineItems(p: BasketPanel, r: Row) {
  const money = (v: unknown) => p.value(v, "amount", String(r.currency ?? ""));
  const cols = ["name", "quantity", "recorded", "per_unit", "allocated", "paid", "refund"];
  return html`<div class="table responsive">
    <table>
      <thead>
        <tr>
          ${cols.map((k) => html`<th>${p.t(k)}</th>`)}
          <th></th>
        </tr>
      </thead>
      <tbody>
        ${rows(r.items).map(
          (item) =>
            html`<tr>
              <td>
                <button class="link" @click=${() => p.openProduct({ ...item, retailer: r.retailer })}>
                  ${item.canonical_name ?? item.name}</button
                >${item.canonical_name ? html`<small>${item.name}</small>` : nothing}
              </td>
              <td data-label=${p.t("quantity")}>
                ${p.value(item.quantity, "quantity")}
                ${item.unit === "piece" ? p.t("pcs") : p.t(String(item.unit ?? ""))}
              </td>
              <td data-label=${p.t("price")}>${money(item.price)}
                ${item.regular_price!=null?html`<small>${p.t("regular_price")} · ${money(item.regular_price)}</small>`:nothing}
                ${item.catalog?html`<small>${p.t("catalog_price")} · ${p.date((item.catalog as Row).stamp)}</small>${catalogCards(p,[item.catalog as Row])}`:nothing}
              </td>
              <td data-label=${p.t("per_unit")}>${money(item.effective_price)}</td>
              <td data-label=${p.t("allocated")}>${money(item.allocated)}</td>
              <td data-label=${p.t("paid")}>
                <b>${money("paid" in item ? item.paid : (item.net ?? item.total))}</b>
              </td>
              <td>${item.refund ? p.t("refund") : ""}</td>
              <td>
                <button class="link" @click=${() => p.assign(item)}>${p.t("mapping")}</button
                ><button
                  class="link"
                  @click=${() => {
                    p.editor = item;
                    p.effective = null;
                  }}
                >
                  ${p.t("effective_rule")}
                </button>
              </td>
            </tr>`,
        )}
      </tbody>
    </table>
  </div>`;
}
export function products(p: BasketPanel, data: Row[]) {
  return html`<div class="sub">
      ${["recent_products", "frequent", "impact", "increase", "decrease"].map((key, i) => {
        const order = ["newest", "frequent", "highest", "increase", "decrease"][i];
        return html`<button
          aria-current=${p.sort === order ? "page" : "false"}
          @click=${() => p.navigate(i > 2 ? "prices" : "products", p.filters, order)}
        >
          ${p.t(key)}
        </button>`;
      })}
    </div>
    ${data.length
      ? html`<section>
          ${data.map(
            (r) =>
              html`<div class="row item-row">
                ${String(r.image ?? "").startsWith("data:image/")
                  ? html`<img width="42" height="42" alt="" src=${r.image} />`
                  : nothing}<span
                  ><button class="link" @click=${() => p.openProduct(r)}>
                    ${r.canonical_name || r.name}
                  </button>
                  <small
                    >${retailer(r.retailer)} · ${p.date(r.last_purchase ?? r.last_observed)}
                    ${r.canonical_name ? " · " + r.name : ""}</small
                  ></span
                >
                <span>${r.visits ?? r.occurrences ?? r.observations} ×</span>
                <strong
                  >${"amount" in r
                    ? p.value(r.amount, "amount", String(r.currency ?? ""))
                    : p.value(r.change_percent) + "%"}</strong
                >
                <button @click=${() => p.assign(r)}>${p.t("mapping")}</button>
              </div>`,
          )}
        </section>`
      : html`<p>${p.t("empty")}</p>`}`;
}
export function shopping(p: BasketPanel, data: Row[]) {
  if (!data.length) return html`<section>${p.t("no_suggestions")}</section>`;
  return html`<section class="shop">
    ${data.map((r) => {
      const editable = ["pending", "accepted", "snoozed"].includes(String(r.status));
      const key = String(r.id),
        coupons = rows(r.coupons);
      return html`<div class="row">
        ${editable
          ? html`<input
              type="checkbox"
              aria-label=${p.t("selected") + " " + r.name}
              .checked=${p.checked.has(key)}
              @change=${(event: Event) => {
                const next = new Set(p.checked);
                if ((event.target as HTMLInputElement).checked) next.add(key);
                else next.delete(key);
                p.checked = next;
              }}
            />`
          : nothing}
        <span
          ><b>${r.name}</b> · ${p.value(r.quantity, "quantity")} ${p.value(r.unit, "unit")}
          <small>${p.t("predicted")} · ${p.date(r.predicted)}</small>
          ${coupons.length
            ? html`<small>${p.t("coupons")} · ${coupons.map((c) => c.title).join(", ")}</small>`
            : nothing}</span
        >
        <span
          >${p.t(String(r.status))}<small
            >${r.destination ? p.value(r.destination, "current_list") : nothing}
            ${r.write_status ? p.value(r.write_status, "write_status") : nothing}
            ${r.confidence
              ? html`${p.t("confidence")} · ${p.value(r.confidence, "confidence")}`
              : nothing}</small
          ></span
        >
        ${r.equivalent
          ? html`<button class="link" @click=${() => p.navigate("prices", { equivalent: r.equivalent })}>
              ${p.t("prices")}
            </button>`
          : nothing}
        <button
          @click=${() => {
            p.editor = r;
            void p.updateComplete.then(() =>
              p.renderRoot.querySelector<HTMLDialogElement>("#suggestion")?.showModal(),
            );
          }}
        >
          ${p.t(editable ? "edit" : "details")}
        </button>
      </div>`;
    })}
  </section>`;
}
