import { LitElement, css, html, nothing } from "lit";

interface Hass {
  language: string;
  states: Record<string, unknown>;
  callWS<T>(request: Record<string, unknown>): Promise<T>;
  callService(domain: string, action: string, data?: Record<string, unknown>): Promise<unknown>;
}
type Row = Record<string, unknown>;
type Directory = Record<string, Row[]>;
const views = ["overview", "receipts", "products", "mapping", "categories", "coupons", "prices",
  "budgets", "analytics", "predictions", "suggestions", "loyalty", "settings", "diagnostics"];
const labels: Record<string, [string, string]> = {
  overview: ["Overview", "Przegląd"], receipts: ["Receipts", "Paragony"], products: ["Products", "Produkty"],
  mapping: ["Mapping", "Mapowanie"], categories: ["Categories", "Kategorie"], coupons: ["Coupons", "Kupony"],
  prices: ["Prices", "Ceny"], budgets: ["Budgets", "Budżety"], analytics: ["Analytics", "Analizy"],
  predictions: ["Purchase predictions", "Prognozy zakupów"], suggestions: ["Shopping list", "Lista zakupów"],
  loyalty: ["Loyalty cards", "Karty lojalnościowe"], settings: ["Settings", "Ustawienia"],
  diagnostics: ["Diagnostics", "Diagnostyka"], refresh: ["Refresh", "Odśwież"], loading: ["Loading…", "Ładowanie…"],
  empty: ["No results", "Brak wyników"], failed: ["Operation failed. Check the inputs and try again.", "Operacja nie powiodła się. Sprawdź dane i spróbuj ponownie."],
  account: ["Account", "Konto"], retailer: ["Retailer", "Sieć"], category: ["Category", "Kategoria"],
  equivalent: ["Purchasing group", "Grupa zakupowa"], member: ["Household member", "Domownik"],
  date: ["Date", "Data"], start: ["From", "Od"], end: ["Through", "Do"], search: ["Search item names", "Szukaj nazw produktów"],
  total: ["Paid amount", "Kwota zapłacona"], currency: ["Currency", "Waluta"], minimum: ["Minimum (minor units)", "Minimum (gr)"],
  maximum: ["Maximum (minor units)", "Maksimum (gr)"], name: ["Name", "Nazwa"], quantity: ["Quantity", "Ilość"],
  price: ["Price", "Cena"], unit: ["Unit", "Jednostka"], refund: ["Refund", "Zwrot"], complete: ["Complete", "Kompletny"],
  incomplete: ["Incomplete", "Niekompletny"], title: ["Title", "Tytuł"], status: ["Status", "Status"],
  available: ["Available", "Dostępny"], active: ["Activated", "Aktywowany"], expired: ["Expired", "Wygasły"],
  pending: ["Pending", "Oczekujące"], added: ["Added", "Dodane"], rejected: ["Rejected", "Odrzucone"],
  accepted: ["Accepted", "Zaakceptowane"], snoozed: ["Snoozed", "Odłożone"], purchased: ["Purchased", "Kupione"],
  insufficient_data: ["Insufficient data", "Za mało danych"], not_due: ["Not due", "Jeszcze za wcześnie"],
  due_soon: ["Due soon", "Wkrótce"], due: ["Due", "Termin zakupu"], overdue: ["Overdue", "Po terminie"],
  uncertain: ["Uncertain", "Niepewne"], previous: ["Previous", "Poprzednia"], next: ["Next", "Następna"],
  effect: ["Action", "Działanie"], inspect: ["Inspect", "Sprawdź"], remove: ["Remove", "Usuń"], close: ["Close", "Zamknij"], any: ["All", "Wszystkie"], save: ["Save", "Zapisz"], create: ["Create", "Utwórz"],
  parent: ["Parent category", "Kategoria nadrzędna"], kind: ["Type", "Typ"], archived: ["Archived", "Zarchiwizowana"],
  group: ["Group", "Grupa"], product: ["Canonical product", "Produkt kanoniczny"], scope: ["Scope", "Zakres"],
  target: ["Target ID", "Identyfikator celu"], purpose: ["Purpose", "Cel"], enabled: ["Included", "Uwzględnij"],
  excluded: ["Excluded", "Wyklucz"], inherit: ["Inherit", "Dziedzicz"], assignments: ["Approve mapping", "Zatwierdź mapowanie"],
  item: ["Receipt item", "Pozycja paragonu"], receipt: ["Receipt", "Paragon"], retailer_product: ["Retailer product", "Produkt sieci"],
  balance: ["Balance", "Saldo"], card: ["Card", "Karta"], newest: ["Newest first", "Od najnowszych"],
  oldest: ["Oldest first", "Od najstarszych"], highest: ["Highest amount", "Najwyższa kwota"],
  retry: ["Retry incomplete receipt", "Ponów pobieranie paragonu"], unknown: ["Unknown", "Nieznane"],
  average_basket: ["Average basket", "Średnia wartość koszyka"], median_basket: ["Median basket", "Mediana wartości koszyka"],
  actual_paid: ["Actual paid", "Zapłacono"], known_savings: ["Known savings", "Znane oszczędności"],
  product_expenditure: ["Product expenditure", "Wydatki na produkty"], analyzed_expenditure: ["Analyzed expenditure", "Analizowane wydatki"],
  excluded_expenditure: ["Excluded expenditure", "Wyłączone wydatki"], returns: ["Returns", "Zwroty"],
  unknown_lines: ["Lines with unknown amounts", "Pozycje bez kwoty"], amount: ["Amount", "Kwota"],
  last_observed: ["Last observed", "Ostatnia obserwacja"], last: ["Last", "Ostatnia"], min: ["Minimum", "Minimum"],
  max: ["Maximum", "Maksimum"], median: ["Median", "Mediana"], average: ["Average", "Średnia"],
  observations: ["Observations", "Obserwacje"], household: ["Household", "Gospodarstwo domowe"],
  period: ["Override month", "Miesiąc wyjątku"], amount_minor: ["Limit (minor units)", "Limit (gr)"],
  threshold: ["Threshold (%)", "Próg (%)"], actual: ["Product spending", "Wydatki na produkty"], remaining: ["Remaining", "Pozostało"],
  utilized_percent: ["Used (%)", "Wykorzystano (%)"], forecast: ["Month-end estimate", "Prognoza na koniec miesiąca"],
  daily_allowance: ["Daily allowance", "Limit dzienny"], expected_overspending: ["Expected overrun", "Prognozowane przekroczenie"],
  last_purchase: ["Last purchase", "Ostatni zakup"], last_quantity: ["Last quantity", "Ostatnia ilość"],
  next_purchase: ["Predicted date", "Prognozowana data"], predicted: ["Predicted date", "Prognozowana data"],
  suggested_quantity: ["Suggested quantity", "Sugerowana ilość"], confidence: ["Confidence score", "Wskaźnik pewności"],
  purchase_days: ["Purchase days", "Dni zakupów"], typical_interval_days: ["Typical interval (days)", "Typowy odstęp (dni)"],
  daily_consumption_estimate: ["Estimated daily consumption", "Szacowane dzienne zużycie"],
  stock_override: ["Stock correction", "Korekta zapasu"], interval: ["Override interval (days)", "Ręczny odstęp (dni)"],
  model: ["The estimate scales the median purchase interval by the size of the last purchase. It requires three purchase days and does not measure stock.",
    "Prognoza skaluje medianę odstępu między zakupami według ilości z ostatniego zakupu. Wymaga trzech dni zakupów i nie mierzy zapasów."],
  generate: ["Generate suggestions", "Utwórz sugestie"], add: ["Add to BasketIQ To-do", "Dodaj do listy BasketIQ"],
  reject: ["Reject", "Odrzuć"], success: ["Last successful sync", "Ostatnia udana synchronizacja"],
  problem: ["Sync problem", "Problem synchronizacji"], export: ["Export data to Home Assistant config", "Eksportuj dane do konfiguracji Home Assistant"],
  history: ["Mapping history", "Historia mapowań"], previous_mapping: ["Previous product", "Poprzedni produkt"],
  current: ["Current product", "Aktualny produkt"], stamp: ["Changed", "Zmieniono"],
  spending: ["Spending statistics", "Statystyki wydatków"], frequency: ["Purchase frequency", "Częstotliwość zakupów"],
  inventory: ["Stock estimates", "Szacowanie zapasów"], todo: ["Automatic To-do", "Automatyczna lista zakupów"],
  index: ["Price index", "Indeks cen"], notifications: ["Notifications", "Powiadomienia"], restricted: ["Warn after restricted purchase", "Ostrzegaj po ograniczonym zakupie"], ai: ["AI analysis", "Analiza AI"],
  canonical_name: ["Canonical name", "Nazwa kanoniczna"], occurrences: ["Occurrences", "Wystąpienia"],
  adjustments: ["Adjustments", "Korekty"], lines: ["Receipt lines", "Pozycje paragonu"], known_totals: ["Known totals", "Znane sumy"],
  yes: ["Yes", "Tak"], no: ["No", "Nie"], selected: ["Selected", "Zaznaczono"], edit: ["Edit", "Edytuj"],
  week: ["This week", "Ten tydzień"], month: ["This month", "Ten miesiąc"],
  ai_analysis: ["Explain this period with AI Task", "Wyjaśnij okres za pomocą AI Task"],
  ai_analysis_notice: ["The selected provider receives aggregate spending and budget figures.",
    "Wybrany dostawca otrzymuje zagregowane dane o wydatkach i budżetach."],
  receipt_image: ["Recognize receipt image", "Rozpoznaj zdjęcie paragonu"],
  image_notice: ["Choose a local Home Assistant media image. The selected AI provider receives the image. Review the extracted receipt before importing.",
    "Wybierz lokalny obraz z mediów Home Assistant. Wybrany dostawca AI otrzyma obraz. Sprawdź odczytany paragon przed importem."],
  review_receipt: ["Review extracted receipt", "Sprawdź odczytany paragon"],
  correct_draft: ["Correct the draft before importing.", "Popraw dane przed importem."],
  cancel_ai: ["Cancel AI request", "Anuluj żądanie AI"], cooldown: ["Cooldown (minutes)", "Przerwa (minuty)"],
  quiet_start: ["Quiet hours start", "Początek ciszy"], quiet_end: ["Quiet hours end", "Koniec ciszy"],
  snooze_until: ["Snooze through", "Wstrzymaj do"], notify_entity: ["Notification recipient", "Odbiorca powiadomień"],
  budget_threshold: ["Budget threshold", "Próg budżetu"], budget_exceeded: ["Budget exceeded", "Przekroczenie budżetu"],
  predicted_overspending: ["Expected budget overrun", "Prognozowane przekroczenie budżetu"],
  unmapped_product: ["Unmapped product", "Niezmapowany produkt"], expiring_coupon: ["Expiring coupon", "Wygasający kupon"],
  restricted_purchase: ["Restricted purchase", "Ograniczony zakup"], auth_failure: ["Authentication failure", "Błąd logowania"],
  sync_failure: ["Sync failure", "Błąd synchronizacji"], new_receipt: ["New receipt", "Nowy paragon"],
  new_coupon: ["New coupon", "Nowy kupon"], ai_classify: ["Ask AI Task for a classification", "Poproś AI Task o klasyfikację"],
  ai_notice: ["The selected provider receives the original product name. A cloud provider processes it outside Home Assistant.",
    "Wybrany dostawca otrzymuje oryginalną nazwę produktu. Dostawca chmurowy przetwarza ją poza Home Assistant."],
  explanation: ["Explanation", "Uzasadnienie"], model_confidence: ["Model-reported confidence", "Pewność deklarowana przez model"],
  normalized_name: ["Suggested name", "Sugerowana nazwa"], product_type: ["Product type", "Typ produktu"],
  import: ["Import local receipts", "Importuj lokalne paragony"], source: ["Receipt data", "Dane paragonu"],
  format: ["File format", "Format pliku"], json: ["JSON", "JSON"], csv: ["CSV", "CSV"],
  store_name: ["Store", "Sklep"], manual_receipt: ["Enter a receipt", "Wprowadź paragon"],
  external: ["Receipt reference", "Identyfikator paragonu"], add_line: ["Add line", "Dodaj pozycję"],
  document_text: ["Original receipt text", "Tekst oryginalnego paragonu"],
  reconciliation: ["Reconciliation", "Uzgodnienie kwot"], reconciled: ["Reconciled", "Uzgodnione"],
  unreconciled: ["Unreconciled", "Niezgodność"], account_name: ["Account", "Konto"],
  difference: ["Unexplained difference", "Niewyjaśniona różnica"], deposits: ["Deposits", "Kaucje"],
  included: ["Included", "Uwzględniono"], historical_prices: ["Historical receipt prices", "Ceny historyczne z paragonów"],
  price_index: ["Household price index", "Domowy indeks cen"], comparable: ["Comparable observations", "Porównywalne pozycje"],
  reference_products: ["Reference products", "Produkty w koszyku odniesienia"], coverage_percent: ["Coverage (%)", "Pokrycie (%)"],
  reference_start: ["Reference start", "Początek okresu odniesienia"], reference_end: ["Reference end", "Koniec okresu odniesienia"],
  index_note: ["100 is the reference period. The index uses reference-period quantities for comparable products in both periods.",
    "100 oznacza okres odniesienia. Indeks używa ilości z okresu odniesienia dla porównywalnych produktów w obu okresach."],
  daily: ["Daily", "Dziennie"], weekly: ["Weekly", "Tygodniowo"],
  monthly: ["Monthly", "Miesięcznie"], annual: ["Annual", "Rocznie"],
  automation: ["Automatic To-do additions", "Automatyczne dodawanie do listy"],
  todo_complete: ["Automatic completion after purchase", "Automatyczne ukończenie po zakupie"],
  add_enabled: ["Enable for this group", "Włącz dla tej grupy"], lead_days: ["Lead time (days)", "Wyprzedzenie (dni)"],
  minimum_confidence: ["Minimum confidence (%)", "Minimalna pewność (%)"],
  menu: ["Menu", "Menu"], undo: ["Undo", "Cofnij"],
  effective_rule: ["Effective rule", "Obowiązująca reguła"], default: ["Default", "Domyślna"],
  merge_category: ["Merge categories", "Scal kategorie"],
  merge_product: ["Merge canonical products", "Scal produkty kanoniczne"],
  destination: ["Destination product", "Produkt docelowy"], package: ["Package definition", "Definicja opakowania"],
  size: ["Size per unit in the package", "Rozmiar jednostki w opakowaniu"], count: ["Units per package", "Jednostki w opakowaniu"],
  comparison: ["Period comparison", "Porównanie okresów"], previous_period: ["Previous period", "Poprzedni okres"],
  change_percent: ["Change (%)", "Zmiana (%)"], assignment: ["Assignment ID", "Identyfikator przypisania"],
  coupon_auto: ["Automatic coupon filter", "Filtr automatycznej aktywacji kuponów"],
  coupon_auto_note: ["Filter existing automatic activation using offers linked to approved products, groups or categories.",
    "Filtruj włączoną automatyczną aktywację według kuponów powiązanych z zatwierdzonymi produktami, grupami lub kategoriami."],
  coupon_link: ["Link coupon", "Powiąż kupon"], applicable_coupons: ["Linked offers", "Powiązane oferty"],
  bulk_mapping: ["Map selected items", "Mapuj zaznaczone pozycje"], bulk_shopping: ["Review selected suggestions", "Sprawdź zaznaczone sugestie"],
  history_price: ["Observation history", "Historia obserwacji"],

};

class BasketPanel extends LitElement {
  static properties = {
    hass: { attribute: false }, view: { state: true }, result: { state: true }, directory: { state: true },
    busy: { state: true }, error: { state: true }, detail: { state: true }, editor: { state: true },
    offset: { state: true }, account: { state: true }, aiResult: { state: true },
    indexResult: { state: true }, mappingHistory: { state: true }, effective: { state: true }, manualLines: { state: true }, checked: { state: true },
    notificationSettings: { state: true }, aiPending: { state: true },
  };
  declare hass: Hass;
  declare view: string;
  declare result: Row | Row[] | null;
  declare directory: Directory;
  declare busy: boolean;
  declare error: boolean;
  declare detail: Row | null;
  declare editor: Row | null;
  declare offset: number;
  declare account: string;
  declare aiResult: Row | null;
  declare indexResult: Row[];
  declare effective: Row | null;
  declare manualLines: number;
  declare notificationSettings: Row;
  declare aiPending: boolean;
  declare checked: Set<string>;
  declare mappingHistory: Row[];
  narrow = false;
  filters: Row = {};
  sort = "newest";
  month = "";
  request = 0;

  constructor() {
    super();
    this.view = "overview";
    this.result = null;
    this.directory = {};
    this.busy = false;
    this.error = false;
    this.detail = null;
    this.editor = null;
    this.offset = 0;
    this.account = "";
    this.aiResult = null;
    this.indexResult = [];
    this.effective = null;
    this.manualLines = 1;
    this.notificationSettings = {};
    this.aiPending = false;
    this.checked = new Set();
    this.mappingHistory = [];
  }

  static styles = css`
    :host { display:block; min-height:100%; color:var(--primary-text-color); background:var(--primary-background-color); }
    header { display:flex; align-items:center; gap:12px; padding: 14px 20px; background:var(--app-header-background-color,var(--primary-color)); color:var(--app-header-text-color,white); }
    header h1 { font-size:1.25rem; font-weight:500; margin:0; }
    nav { display:flex; gap:6px; overflow:auto; padding:8px 20px; background:var(--card-background-color); border-bottom:1px solid var(--divider-color); }
    nav button { white-space:nowrap; border-color:transparent; }
    nav [aria-current=page] { border-color:var(--primary-color); color:var(--primary-color); }
    main { max-width:1420px; margin:auto; padding:16px 20px 36px; }
    h2 { font-size:1.45rem; margin:8px 0 16px; }
    h3 { font-size:1rem; margin:18px 0 8px; }
    section, details, form, .table { background:var(--card-background-color); border:1px solid var(--divider-color); border-radius:12px; padding:14px; margin:8px 0; }
    details form { border:0; padding:0; }
    form, .actions { display:flex; gap:10px; align-items:end; flex-wrap:wrap; }
    label { display:grid; gap:4px; font-size:.85rem; max-width:100%; }
    button, select, input, textarea { font:inherit; border:1px solid var(--divider-color); border-radius:8px; padding:8px 10px; color:inherit; background:var(--card-background-color); min-height:36px; box-sizing:border-box; }
    button { cursor:pointer; }
    button:disabled { opacity:.5; cursor:default; }
    button:focus-visible, input:focus-visible, select:focus-visible { outline:2px solid var(--primary-color); outline-offset:2px; }
    textarea { width:min(600px,75vw); }
    fieldset { display:flex; flex-wrap:wrap; gap:8px; width:100%; min-width:0; border:1px solid var(--divider-color); border-radius:8px; }
    pre { white-space: pre-wrap; overflow-wrap: anywhere; }
    .primary { background:var(--primary-color); color:var(--text-primary-color,white); border-color:transparent; }
    .table { overflow:auto; padding:0; }
    table { border-collapse:collapse; width:100%; }
    th, td { padding:10px 12px; text-align:start; border-bottom:1px solid var(--divider-color); }
    th { color:var(--secondary-text-color); font-weight:500; }
    tbody tr:last-child td { border-bottom:0; }
    .error { color:var(--error-color); }
    @media(max-width:600px) {
      main, nav, header { padding-inline:12px; }
      label { flex:1 1 43%; }
      input, select { width:100%; }
    }
  `;

  t(key: string) {
    return labels[key]?.[this.hass?.language?.startsWith("pl") ? 1 : 0] ?? key.replaceAll("_", " ");
  }

  firstUpdated() { void this.load(); }

  async load() {
    const request = ++this.request;
    this.busy = true;
    this.error = false;
    try {
      const directory = await this.hass.callWS<Directory>({ type: "basketiq/query", view: "directory" });
      if (request !== this.request) return;
      this.directory = directory;
      this.account ||= String(directory.accounts[0]?.id ?? "");
      const view = ["categories", "diagnostics"].includes(this.view) ? "directory"
        : this.view === "analytics" ? "overview" : this.view === "settings" ? "rules" : this.view;
      const result = await (["coupons", "loyalty"].includes(view) && !this.account ? Promise.resolve(null)
        : this.hass.callWS<Row | Row[] | null>({
          type: "basketiq/query", view, filters: this.filters, sort: this.sort, offset: this.offset,
          ...(this.account ? { account: this.account } : {}), ...(this.month ? { month: this.month } : {}),
        }));
      if (request === this.request) this.result = result;
      if (view === "prices") {
        const index = await this.hass.callWS<Row[]>({type:"basketiq/query",view:"price_index",filters:this.filters});
        if (request === this.request) this.indexResult = index;
      }
      if (view === "rules") {
        const settings = await this.hass.callWS<Row>({type:"basketiq/query",view:"notification_settings"});
        if (request === this.request) this.notificationSettings = settings;
      }
      if (view === "mapping") {
        const history = await this.hass.callWS<Row[]>({type:"basketiq/query",view:"mapping_history"});
        if (request === this.request) this.mappingHistory = history;
      }
    } catch {
      if (request === this.request) this.error = true;
    } finally {
      if (request === this.request) this.busy = false;
    }
  }

  navigate(view: string) {
    this.view = view;
    this.detail = this.editor = this.aiResult = this.effective = null;
    this.offset = 0;
    this.filters = {};
    this.checked = new Set();
    this.result = null;
    void this.load();
  }

  async edit(operation: string, data: Row, reload = true) {
    if (this.busy) return;
    this.aiPending = ["classify","receipt_image","explain"].includes(operation);
    this.busy = true;
    this.error = false;
    try {
      const result = await this.hass.callWS<Row>({ type: "basketiq/edit", operation, data });
      if (reload) { this.editor = null; this.checked = new Set(); await this.load(); }
      return result;
    } catch {
      this.error = true;
    } finally {
      this.aiPending = false;
      this.busy = false;
    }
  }

  async action(action: string, data: Row = {}) {
    this.error = false;
    try { await this.hass.callService("basketiq", action, data); await this.load(); }
    catch { this.error = true; }
  }

  value(value: unknown, key = "", currency?: string): string {
    if (value === null || value === undefined || value === "") return "—";
    if (typeof value === "boolean") return this.t(value ? "yes" : "no");
    if (typeof value === "object" && "numerator" in value) {
      const ratio = value as { numerator: number; denominator: number };
      return this.value(ratio.numerator / ratio.denominator, key, currency);
    }
    if (typeof value === "number") {
      const money = currency && !["receipts", "known_totals", "incomplete", "unknown_lines", "utilized_percent", "lines", "observations", "reconciled", "unreconciled", "change_percent"].includes(key);
      return new Intl.NumberFormat(this.hass.language, money ? { style:"currency", currency, maximumFractionDigits:4 } : { maximumFractionDigits:4 }).format(money ? value / 100 : value);
    }
    return ["status","scope","kind","purpose"].includes(key) ? this.t(String(value)) : String(value);
  }

  table(data: Row[], columns: string[], options?: { action?: string; run: (row: Row) => void; money?: boolean; select?: (row: Row) => string | undefined }) {
    if (!data.length) return html`<p>${this.t("empty")}</p>`;
    return html`<div class="table"><table><thead><tr>
      ${options?.select ? html`<th scope="col">${this.t("selected")}</th>` : nothing}
      ${columns.map(key => html`<th scope="col">${this.t(key)}</th>`)}
      ${options?.action ? html`<th scope="col">${this.t(options.action)}</th>` : nothing}
      </tr></thead><tbody>${data.map(row => html`<tr>
      ${options?.select ? html`<td>${options.select(row) ? html`<input type="checkbox"
        aria-label=${`${this.t("selected")} ${row.name ?? ""}`}
        .checked=${this.checked.has(options.select(row)!)} @change=${(event: Event) => {
          const key = options.select!(row)!;
          const items = new Set(this.checked);
          if ((event.target as HTMLInputElement).checked) items.add(key);
          else items.delete(key);
          this.checked = items;
        }}>` : nothing}</td>` : nothing}
      ${columns.map(key => html`<td>${this.value(row[key], key, options?.money ? String(row.currency || "") : undefined)}</td>`)}
      ${options?.action ? html`<td><button @click=${() => options.run(row)}>${this.t(options.action)}</button></td>` : nothing}
      </tr>`)}</tbody></table></div>`;
  }

  select(key: string, values: Row[], chosen = "", blank = true) {
    return html`<label>${this.t(key.replace(/\d+$/, ""))}<select name=${key} .value=${chosen} ?required=${!blank}>
      ${blank ? html`<option value="">${this.t("any")}</option>` : nothing}
      ${values.map(row => html`<option .value=${String(row.id)} ?selected=${chosen === row.id}>${row.name}</option>`)}
    </select></label>`;
  }

  choices(keys: string[]): Row[] { return keys.map(id => ({ id, name: this.t(id) })); }

  formData(event: SubmitEvent): Record<string, string> {
    event.preventDefault();
    return Object.fromEntries(new FormData(event.currentTarget as HTMLFormElement)) as Record<string, string>;
  }

  filtersForm() {
    const dirs = this.directory;
    const search = String(this.filters.search ?? "");
    return html`<form @submit=${(event: SubmitEvent) => {
      const { sort, ...values } = this.formData(event);
      this.sort = sort || "newest";
      this.filters = Object.fromEntries(Object.entries(values).filter(([, value]) => value !== "")
        .map(([key, value]) => [key, ["minimum","maximum"].includes(key) ? Number(value) : value]));
      this.offset = 0;
      this.editor = null;
      this.checked = new Set();
      void this.load();
    }}>
      <label>${this.t("search")}<input name="search" .value=${search} maxlength="191"></label>
      ${["start", "end"].map(key => html`<label>${this.t(key)}<input name=${key} type="date" .value=${String(this.filters[key] ?? "")}></label>`)}
      ${this.select("account", dirs.accounts ?? [], String(this.filters.account ?? ""))}
      ${this.select("retailer", [...new Set((dirs.accounts ?? []).map(row => row.retailer))].map(id => ({ id, name: id })), String(this.filters.retailer ?? ""))}
      ${this.select("member", dirs.members ?? [], String(this.filters.member ?? ""))}
      ${this.select("category", dirs.categories ?? [], String(this.filters.category ?? ""))}
      ${this.select("product", dirs.products ?? [], String(this.filters.product ?? ""))}
      ${this.select("equivalent", dirs.groups ?? [], String(this.filters.equivalent ?? ""))}
      ${this.view === "receipts" ? html`${["minimum", "maximum"].map(key => html`<label>${this.t(key)}
        <input type="number" step="1" name=${key} .value=${String(this.filters[key] ?? "")}></label>`)}
        ${this.select("sort", this.choices(["newest","oldest","highest"]), this.sort, false)}` : nothing}
      <button class="primary">${this.t("search")}</button>
    </form>`;
  }

  async receipt(row: Row) {
    this.error = false;
    try { this.detail = await this.hass.callWS<Row>({type:"basketiq/query", view:"receipt", account:row.account, external:row.external}); }
    catch { this.error = true; }
  }

  catalogEditor(kind: string) {
    const edit = this.editor?.kind === kind ? this.editor : null;
    return html`<form @submit=${(event: SubmitEvent) => {
      const data = this.formData(event);
      void this.edit("catalog", { kind, name: data.name,
        ...(edit ? {key:edit.id} : {}), ...(kind === "category" ? {parent:data.parent || null, archived:!!data.archived} : {}),
        ...(kind === "product" ? {category:data.category || null, equivalent:data.equivalent || null} : {}) });
    }}>
      <label>${this.t(kind)}<input name="name" required maxlength="191" .value=${String(edit?.name ?? "")}></label>
      ${kind === "category" ? html`${this.select("parent", this.directory.categories ?? [], String(edit?.parent ?? ""))}
        <label>${this.t("archived")}<input name="archived" type="checkbox" .checked=${Boolean(edit?.archived)}></label>` : nothing}
      ${kind === "product" ? html`${this.select("category", this.directory.categories ?? [], String(edit?.category ?? ""))}
        ${this.select("equivalent", this.directory.groups ?? [], String(edit?.equivalent ?? ""))}` : nothing}
      <button class="primary">${this.t(edit ? "save" : "create")}</button>
      ${edit ? html`<button type="button" @click=${() => {this.editor = null;}}>${this.t("close")}</button>` : nothing}
    </form>`;
  }

  mapping(data: Row[]) {
    return html`
      ${this.view === "mapping" ? html`<details><summary>${this.t("history")}</summary>
        ${this.table(this.mappingHistory.map(row => ({...row,previous_mapping:row.previous})), ["stamp","assignment","previous_mapping","current"], {action:"undo",run:row => void this.edit("undo",{change:row.id})})}
      </details>` : nothing}
      <details><summary>${this.t("product")}</summary>
        ${this.catalogEditor("product")}
        ${this.table(this.directory.products ?? [], ["name","category","equivalent"], {action:"edit",run:row => {this.editor = {...row,kind:"product"};}})}
      </details>
      <details><summary>${this.t("merge_product")}</summary>
        <form @submit=${(event: SubmitEvent) => void this.edit("merge_product", this.formData(event))}>
          ${this.select("source", this.directory.products ?? [], "", false)}
          ${this.select("destination", this.directory.products ?? [], "", false)}
          <button>${this.t("merge_product")}</button>
        </form>
      </details>
      ${this.table(data, ["name","retailer","occurrences","canonical_name"], {action:"edit", select:row => String(row.sample_item), run:row => {this.editor = {...row, kind:"assignment"}; this.aiResult = null;}})}
      ${this.checked.size ? html`<form @submit=${(event: SubmitEvent) => {
        const {product} = this.formData(event);
        void this.edit("assign",{assignments:[...this.checked].map(target => ({scope:"item",target,canonical:product}))});
      }}>
        ${this.select("product",this.directory.products ?? [],"",false)}
        <button class="primary">${this.t("bulk_mapping")} (${this.checked.size})</button>
      </form>` : nothing}
      ${this.editor?.kind === "assignment" ? html`
        <form @submit=${(event: SubmitEvent) => {
          const values = this.formData(event), row = this.editor!;
          const target = row[{item:"sample_item",retailer_product:"product",gtin:"gtin"}[values.scope] ?? ""];
          void this.edit("assign", {assignments:[{scope:values.scope,target,canonical:values.product || null}]});
        }}>
          <strong>${this.editor.name}</strong>
          ${this.select("scope", this.choices(["item", ...(this.editor.product ? ["retailer_product"] : []), ...(this.editor.gtin ? ["gtin"] : [])]), "item", false)}
          ${this.select("product", this.directory.products ?? [],
            String(this.editor.canonical ?? this.directory.products?.find(row => String(row.name).toLowerCase().trim() === String(this.editor?.name).toLowerCase().trim())?.id ?? ""))}
          <button class="primary">${this.t("assignments")}</button>
        </form>
        ${this.editor.product ? html`<details><summary>${this.t("package")}</summary>
          <form @submit=${(event: SubmitEvent) => {
            const values = this.formData(event);
            void this.edit("package",{...values,count:Number(values.count),product:this.editor?.product});
          }}>
            <label>${this.t("size")}<input name="size" required></label>
            ${this.select("unit", this.choices(["g","kg","ml","l","piece"]), "ml", false)}
            <label>${this.t("count")}<input type="number" name="count" min="1" max="1000" value="1" required></label>
            <button>${this.t("save")}</button>
          </form>
        </details>` : nothing}
        ${Object.keys(this.hass.states).some(entity => entity.startsWith("ai_task.")) ? html`
          <details><summary>${this.t("ai_classify")}</summary><p>${this.t("ai_notice")}</p>
          <form @submit=${async (event: SubmitEvent) => {
            const values = this.formData(event);
            this.aiResult = await this.edit("classify", {entity:values.ai,item:this.editor?.sample_item}, false) ?? null;
          }}>
            ${this.select("ai", Object.keys(this.hass.states).filter(entity => entity.startsWith("ai_task.")).map(id => ({id, name:id})), "", false)}
            <button>${this.t("ai_classify")}</button>
          </form>
          ${this.aiResult ? this.table([this.aiResult], ["normalized_name","category","group","model_confidence","explanation"]) : nothing}
          </details>` : nothing}` : nothing}`;
  }

  budget(data: Row[]) {
    return html`<form @submit=${(event: SubmitEvent) => {
      const {month} = this.formData(event); this.month = month; void this.load();
    }}><label>${this.t("date")}<input type="month" name="month" .value=${this.month}></label><button>${this.t("refresh")}</button></form>
    ${this.table(data, ["name","currency","scope","actual","remaining","utilized_percent","forecast","daily_allowance","expected_overspending"],
      {money:true, action:"edit", run:row => {this.editor = row;}})}
    <form @submit=${(event: SubmitEvent) => {
      const {amount, threshold, ...values} = this.formData(event);
      void this.edit("budget", {...values, amount:Number(amount), threshold:Number(threshold)});
    }}>
      ${["name","currency","target"].map(key => html`<label>${this.t(key)}<input name=${key} .value=${String(this.editor?.[key] ?? "")} ?required=${key !== "target"}></label>`)}
      ${this.select("scope", this.choices(["household","category","equivalent","product","member","retailer"]), String(this.editor?.scope ?? "household"), false)}
      <label>${this.t("period")}<input type="month" name="period" .value=${String(this.editor?.period ?? "")}></label>
      <label>${this.t("amount_minor")}<input name="amount" type="number" min="1" .value=${String(this.editor?.amount ?? "")} required></label>
      <label>${this.t("threshold")}<input name="threshold" type="number" min="1" max="100" .value=${String(this.editor?.threshold ?? 80)} required></label>
      <button class="primary">${this.t("save")}</button>
    </form>`;
  }

  imageForm() {
    const entities = Object.keys(this.hass.states).filter(entity => entity.startsWith("ai_task."));
    if (!entities.length) return nothing;
    return html`<details><summary>${this.t("receipt_image")}</summary><p>${this.t("image_notice")}</p>
      <form @submit=${async (event: SubmitEvent) => {
        const {ai, source} = this.formData(event);
        this.aiResult = await this.edit("receipt_image",{entity:ai,source},false) ?? null;
      }}>
        ${this.select("ai",entities.map(id => ({id,name:id})),"",false)}
        <label>${this.t("source")}<input name="source" placeholder="media-source://media_source/local/receipt.jpg" maxlength="512" required></label>
        <button>${this.t("receipt_image")}</button>
      </form>
      ${this.aiResult?.draft ? html`
        ${this.aiResult.valid ? nothing : html`<p class="error">${this.t("correct_draft")}</p>`}
        <form @submit=${(event: SubmitEvent) => {
          void this.edit("import",{...this.formData(event),format:"json"}).then(() => {if (!this.error) this.aiResult = null;});
        }}>
          <label>${this.t("review_receipt")}<textarea name="source" rows="10" maxlength="500000" required .value=${String(this.aiResult.draft)}></textarea></label>
          <button>${this.t("import")}</button>
        </form>` : nothing}
    </details>`;
  }

  manualForm() {
    return html`<details><summary>${this.t("manual_receipt")}</summary><form @submit=${(event: SubmitEvent) => {
      const fields = this.formData(event);
      const items = Array.from({length:this.manualLines}, (_, index) => ({
        name:fields[`name${index}`], quantity:fields[`quantity${index}`], unit:fields[`unit${index}`],
        total:Number(fields[`total${index}`]), refund:fields[`refund${index}`] === "on",
      }));
      void this.edit("import",{format:"json",source:JSON.stringify({
        external:fields.external,purchased:fields.purchased,currency:fields.currency.toUpperCase(),
        total:Number(fields.total),items,
      })});
    }}>
      <label>${this.t("external")}<input name="external" maxlength="191" required></label>
      <label>${this.t("date")}<input type="datetime-local" name="purchased" required></label>
      <label>${this.t("currency")}<input name="currency" maxlength="3" pattern="[A-Za-z]{3}" required></label>
      <label>${this.t("total")}<input type="number" step="1" name="total" required></label>
      ${Array.from({length:this.manualLines}, (_, index) => html`
        <fieldset><legend>${this.t("item")} ${index + 1}</legend>
          <label>${this.t("name")}<input name=${`name${index}`} maxlength="191" required></label>
          <label>${this.t("quantity")}<input name=${`quantity${index}`} value="1" required></label>
          ${this.select(`unit${index}`,this.choices(["piece","g","kg","ml","l"]),"piece",false)}
          <label>${this.t("amount")}<input type="number" step="1" name=${`total${index}`} required></label>
          <label>${this.t("refund")}<input type="checkbox" name=${`refund${index}`}></label>
        </fieldset>`)}
      <button type="button" ?disabled=${this.manualLines >= 100} @click=${() => {this.manualLines++;}}>${this.t("add_line")}</button>
      <button class="primary">${this.t("save")}</button>
    </form></details>`;
  }

  importForm() {
    return html`<details><summary>${this.t("import")}</summary>
      <form @submit=${(event: SubmitEvent) => void this.edit("import", this.formData(event))}>
        ${this.select("format", this.choices(["json","csv"]), "json", false)}
        <label>${this.t("source")}<textarea name="source" rows="5" maxlength="500000" required></textarea></label>
        <button class="primary">${this.t("import")}</button>
      </form>
    </details>`;
  }

  automationForm() {
    return html`<details><summary>${this.t("todo_complete")}</summary>
      <form @submit=${(event: SubmitEvent) => {
        const {equivalent, enabled} = this.formData(event);
        void this.edit("rule",{scope:"equivalent",target:equivalent,purpose:"todo_complete",enabled:enabled === "enabled"});
      }}>
        ${this.select("equivalent",this.directory.groups ?? [],"",false)}
        ${this.select("enabled",this.choices(["enabled","excluded"]),"excluded",false)}
        <button>${this.t("save")}</button>
      </form>
    </details><details><summary>${this.t("automation")}</summary>
      <form @submit=${(event: SubmitEvent) => {
        const values = this.formData(event);
        void this.edit("automation",{equivalent:values.equivalent,add_enabled:!!values.add_enabled,
          lead_days:Number(values.lead_days),minimum_confidence:Number(values.minimum_confidence)});
      }}>
        ${this.select("equivalent",this.directory.groups ?? [],"",false)}
        <label>${this.t("add_enabled")}<input type="checkbox" name="add_enabled"></label>
        <label>${this.t("lead_days")}<input type="number" name="lead_days" min="0" max="3" value="2" required></label>
        <label>${this.t("minimum_confidence")}<input type="number" name="minimum_confidence" min="1" max="100" value="70" required></label>
        <button class="primary">${this.t("save")}</button>
      </form>
    </details>`;
  }

  notificationForm() {
    const entities = Object.keys(this.hass.states).filter(entity => entity.startsWith("notify."));
    const kinds = ["budget_threshold","budget_exceeded","predicted_overspending","unmapped_product",
      "restricted_purchase","auth_failure","sync_failure","expiring_coupon","new_receipt","new_coupon"];
    const settings = this.notificationSettings;
    return html`<details><summary>${this.t("notifications")}</summary><form @submit=${(event: SubmitEvent) => {
        const data = this.formData(event);
        void this.edit("notification_settings",{
          entity:data.notify_entity, cooldown:Number(data.cooldown), quiet_start:data.quiet_start, quiet_end:data.quiet_end,
          snooze_until:data.snooze_until,kinds:kinds.filter(kind => data[kind] === "on"),
        });
      }}>
        ${this.select("notify_entity",entities.map(id => ({id,name:id})),String(settings.entity ?? ""))}
        <label>${this.t("cooldown")}<input type="number" min="0" max="1440" name="cooldown" .value=${String(settings.cooldown ?? 0)} required></label>
        ${["quiet_start","quiet_end"].map(key => html`<label>${this.t(key)}<input type="time" name=${key} .value=${String(settings[key] ?? "")}></label>`)}
        <label>${this.t("snooze_until")}<input type="date" name="snooze_until" .value=${String(settings.snooze_until ?? "")}></label>
        <fieldset><legend>${this.t("notifications")}</legend>${kinds.map(kind => html`<label>${this.t(kind)}
          <input type="checkbox" name=${kind} .checked=${((settings.kinds ?? []) as string[]).includes(kind)}></label>`)}</fieldset>
        <button class="primary">${this.t("save")}</button>
      </form></details>`;
  }

  couponFilter() {
    return html`<details><summary>${this.t("coupon_auto")}</summary><p>${this.t("coupon_auto_note")}</p>
      <form @submit=${(event: SubmitEvent) => {
        const {account, enabled} = this.formData(event);
        void this.edit("rule",{scope:account ? "account" : "household",target:account || "household",
          purpose:"coupon_auto",enabled:enabled === "inherit" ? null : enabled === "enabled"});
      }}>
        ${this.select("account",this.directory.accounts ?? [])}
        ${this.select("enabled",this.choices(["enabled","excluded","inherit"]),"enabled",false)}
        <button>${this.t("save")}</button>
      </form>
      ${Object.entries({product:"products",group:"groups",category:"categories"}).map(([scope,key]) => html`
        <form @submit=${(event: SubmitEvent) => {
          const values = this.formData(event);
          void this.edit("rule",{scope,target:values[scope],purpose:"coupon_auto",enabled:values.enabled === "enabled"});
        }}>
          ${this.select(scope,this.directory[key] ?? [],"",false)}
          ${this.select("enabled",this.choices(["enabled","excluded"]),"enabled",false)}
          <button>${this.t("save")}</button>
        </form>`)}
    </details>`;
  }

  aiAnalysis() {
    const entities = Object.keys(this.hass.states).filter(entity => entity.startsWith("ai_task."));
    if (!entities.length) return nothing;
    return html`<details><summary>${this.t("ai_analysis")}</summary><p>${this.t("ai_analysis_notice")}</p>
      <form @submit=${async (event: SubmitEvent) => {
        const {ai, period} = this.formData(event);
        this.aiResult = await this.edit("explain", {entity:ai,period}, false) ?? null;
      }}>
        ${this.select("ai",entities.map(id => ({id,name:id})),"",false)}
        ${this.select("period",this.choices(["week","month"]),"week",false)}
        <button>${this.t("ai_analysis")}</button>
      </form>
      ${this.aiResult?.explanation ? html`<p>${this.aiResult.explanation}</p>` : nothing}
      ${this.aiResult?.facts ? this.table(((this.aiResult.facts as Row).comparison ?? []) as Row[],
          ["currency","previous_period","current","change_percent"],{money:true,run:() => {}}) : nothing}
    </details>`;
  }

  content() {
    const data = Array.isArray(this.result) ? this.result : [];
    const result = this.result as Row | null;
    switch (this.view) {
      case "overview":
      case "analytics":
        return html`
          ${this.table((result?.currency_totals ?? []) as Row[], ["currency","actual_paid","known_savings","receipts","average_basket","median_basket","incomplete"], {money:true,run:() => {}})}
          ${this.table((result?.expenditure ?? []) as Row[], ["currency","product_expenditure","analyzed_expenditure","excluded_expenditure","returns","unknown_lines"], {money:true,run:() => {}})}
          ${this.table((result?.reconciliation ?? []) as Row[], ["currency","reconciled","unreconciled"])}
          ${this.view === "analytics" ? this.aiAnalysis() : nothing}
          ${this.view === "analytics" ? html`<h3>${this.t("comparison")}</h3>
            ${this.table((result?.comparison ?? []) as Row[], ["currency","reference_start","reference_end","previous_period","current","change_percent"], {money:true,run:() => {}})}` : nothing}
          ${this.view === "analytics" ? ["daily","weekly","monthly","annual"].map(key => html`
            <details><summary>${this.t(key)}</summary>${this.table((result?.[key] ?? []) as Row[], ["period","currency","actual_paid","receipts"], {money:true,run:() => {}})}</details>`) : nothing}
          ${this.view === "analytics" ? ["category","retailer","member","product","adjustments"].map(key => html`
            <h3>${this.t(key)}</h3>${this.table((result?.[key] ?? []) as Row[], [key === "adjustments" ? "kind" : "target","currency","amount"], {money:true,run:() => {}})}`) : nothing}`;
      case "receipts":
        if (this.detail) return html`<section><button @click=${() => {this.detail = null;}}>${this.t("close")}</button>
          <h3>${this.detail.purchased} · ${this.value(this.detail.total, "total", String(this.detail.currency ?? ""))}</h3>
          <p>${[this.detail.account_name,this.detail.retailer,this.detail.store_name].filter(Boolean).join(" · ")}</p>
          <p>${this.t(this.detail.complete ? "complete" : "incomplete")}</p>
          ${this.detail.reconciliation ? this.table([{...(this.detail.reconciliation as Row),currency:this.detail.currency}],
            ["status","difference","product_expenditure","deposits","returns"],{money:true,run:() => {}}) : nothing}
          ${!this.detail.complete ? html`<button @click=${async () => {
            const row = this.detail!;
            await this.edit("retry_receipt",{account:row.account,external:row.external},false);
            if (!this.error) await this.receipt(row);
          }}>${this.t("retry")}</button>` : nothing}
          ${this.table(((this.detail.items ?? []) as Row[]).map(row => ({...row,currency:this.detail?.currency})), ["name","quantity","unit","price","total","refund"], {money:true,action:"effective_rule",run:row => {this.editor = row; this.effective = null;}})}
          ${this.editor?.id ? html`<form @submit=${async (event: SubmitEvent) => {
            const values = this.formData(event);
            if (values.effect === "inspect") {
              this.effective = await this.edit("effective_rule",{item:this.editor?.id,purpose:values.purpose},false) ?? null;
            } else {
              await this.edit("rule",{scope:"item",target:this.editor?.id,purpose:values.purpose,
                enabled:values.effect === "inherit" ? null : values.effect === "enabled"},false);
              this.effective = await this.edit("effective_rule",{item:this.editor?.id,purpose:values.purpose},false) ?? null;
            }
          }}>
            <strong>${this.editor.name}</strong>
            ${this.select("purpose",this.choices(["spending","budgets","predictions","prices","todo","index","notifications","restricted"]),"spending",false)}
            ${this.select("effect",this.choices(["inspect","enabled","excluded","inherit"]),"inspect",false)}
            <button>${this.t("effective_rule")}</button>
          </form>` : nothing}
          ${this.effective ? this.table([this.effective],["purpose","included","scope","target"]) : nothing}
          ${this.table((this.detail.adjustments ?? []) as Row[], ["kind","name","amount"])}
          ${this.detail.document_text ? html`<details><summary>${this.t("document_text")}</summary><pre>${this.detail.document_text}</pre></details>` : nothing}</section>`;
        return html`${this.manualForm()}${this.importForm()}${this.imageForm()}${this.table(data, ["purchased","account_name","retailer","total","complete"],
          {money:true, action:"receipt", run:row => void this.receipt(row)})}`;
      case "products":
      case "mapping": return this.mapping(data);
      case "categories": return html`
        <details><summary>${this.t("merge_category")}</summary>
          <form @submit=${(event: SubmitEvent) => void this.edit("merge_category",this.formData(event))}>
            ${this.select("source",this.directory.categories ?? [],"",false)}
            ${this.select("destination",this.directory.categories ?? [],"",false)}
            <button>${this.t("merge_category")}</button>
          </form>
        </details>
        ${this.catalogEditor("category")}
        ${this.table(this.directory.categories ?? [], ["name","parent","archived"], {action:"edit",run:row => {this.editor = {...row,kind:"category"};}})}
        ${this.catalogEditor("group")}
        ${this.table(this.directory.groups ?? [], ["name","id"], {action:"edit",run:row => {this.editor = {...row,kind:"group"};}})}`;
      case "coupons": return html`${this.couponFilter()}
        ${this.table(data, ["title","status","start","end","kind"], {action:"coupon_link",run:row => {this.editor = row;}})}
        ${this.editor ? html`<section><h3>${this.editor.title}</h3>
          ${this.table((this.editor.matches ?? []) as Row[], ["scope","target"], {
            action:"remove",run:row => void this.edit("coupon_link",{coupon:this.editor?.id,scope:row.scope,target:row.target,enabled:false})
          })}
          ${Object.entries({product:"products",group:"groups",category:"categories"}).map(([scope, key]) => html`
            <form @submit=${(event: SubmitEvent) => {
              const values = this.formData(event);
              void this.edit("coupon_link",{coupon:this.editor?.id,scope,target:values[scope],enabled:true});
            }}>
              ${this.select(scope,this.directory[key] ?? [],"",false)}<button>${this.t("coupon_link")}</button>
            </form>`)}
        </section>` : nothing}`;
      case "loyalty": return result ? this.table([result], ["card","balance"]) : html`<p>${this.t("empty")}</p>`;
      case "prices": return html`<h3>${this.t("historical_prices")}</h3>
        ${this.table(data, ["name","retailer","currency","unit","last_observed","last","min","max","median","average","change_percent","observations"],
          {money:true,action:"history_price",run:row => {this.editor = row;}})}
        ${this.editor?.history ? this.table((this.editor.history as Row[]).map(row => ({...row,currency:this.editor?.currency})),
          ["date","price"],{money:true,run:() => {}}) : nothing}
        <h3>${this.t("price_index")}</h3><p>${this.t("index_note")}</p>
        ${this.table(this.indexResult, ["currency","reference_start","reference_end","index","coverage_percent","reference_products","comparable"])}`;
      case "budgets": return this.budget(data);
      case "predictions": return html`<p>${this.t("model")}</p>
        ${this.table(data, ["name","unit","last_purchase","last_quantity","typical_interval_days","daily_consumption_estimate","next_purchase","suggested_quantity","status","confidence","purchase_days"],
          {action:"stock_override",run:row => {this.editor = row;}})}
        ${this.editor?.group ? html`<form @submit=${(event: SubmitEvent) => {
          const values = this.formData(event);
          void this.edit("stock_override",{equivalent:this.editor?.group,unit:this.editor?.unit,
            quantity:values.quantity || null,interval:values.interval ? Number(values.interval) : null});
        }}>
          <strong>${this.editor.name} · ${this.editor.unit}</strong>
          <label>${this.t("stock_override")}<input name="quantity" inputmode="decimal"></label>
          <label>${this.t("interval")}<input name="interval" type="number" min="1" max="366"></label>
          <button>${this.t("save")}</button>
        </form>` : nothing}`;
      case "suggestions": return html`${this.automationForm()}<button class="primary" @click=${() => void this.edit("generate",{})}>${this.t("generate")}</button>
        ${this.table(data, ["name","quantity","unit","predicted","status","confidence"], {action:"edit",select:row => ["pending","accepted","snoozed"].includes(String(row.status)) ? String(row.id) : undefined,run:row => {this.editor = row;}})}
        ${this.checked.size ? html`<form @submit=${(event: SubmitEvent) => {
          const {status} = this.formData(event);
          void this.edit("suggestions",{keys:[...this.checked],status});
        }}>
          ${this.select("status",this.choices(["accepted","rejected","added"]),"accepted",false)}
          <button class="primary">${this.t("bulk_shopping")} (${this.checked.size})</button>
        </form>` : nothing}
        ${this.editor?.coupons ? html`<h3>${this.t("applicable_coupons")}</h3>
          ${this.table(this.editor.coupons as Row[],["title","retailer","status","start","end"])}` : nothing}
        ${this.editor && ["pending","accepted","snoozed"].includes(String(this.editor.status)) ? html`
          <form @submit=${(event: SubmitEvent) => {
            const values = this.formData(event);
            void this.edit("suggestions",{keys:[this.editor?.id],name:values.name,quantity:values.quantity,status:values.status,...(values.snooze ? {snooze:values.snooze} : {})});
          }}>
            <label>${this.t("name")}<input name="name" required maxlength="191" .value=${String(this.editor.name)}></label>
            <label>${this.t("quantity")}<input name="quantity" required .value=${String(this.editor.quantity)}></label>
            ${this.select("status", this.choices(["added","accepted","rejected","snoozed"]), "added", false)}
            <label>${this.t("snoozed")}<input name="snooze" type="date"></label>
            <button class="primary">${this.t("save")}</button>
          </form>` : nothing}`;
      case "settings": return html`${this.notificationForm()}
        <button @click=${() => void this.action("export")}>${this.t("export")}</button>
        <form @submit=${(event: SubmitEvent) => {
          const { enabled, ...values } = this.formData(event);
          void this.edit("rule", {...values,enabled:enabled === "inherit" ? null : enabled === "enabled"});
        }}>
          ${this.select("scope", this.choices(["item","receipt","product","equivalent","category","account","retailer"]), "category", false)}
          <label>${this.t("target")}<input name="target" required .value=${String(this.editor?.target ?? "")}></label>
          ${this.select("purpose", this.choices(["spending","budgets","frequency","inventory","predictions","todo","prices","index","notifications","restricted","ai"]), "spending", false)}
          ${this.select("enabled", this.choices(["enabled","excluded","inherit"]), "excluded", false)}
          <button class="primary">${this.t("save")}</button>
        </form>
        ${this.table(data, ["scope","target","purpose","included"])}
        <h3>${this.t("categories")}</h3>${this.table(this.directory.categories ?? [], ["id","name"])}
        <h3>${this.t("products")}</h3>${this.table(this.directory.products ?? [], ["id","name"])}
        <h3>${this.t("account")}</h3>${this.table(this.directory.accounts ?? [], ["id","name","retailer","member"])}`;
      default:
        return this.table((this.directory.freshness ?? []).map(row => ({...row,account:this.directory.accounts?.find(a => a.id === row.account)?.name ?? row.account})),
          ["account","success","problem"]);
    }
  }

  render() {
    const pageable = ["receipts","products","mapping","coupons","prices","predictions","suggestions","settings"].includes(this.view) && !this.detail;
    return html`<header><ha-menu-button .hass=${this.hass} .narrow=${this.narrow}></ha-menu-button><h1>BasketIQ</h1></header>
      <nav aria-label="BasketIQ">${views.map(view => html`<button aria-current=${this.view === view ? "page" : "false"} @click=${() => this.navigate(view)}>${this.t(view)}</button>`)}</nav>
      <main aria-busy=${this.busy}>
        <div class="actions"><h2>${this.t(this.view)}</h2><button @click=${() => void this.load()} ?disabled=${this.busy}>${this.t("refresh")}</button></div>
        ${["receipts","products","mapping","prices","analytics","predictions"].includes(this.view) && !this.detail ? this.filtersForm() : nothing}
        ${["coupons","loyalty"].includes(this.view) ? html`<form @change=${(event: Event) => {
          this.account = (event.target as HTMLSelectElement).value; this.offset = 0; void this.load();
        }}>${this.select("account", this.directory.accounts ?? [], this.account, false)}</form>` : nothing}
        ${this.error ? html`<p class="error" role="alert">${this.t("failed")}</p>` : nothing}
        ${this.busy ? html`<p role="status">${this.t("loading")}</p>` : nothing}
        ${this.aiPending ? html`<button @click=${() => void this.hass.callWS({type:"basketiq/edit",operation:"cancel_ai",data:{}})}>${this.t("cancel_ai")}</button>` : nothing}
        ${!this.busy || this.result ? this.content() : nothing}
        ${pageable ? html`<div class="actions">
          <button ?disabled=${!this.offset || this.busy} @click=${() => {this.offset -= 25; void this.load();}}>${this.t("previous")}</button>
          <button ?disabled=${!Array.isArray(this.result) || this.result.length < 25 || this.busy} @click=${() => {this.offset += 25; void this.load();}}>${this.t("next")}</button>
        </div>` : nothing}
      </main>`;
  }
}
customElements.define("basketiq-panel", BasketPanel);
