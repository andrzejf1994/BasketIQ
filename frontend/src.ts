import {categoryTree,mappings,nameEditor} from "./classification";
import {suggestionsView} from "./suggestionsView";
import {priceView} from "./priceView";
import {receiptView} from "./receiptView";
import { LitElement, html, nothing } from "lit";

interface Hass {
  config?:{time_zone?:string};themes?:{darkMode?:boolean};
  language: string;
  states: Record<string, unknown>;
  callWS<T>(request: Record<string, unknown>): Promise<T>;
  callService(domain: string, action: string, data?: Record<string, unknown>): Promise<unknown>;
}
import {labels} from "./labels";
import {theme} from "./theme";
import {rows,icon,retailer,minor,dateLabel,localDay,type Row} from "./format";
import {dashboard,receiptList,priceCharts} from "./dashboard";
import {sections,nav,subnav,sectionOf,accountCards,couponCards,products} from "./sections";
type Directory=Record<string,Row[]>;
export class BasketPanel extends LitElement {
  nameOffset=0;
  nameFilters:Row={};
  declare categoryTerm:string;
  static properties = {
    categoryTerm:{state:true},
    inbox:{state:true},extra:{state:true},selected:{state:true},hint:{state:true},notice:{state:true},scope:{state:true},period:{state:true},syncing:{state:true},
    hass: { attribute: false }, view: { state: true }, result: { state: true }, directory: { state: true },
    busy: { state: true }, error: { state: true }, detail: { state: true }, editor: { state: true },
    offset: { state: true }, account: { state: true }, aiResult: { state: true },
    indexResult: { state: true }, mappingHistory: { state: true }, effective: { state: true }, manualLines: { state: true }, checked: { state: true },
    notificationSettings: { state: true }, aiPending: { state: true },
    splitRows: { state: true }, splitSource: { state: true }, splitOffset: { state: true }, splitSelection: { state: true }, similarityRows: { state: true }, priceResult: { state: true }, todoDestinations: { state: true }, shrinkage: { state: true }, aiQueue: { state: true }, aiCounts: { state: true }, aiOffset: { state: true }, pdfPages: { state: true }, priceProducts: { state: true }, priceBarcode: { state: true }, splitHistory: { state: true },
  };
  declare hass: Hass;
  declare view: string;
  declare result: Row | Row[] | null;
  declare directory: Directory;
  declare inbox:Record<string,Row[]>;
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
  declare splitRows: Row[];
  declare splitSource: string;
  declare splitOffset: number;
  declare splitSelection: Set<string>;
  declare similarityRows: Row[];
  declare priceResult: Row | null;
  declare todoDestinations: Row;
  declare shrinkage: Row[];
  declare aiQueue: Row[];
  declare aiCounts: Row;
  declare aiOffset: number;
  declare pdfPages: number;
  declare priceProducts: Row[];
  declare priceBarcode: string;
  declare splitHistory: Row[];
  narrow = false;
  filters: Row = {};
  sort = "newest";
  month = "";
  request = 0;

  constructor() {
    super();this.categoryTerm="";
    this.view="overview";this.inbox={};this.extra={};this.selected=null;this.notice=this.hint=this.syncing=this.scope="";this.period="month_now";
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
    this.splitRows = [];
    this.splitSource = "";
    this.splitOffset = 0;
    this.splitSelection = new Set<string>();
    this.similarityRows = [];
    this.priceResult = null;
    this.todoDestinations = {};
    this.shrinkage = [];
    this.aiQueue = [];
    this.aiCounts = {};
    this.aiOffset = 0;
    this.pdfPages = 0;
    this.priceProducts = [];
    this.priceBarcode = "";
    this.splitHistory = [];
  }

  static styles=theme;
  declare extra:Row;
  declare hint:string;
  declare notice:string;
  declare selected:Row|null;
  declare period:string;
  declare scope:string;
  declare syncing:string;
  timer?:number;
  statusTimer?:number;
  periodFilters:Row={};
  zone(){return this.hass.config?.time_zone}
  date(v:unknown){return dateLabel(v,this.zone())}
  lookup(scope:string,id:unknown){
    if(scope==="retailer")return retailer(id);
    const key=({category:"categories",equivalent:"groups",group:"groups",product:"products",canonical:"products",parent:"categories",member:"members",account:"accounts"} as Record<string,string>)[scope];
    return this.directory[key]?.find(r=>r.id===id)?.name??this.t(id?"unknown":"unmapped");
  }
  targets(scope:string){
    return scope==="retailer"?this.retailers():this.directory[scope==="category"?"categories":scope==="equivalent"?"groups":scope+"s"]??[];
  }
  retailers(){return [...new Set((this.directory.accounts??[]).map(r=>r.retailer))].map(id=>({id,name:retailer(id)}))}
  stale(){return this.directory.accounts?.some(r=>r.retailer!=="manual"&&(!r.enabled||(r.sync as Row)?.status!=="success"))}
  dates(period:string){
    const end=localDay(this.zone()),day=new Date(end);
    if(period==="month_now")day.setUTCDate(1);else day.setUTCDate(day.getUTCDate()-Number(period.slice(4))+1);
    return {start:day.toISOString().slice(0,10),end};
  }
  setPeriod(key:string,v:string){
    if(key==="period"){
      this.period=v;
      if(v!=="custom")Object.assign(this.periodFilters,this.dates(v));
    }else if(v)this.periodFilters[key]=v;else delete this.periodFilters[key];
    if(key==="retailer")delete this.periodFilters.account;
    if(String(this.periodFilters.start)>String(this.periodFilters.end)){this.error=true;return}
    this.filters={...this.periodFilters};
    void this.load();
  }
  toolbar(){
    const filters=this.periodFilters;
    return html`<div class="tools">${["period","retailer","account"].map(key=>{
      const list=key==="period"?this.choices(["month_now","last30","last90","last365","custom"]):key==="retailer"?this.retailers():(this.directory.accounts??[]).filter(r=>!filters.retailer||r.retailer===filters.retailer);
      const current=key==="period"?this.period:filters[key]??"";
      return html`<select aria-label=${this.t(key==="period"?"date":key)} @change=${(e:Event)=>this.setPeriod(key,(e.target as HTMLSelectElement).value)}>
      ${key!=="period"?html`<option value="" ?selected=${!current}>${this.t(key==="account"?"all_accounts":"all_stores")}</option>`:nothing}
      ${list.map(r=>html`<option value=${r.id} ?selected=${current===r.id}>${r.name}</option>`)}</select>`})}
      ${this.period==="custom"?["start","end"].map(key=>html`<label>${this.t(key)}<input type="date" .value=${String(filters[key])} @change=${(e:Event)=>this.setPeriod(key,(e.target as HTMLInputElement).value)}></label>`):nothing}</div>`;
  }
  quick(){
    return html`<form class="quick" @submit=${(e:SubmitEvent)=>{const term=this.formData(e).term.trim();clearTimeout(this.timer);this.navigate("products",term?{search:term}:{})}}>
      ${icon("search")}<input type="search" name="term" autocomplete="off" placeholder=${this.t("search")} aria-label=${this.t("search")} maxlength="191" .value=${String(this.filters.search??"")} @input=${(e:Event)=>{
        if(this.view!=="products")return;
        const term=(e.target as HTMLInputElement).value.trim();
        clearTimeout(this.timer);this.timer=window.setTimeout(()=>{this.filters={...this.filters};if(term)this.filters.search=term;else delete this.filters.search;this.offset=0;void this.load()},320);
      }}><button aria-label=${this.t("search")}>→</button></form>`;
  }
  friendly(id:string){
    const state=this.hass.states[id] as {attributes?:{friendly_name?:string}}|undefined;
    return state?.attributes?.friendly_name??id;
  }
  async changeItem(item:string,status?:string){
    const entity=(this.result as Row)?.entity;
    if(!item||!entity||this.busy)return;
    this.busy=true;this.notice="";
    try{
      await this.hass.callService("todo",status?"update_item":"add_item",{entity_id:entity,item,...(status?{status}:{})});
      this.notice=this.t("saved");await this.load();
    }catch{this.error=true}finally{this.busy=false}
  }
  owned(result:Row){
    const list=rows(result?.items);
    return html`<form @submit=${async(e:SubmitEvent)=>{const form=e.currentTarget as HTMLFormElement;const item=this.formData(e).item.trim();await this.changeItem(item);if(!this.error)form.reset()}}>
      <label>${this.t("name")}<input name="item" required maxlength="191"></label>
      <button class="primary" ?disabled=${!result?.entity||this.busy}>${this.t("add_item")}</button></form>
      <section>${list.length?list.map(r=>html`<div class="row"><span>${r.name}<small>${this.t(String(r.status))} · ${r.description??""}</small></span>
        <button ?disabled=${this.busy} @click=${()=>this.changeItem(String(r.id),r.status==="completed"?"needs_action":"completed")}>${this.t(r.status==="completed"?"restore_item":"complete_item")}</button></div>`):this.t("empty")}</section>`;
  }

  async syncAccount(id:string){
    this.syncing=id;this.notice="";this.error=false;
    try{await this.hass.callService("basketiq","refresh",{account:id});this.notice=this.t("success")}
    catch{this.notice=this.t("sync_failure")}
    finally{this.syncing="";await this.load(true)}
  }
  openReceipt(r:Row){
    if(this.view!=="receipts")this.navigate("receipts",this.filters);
    void this.receipt(r);
  }
  openProduct(row:Row){
    if(!row.canonical&&!row.product&&!row.name){this.assign(row);return}
    const product=row.canonical?{product:row.canonical}:typeof row.product==="string"?{retailer_product:row.product}:{label:row.name,retailer:row.retailer};
    this.navigate("product_detail",product);
    this.splitSource=String(row.canonical??"");this.splitRows=[];this.splitSelection=new Set();
    this.selected={...row,sample_item:row.sample_item??row.id};
  }
  assign(row:Row){
    this.editor={...row,product:typeof row.product==="string"?row.product:null,kind:"assignment",sample_item:row.sample_item??row.id};
    this.aiResult=null;this.similarityRows=[];
    const selected=this.editor;
    void this.hass.callWS<Row>({type:"basketiq/edit",operation:"review",data:{item:selected.sample_item}}).then(review=>{
      if(this.editor===selected&&review?.retailer)this.editor={...selected,...review,label:review.name}
    }).catch(()=>{});
    void this.updateComplete.then(()=>this.renderRoot.querySelector<HTMLDialogElement>("#assign")?.showModal());
  }
  async load(force=false) {
    const request=++this.request;
    this.busy=true;this.error=false;
    const screen=this.view;
    const query=<T,>(view:string,options:Row={})=>this.hass.callWS<T>({type:"basketiq/query",view,...options});
    try{
      if(force||!this.directory.accounts||["accounts","diagnostics"].includes(screen)){
        const directory=await query<Directory>("directory");
        if(request!==this.request)return;
        if(!this.hass.language?.startsWith("pl"))for(const node of directory.categories??[])if(node.english)node.name=node.english;
        this.directory=directory;
        clearTimeout(this.statusTimer);
        if(["accounts","diagnostics"].includes(screen)){
          const delays=directory.accounts.map(row=>row.busy?5000:Date.parse(String((row.sync as Row)?.retry_deadline))-Date.now()).filter(ms=>ms>0);
          if(delays.length)this.statusTimer=window.setTimeout(()=>{if(this.view===screen&&!this.syncing)void this.load(true)},Math.min(...delays,2147483000)+100);
        }
        if(!directory.accounts.some(r=>r.id===this.account))this.account=String(directory.accounts.find(r=>r.retailer!=="manual")?.id??"");
      }
      const view=({analytics:"overview",settings:"rules",product_detail:"prices",notifications:"notification_settings",lists:"todo_destinations",intelligence:"mapping"} as Record<string,string>)[screen]??screen;
      const options:Row={filters:this.filters,sort:this.sort,offset:this.offset,...(screen==="budgets"&&this.month?{month:this.month}:{})};
      const jobs:Record<string,Promise<unknown>>={};
      if(!["categories","diagnostics","database","accounts"].includes(view)){
        if(["coupons","loyalty"].includes(view)){if(this.account)jobs.main=query(view,{...options,account:this.account})}
        else if(screen!=="product_detail")jobs.main=query(view,options);
      }
      if(view==="overview"){
        jobs.budgets=query("budgets",{month:String(this.filters.end??localDay(this.zone())).slice(0,7)});
        if(screen==="overview"){
          jobs.recent=query("receipts",{filters:this.filters,limit:5});
          jobs.upcoming=query("upcoming",{filters:this.filters});
        }else{
          jobs.frequent=query("products",{filters:this.filters,sort:"frequent",limit:5});
          jobs.impact=query("products",{filters:this.filters,sort:"highest",limit:5});
        }
      }
      if(screen==="product_detail"){jobs.purchases=query("receipts",options);jobs.main=query("prices",{...options,offset:0,limit:100})}
      if(["prices","analytics"].includes(screen)){
        jobs.index=query("price_index",{filters:this.filters});
        jobs.shrinkage=query("shrinkflation",{filters:this.filters,offset:this.offset});
      }
      if(view==="suggestions")jobs.destinations=query("todo_destinations");
      if(["products","mapping","intelligence","product_detail"].includes(screen))jobs.splits=query("split_history");
      if(view==="mapping"){
        if(screen==="mapping")jobs.names=query("name_mappings",{filters:this.nameFilters,offset:this.nameOffset});
        jobs.history=query("mapping_history");
        if(Object.keys(this.hass.states).some(entity=>entity.startsWith("ai_task.")))jobs.queue=this.loadQueue(this.aiOffset,request);
      }
      const responses=await Promise.allSettled(Object.values(jobs));
      if(request!==this.request)return;
      const extra:Row={};
      responses.forEach((value,i)=>{if(value.status==="fulfilled")extra[Object.keys(jobs)[i]]=value.value;else this.error=true});
      this.extra=extra;this.result=extra.main as Row??null;
      this.shrinkage=rows(extra.shrinkage);this.indexResult=rows(extra.index);
      this.mappingHistory=rows(extra.history);this.splitHistory=rows(extra.splits);
      if(screen==="notifications")this.notificationSettings=extra.main as Row??{};
      if(["lists","suggestions"].includes(screen))this.todoDestinations=(screen==="lists"?extra.main:extra.destinations) as Row??{};
    }catch{if(request===this.request)this.error=true}
    finally{if(request===this.request)this.busy=false}
  }
  navigate(view:string,filters:Row={},sort="newest"){
    clearTimeout(this.timer);clearTimeout(this.statusTimer);this.view=view;this.hint=this.notice=this.scope="";
    this.detail=this.selected=this.editor=this.aiResult=this.effective=this.priceResult=null;
    this.priceProducts=[];this.offset=0;this.sort=sort;this.extra={};
    this.filters=["overview","analytics"].includes(view)?{...this.periodFilters}:filters;
    this.checked=new Set();this.result=null;
    void this.load();
  }

  t(key: string) {
    return labels[key]?.[this.hass?.language?.startsWith("pl") ? 1 : 0] ?? key.replaceAll("_", " ");
  }

  firstUpdated(){this.filters=this.periodFilters=this.dates(this.period);void this.load()}
  updated(){this.toggleAttribute("dark",this.hass?.themes?.darkMode??matchMedia("(prefers-color-scheme: dark)").matches)}
  disconnectedCallback(){clearTimeout(this.timer);clearTimeout(this.statusTimer);super.disconnectedCallback()}


  async loadSplit(source: string, offset = 0) {
    this.error = false;
    try {
      this.splitRows = await this.hass.callWS<Row[]>({type:"basketiq/query",view:"split_items",filters:{product:source},offset});
      if (source !== this.splitSource) this.splitSelection = new Set();
      this.splitSource = source;
      this.splitOffset = offset;
    } catch { this.error = true; }
  }

  splitForm() {
    return html`<details><summary>${this.t("split_product")}</summary>
      <form @submit=${(event: SubmitEvent) => void this.loadSplit(this.formData(event).source)}>
        ${this.select("source", this.directory.products ?? [], this.splitSource, false)}
        <button>${this.t("split_items")}</button>
      </form>
      ${this.splitRows.length ? html`<ul>${this.splitRows.map(row => html`<li><label>
        <input type="checkbox" .checked=${this.splitSelection.has(String(row.id))} @change=${(event: Event) => {
          const selected = new Set(this.splitSelection);
          if ((event.target as HTMLInputElement).checked) selected.add(String(row.id)); else selected.delete(String(row.id));
          this.splitSelection = selected;
        }}>${[row.purchased,row.account_name,row.name,row.quantity,row.unit,this.value(row.total,"total",String(row.currency ?? ""))].join(" · ")}
      </label></li>`)}</ul>` : nothing}
      ${this.splitOffset ? html`<button @click=${() => void this.loadSplit(this.splitSource,this.splitOffset-25)}>${this.t("previous")}</button>` : nothing}
      ${this.splitRows.length === 25 ? html`<button @click=${() => void this.loadSplit(this.splitSource,this.splitOffset+25)}>${this.t("next")}</button>` : nothing}
      ${this.splitSelection.size ? html`<form @submit=${async (event: SubmitEvent) => {
        const {destination,name,future} = this.formData(event);
        const result = await this.edit("split",{source:this.splitSource,items:[...this.splitSelection],
          ...(name ? {name} : {destination}),future:future === "on"},false);
        if (result) {
          this.splitSelection = new Set();
          await this.loadSplit(this.splitSource);
          await this.load();
        }
      }}>
        ${this.select("destination",(this.directory.products ?? []).filter(row => row.id !== this.splitSource))}
        <label>${this.t("name")}<input name="name" maxlength="191"></label>
        <label><input name="future" type="checkbox">${this.t("future_matches")}</label>
        <button>${this.t("split_product")} (${this.splitSelection.size})</button>
      </form>` : nothing}
      ${this.splitHistory.length ? html`<h3>${this.t("split_history")}</h3>
        ${this.table(this.splitHistory.map(row => {
          const productName = (id: unknown) => this.directory.products?.find(product => product.id === id)?.name ?? id;
          const impact = Object.entries((row.impact ?? {}) as Row).map(([currency,value]) => {
            const {amount,unknown} = value as Row;
            return [this.value(amount,"total",currency), unknown ? `${unknown} · ${this.t("unknown")}` : ""].filter(Boolean).join(" + ");
          }).join("; ");
          return {...row,source:productName(row.source),destination:productName(row.destination),lines_moved:row.lines,mapped_expenditure:impact};
        }),["stamp","source","destination","lines_moved","mapped_expenditure","undone"],{
          action:"undo_split",run:async row => {
            if (row.undone) return;
            await this.edit("undo_split",{operation:row.operation},false);
            if (!this.error) {
              if (this.splitSource) await this.loadSplit(this.splitSource);
              await this.load();
            }
          }
        })}` : nothing}
    </details>`;
  }

  todoChoices() {
    return [{id:"owned",name:this.t("owned")}, ...((this.todoDestinations.entities ?? []) as Row[]).filter(row => row.supported)];
  }

  todoForm() {
    const settings = (this.todoDestinations.settings ?? {}) as Row;
    return html`<details><summary>${this.t("todo_destination")}</summary><p>${this.t("todo_provider_limit")}</p>
      ${((this.todoDestinations.entities ?? []) as Row[]).filter(row => !row.supported).map(row =>
        html`<p>${row.name} · ${this.t("unsupported")}</p>`)}
      ${["default","product","category"].map(scope => html`<form @submit=${(event: SubmitEvent) =>
        void this.edit("todo_destination",{scope,...this.formData(event)})}>
        ${scope === "default" ? html`<strong>${this.t(scope)}</strong>` :
          this.select("target",scope === "product" ? this.directory.products ?? [] : this.directory.categories ?? [],"",false)}
        ${this.select("entity",this.todoChoices(),scope === "default" ? String(settings.default ?? "owned") : "",scope !== "default")}
        <button>${this.t("save")}</button>
      </form>`)}
      ${["product","category"].map(scope => Object.entries((settings[scope] ?? {}) as Row).map(([id,entity]) =>
        html`<p>${(scope === "product" ? this.directory.products : this.directory.categories)?.find(row => row.id === id)?.name ?? this.t("unknown")} · ${this.todoChoices().find(r=>r.id===entity)?.name??this.t("unknown")}</p>`))}
    </details>`;
  }

  async edit(operation: string, data: Row, reload = true) {
    if (this.busy) return;
    this.notice="";this.aiPending = ["classify","receipt_image","explain"].includes(operation);
    this.busy = true;
    this.error = false;
    try {
      const result = await this.hass.callWS<Row>({ type: "basketiq/edit", operation, data });
      if (reload) { if(["assign","name_mapping"].includes(operation)&&this.detail)await this.receipt(this.detail);this.editor = null; this.checked = new Set(); this.notice=this.t("saved");await this.load(true); }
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
    if(this.busy)return;this.busy=true;this.notice="";
    try { await this.hass.callService("basketiq", action, data);this.notice=this.t("success");await this.load(true); }
    catch { this.error = true;this.busy=false; }
  }

  value(value: unknown, key = "", currency?: string): string {
    if (value === null || value === undefined || value === "") return "—";
    if(key==="retailer")return retailer(value);
    if(key==="unit"&&value==="piece")return this.t("pcs");
    if(["category","parent","equivalent","member"].includes(key)&&this.targets(key==="parent"?"category":key).some(r=>r.id===value))return String(this.lookup(key,value));
    if(["before","after","purchased","last_purchase","last_observed","stamp","start","end","observed","date","predicted","next_purchase","reference_start","reference_end","period"].includes(key))return this.date(value);
    if(["unit","destination","current_list","write_status"].includes(key))return String(this.todoChoices().find(r=>r.id===value)?.name??this.t(String(value)));
    if(typeof value==="string"&&["quantity","suggested_quantity","last_quantity","old_size","new_size"].includes(key))return String(value).replace(".",",");

    if (typeof value === "boolean") return this.t(value ? "yes" : "no");
    if (typeof value === "object" && "numerator" in value) {
      const ratio = value as { numerator: number; denominator: number };
      return this.value(ratio.numerator / ratio.denominator, key, currency);
    }
    if (typeof value === "number") {
      if(currency===""&&["amount","actual_paid","average_basket","total","savings","known_savings","price","last","min","max","median","average"].includes(key))return "—";
      if(["old_size","new_size"].includes(key))return value.toLocaleString("pl-PL",{maximumFractionDigits:5});
      const money = currency && !["receipts", "known_totals", "incomplete", "unknown_lines", "utilized_percent", "lines", "observations", "reconciled", "unreconciled", "change_percent"].includes(key);
      return new Intl.NumberFormat("pl-PL", money ? { style:"currency", currency, maximumFractionDigits:2 } : { maximumFractionDigits:2 }).format(money ? value / 100 : value);
    }
    return ["status","scope","kind","purpose"].includes(key) ? this.t(String(value)) : String(value);
  }

  table(data: Row[], columns: string[], options?: { action?: string; run: (row: Row) => void; money?: boolean; select?: (row: Row) => string | undefined }) {
    if (!data.length) return html`<p>${this.t("empty")}</p>`;
    return html`<div class="table responsive"><table><thead><tr>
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
      ${columns.map(key => html`<td data-label=${this.t(key)}>${this.value(row[key], key, options?.money ? String(row.currency || "") : undefined)}</td>`)}
      ${options?.action ? html`<td><button @click=${() => options.run(row)}>${this.t(options.action)}</button></td>` : nothing}
      </tr>`)}</tbody></table></div>`;
  }

  select(key: string, values: Row[], chosen = "", blank = true,blankLabel="any") {
    return html`<label>${this.t(key.replace(/\d+$/, ""))}<select @change=${(e:Event)=>{if(key==="scope")this.scope=(e.target as HTMLSelectElement).value}} name=${key} .value=${chosen} ?required=${!blank}>
      ${blank ? html`<option value="">${this.t(blankLabel)}</option>` : nothing}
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
        .map(([key, value]) => [key, ["minimum","maximum"].includes(key) ? minor(value) : value]));
      this.offset = 0;
      this.editor = null;
      this.checked = new Set();
      void this.load();
    }}>
      <label>${this.t("search")}<input name="search" .value=${search} maxlength="191"></label>
      ${["start", "end"].map(key => html`<label>${this.t(key)}<input name=${key} type="date" .value=${String(this.filters[key] ?? "")}></label>`)}
      ${this.select("account", dirs.accounts ?? [], String(this.filters.account ?? ""))}
      ${this.select("retailer", [...new Set((dirs.accounts ?? []).map(row => row.retailer))].map(id => ({ id, name: retailer(id) })), String(this.filters.retailer ?? ""))}
      <label>${this.t("currency")}<input name="currency" maxlength="3" pattern="[A-Z]{3}" .value=${String(this.filters.currency??"")}></label>
      ${this.select("member", dirs.members ?? [], String(this.filters.member ?? ""))}
      ${this.select("category", dirs.categories ?? [], String(this.filters.category ?? ""))}
      ${this.select("product", dirs.products ?? [], String(this.filters.product ?? ""))}
      ${this.select("equivalent", dirs.groups ?? [], String(this.filters.equivalent ?? ""))}
      ${this.view === "receipts" ? html`${["minimum", "maximum"].map(key => html`<label>${this.t(key)}
        <input type="number" step="0.01" name=${key} .value=${this.filters[key]!=null?(Number(this.filters[key])/100).toFixed(2):""}></label>`)}
        ${this.select("sort", this.choices(["newest","oldest","highest"]), this.sort, false)}` : nothing}
      <button class="primary">${this.t("search")}</button>
    </form>`;
  }

  download(data: BlobPart, filename: string) {
    const url = URL.createObjectURL(new Blob([data],{type:"application/octet-stream"}));
    const anchor = document.createElement("a");
    anchor.href = url; anchor.download = filename; anchor.click();
    setTimeout(() => URL.revokeObjectURL(url),1000);
  }

  receiptRequest=0;
  async receipt(row: Row) {
    this.error = false;
    this.pdfPages = 0;
    const request=this.request,token=++this.receiptRequest;
    try { const detail=await this.hass.callWS<Row>({type:"basketiq/query", view:"receipt", account:row.account, external:row.external});if(request===this.request&&token===this.receiptRequest){this.detail=detail;this.editor=null;this.effective=null} }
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

  async loadQueue(offset: number, request = this.request) {
    try {
      const result = await this.hass.callWS<{rows: Row[]; counts: Row}>({type:"basketiq/query",view:"ai_queue",offset});
      if (request === this.request) {
        this.aiQueue = result.rows;
        this.aiCounts = result.counts;
        this.aiOffset = offset;
      }
    } catch { if (request === this.request) this.error = true; }
  }

  queueForm() {
    const providers = Object.keys(this.hass.states).filter(entity => entity.startsWith("ai_task."));
    if (!providers.length || this.view !== "mapping") return nothing;
    return html`<details><summary>${this.t("ai_queue")}</summary><p>${this.t("ai_notice")}</p>
      ${this.checked.size ? html`<form @submit=${(event: SubmitEvent) => {
        const values = this.formData(event);
        void this.edit("queue_ai",{entity:values.ai,items:[...this.checked],batch_size:Number(values.batch_size)});
      }}>
        ${this.select("ai",providers.map(id => ({id,name:this.friendly(id)})),"",false)}
        <label>${this.t("batch_size")}<input type="number" name="batch_size" min="1" max="20" value="5" required></label>
        <button>${this.t("queue_ai")}</button>
      </form>` : nothing}
      <button @click=${() => void this.loadQueue(this.aiOffset)}>${this.t("refresh")}</button>
      ${Object.keys(this.aiCounts).length ? html`<p>${this.t("ai_progress")} · ${Object.entries(this.aiCounts).map(([status,count]) =>
         `${this.t(status)} ${count}`).join(" · ")}</p>` : nothing}
      ${this.aiOffset > 0 ? html`<button @click=${() => void this.loadQueue(this.aiOffset-25)}>${this.t("previous")}</button>` : nothing}
      ${this.aiQueue.length === 25 ? html`<button @click=${() => void this.loadQueue(this.aiOffset+25)}>${this.t("next")}</button>` : nothing}
      ${this.table(this.aiQueue,["name","entity","status","attempts","normalized_name","category","group","model_confidence","explanation"])}
      ${this.aiQueue.filter(row => ["queued","running","failed","cancelled"].includes(String(row.status))).map(row => html`
        <button @click=${() => void (["queued","running"].includes(String(row.status)) ?
          this.edit("cancel_queued_ai",{key:row.id}) : this.edit("queue_ai",{entity:row.entity,items:[row.item],batch_size:row.batch_size}))}>
          ${this.t(["queued","running"].includes(String(row.status)) ? "cancel_ai" : "retry_ai")} · ${row.name}
        </button>`)}
    </details>`;
  }

  mapping(data: Row[],bulk=false) {
    return html`
      ${this.view==="mapping"?mappings(this):nothing}
      ${bulk?nothing:this.splitForm()}
      ${this.queueForm()}
      ${this.view === "mapping" ? html`<details><summary>${this.t("history")}</summary>
        ${this.table(this.mappingHistory.map(row => ({...row,previous_mapping:this.lookup("product",row.previous),current:this.lookup("product",row.current)})), ["stamp","previous_mapping","current"], {action:"undo",run:row => void this.edit("undo",{change:row.id})})}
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
      ${this.table(data, ["name","retailer","occurrences","canonical_name"], {action:"edit", select:row => String(row.sample_item), run:row => {this.assign(row);}})}
      ${this.checked.size ? html`<form @submit=${(event: SubmitEvent) => {
        const {product} = this.formData(event);
        void this.edit("assign",{assignments:[...this.checked].map(target => ({scope:"item",target,canonical:product}))});
      }}>
        ${this.select("product",this.directory.products ?? [],"",false)}
        <button class="primary">${this.t("bulk_mapping")} (${this.checked.size})</button>
      </form>` : nothing}
      `;
  }
  mappingDialog(){
    return this.editor?.kind==="assignment"?html`<dialog id="assign" @close=${()=>this.editor=null}>
        <div class="line"><h3>${this.t("mappings")}</h3><button @click=${()=>this.editor=null}>${this.t("close")}</button></div>
        <form @submit=${(event: SubmitEvent) => {
          const values = this.formData(event), row = this.editor!;
          const target = row[{item:"sample_item",retailer_product:"product",gtin:"gtin"}[values.scope] ?? ""];
          void this.edit("assign", {assignments:[{scope:values.scope,target,canonical:values.product || null}]});
        }}>
          <strong>${this.editor.name}</strong>
          ${this.select("scope", this.choices(["item", ...(this.editor.product ? ["retailer_product"] : []), ...(this.editor.gtin ? ["gtin"] : [])]), "item", false)}
          ${this.select("product", this.directory.products ?? [],
            String(this.editor.canonical ?? this.directory.products?.find(row => String(row.name).toLowerCase().trim() === String(this.editor?.name).toLowerCase().trim())?.id ?? ""),true,"no_mapping")}
          <button class="primary">${this.t("assignments")}</button>
        </form>
        ${this.error?html`<p class="error" role="alert">${this.t("failed")}</p>`:nothing}
        ${this.editor.label&&this.editor.retailer?nameEditor(this,this.editor):nothing}
        <details><summary>${this.t("new_product")}</summary><form @submit=${async(event:SubmitEvent)=>{
          const {name,category,equivalent}=this.formData(event);
          const clean=name.trim();
          if(!clean)return;
          const old=this.directory.products?.find(r=>String(r.name).toLocaleLowerCase("pl")===clean.toLocaleLowerCase("pl"));
          const id=old?.id??await this.edit("catalog",{kind:"product",name:clean,category:category||null,equivalent:equivalent||null},false);
          if(typeof id==="string"&&this.editor){
            if(!old)this.directory={...this.directory,products:[...this.directory.products??[],{id,name:clean,category,equivalent}]};
            this.editor={...this.editor,canonical:id};
          }
        }}>
        <label>${this.t("name")}<input name="name" required maxlength="191" .value=${String(this.aiResult?.normalized_name??"")}></label>
        ${this.select("category",this.directory.categories??[],String(this.directory.categories?.find(r=>r.name===this.aiResult?.category)?.id??""),true,"unmapped")}
        ${this.select("equivalent",this.directory.groups??[],String(this.directory.groups?.find(r=>r.name===this.aiResult?.group)?.id??""),true,"unmapped")}
        <button>${this.t("select_create")}</button></form></details>
        <button @click=${async () => {
          const rows = await this.edit("similarity",{item:this.editor?.sample_item},false);
          this.similarityRows = (rows as unknown as Row[]) ?? [];
        }}>${this.t("similarity")}</button>
        ${this.table(this.similarityRows.map(row => ({...row,reasons:String(row.reasons).split(", ").map(key => this.t(key)).join(", ")})),
          ["name","score","reasons"],{action:"choose",run:r=>{this.editor={...this.editor,canonical:r.id}}})}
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
            ${this.select("ai", Object.keys(this.hass.states).filter(entity => entity.startsWith("ai_task.")).map(id => ({id, name:this.friendly(id)})), "", false)}
            <button>${this.t("ai_classify")}</button>
          </form>
          ${this.aiResult ? this.table([this.aiResult], ["normalized_name","category","group","model_confidence","explanation"]) : nothing}
          </details>` : nothing}</dialog>` : nothing;
  }

  budget(data: Row[]) {
    return html`<form @submit=${(event: SubmitEvent) => {
      const {month} = this.formData(event); this.month = month; void this.load();
    }}><label>${this.t("date")}<input type="month" name="month" .value=${this.month}></label><button>${this.t("refresh")}</button></form>
    ${this.table(data, ["name","currency","scope","actual","remaining","utilized_percent","forecast","daily_allowance","expected_overspending"],
      {money:true, action:"edit", run:row => {this.scope="";this.editor = row;}})}
    <form @submit=${(event: SubmitEvent) => {
      const {amount, threshold, ...values} = this.formData(event);
      void this.edit("budget", {...values, amount:minor(amount), threshold:Number(threshold)});
    }}>
      ${["name","currency"].map(key => html`<label>${this.t(key)}<input name=${key} .value=${String(this.editor?.[key] ?? (key==="name"?"Budżet domowy":"PLN"))} ?required=${key !== "target"}></label>`)}
      ${this.select("scope", this.choices(["household","category","equivalent","product","member","retailer"]), String(this.scope||this.editor?.scope||"household"), false)}
      ${(this.scope||this.editor?.scope||"household")!=="household"?this.select("target",this.targets(String(this.scope||this.editor?.scope)),String(this.editor?.target??""),false):nothing}
      <label>${this.t("period")}<input type="month" name="period" .value=${String(this.editor?.period ?? "")}></label>
      <label>${this.t("amount")}<input name="amount" type="number" min="0.01" step="0.01" .value=${this.editor?.amount?(Number(this.editor.amount)/100).toFixed(2):""} required></label>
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
        ${this.select("ai",entities.map(id => ({id,name:this.friendly(id)})),"",false)}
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
        total:minor(fields[`total${index}`]), refund:fields[`refund${index}`] === "on",
      }));
      void this.edit("import",{format:"json",source:JSON.stringify({
        external:fields.external,purchased:fields.purchased,currency:fields.currency.toUpperCase(),
        total:minor(fields.total),items,
      })});
    }}>
      <label>${this.t("external")}<input name="external" maxlength="191" required></label>
      <label>${this.t("date")}<input type="datetime-local" name="purchased" required></label>
      <label>${this.t("currency")}<input name="currency" value="PLN" maxlength="3" pattern="[A-Za-z]{3}" required></label>
      <label>${this.t("total")}<input type="number" step="0.01" name="total" required></label>
      ${Array.from({length:this.manualLines}, (_, index) => html`
        <fieldset><legend>${this.t("item")} ${index + 1}</legend>
          <label>${this.t("name")}<input name=${`name${index}`} maxlength="191" required></label>
          <label>${this.t("quantity")}<input name=${`quantity${index}`} value="1" required></label>
          ${this.select(`unit${index}`,this.choices(["piece","g","kg","ml","l"]),"piece",false)}
          <label>${this.t("amount")}<input type="number" step="0.01" name=${`total${index}`} required></label>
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
      "restricted_purchase","auth_failure","sync_failure","expiring_coupon","new_receipt","new_coupon",
      "price_increase","price_decrease","unusual_spending","premature_repeat","replenishment"];
    const settings = this.notificationSettings;
    const thresholds = (settings.thresholds ?? {}) as Row;
    const scripts = Object.keys(this.hass.states).filter(entity => entity.startsWith("script."));
    const recipients = (settings.entities ?? [settings.entity]) as string[];
    return html`<details><summary>${this.t("notifications")}</summary><form @submit=${(event: SubmitEvent) => {
        const data = this.formData(event);
        void this.edit("notification_settings",{
          entities:entities.filter(id => data[id] === "on"),
          scripts:scripts.filter(id => data[id] === "on"), grouped:data.grouped === "on",
          thresholds:{price:Number(data.price_threshold),spending:Number(data.spending_threshold),
            repeat_days:Number(data.repeat_days),coupon_days:Number(data.coupon_days)},
          cooldown:Number(data.cooldown), quiet_start:data.quiet_start, quiet_end:data.quiet_end,
          snooze_until:data.snooze_until,kinds:kinds.filter(kind => data[kind] === "on"),
        });
      }}>
        <fieldset><legend>${this.t("recipients")}</legend>${entities.map(id => html`<label>${this.friendly(id)}
          <input type="checkbox" name=${id} .checked=${recipients.includes(id)}></label>`)}</fieldset>
        ${scripts.length ? html`<fieldset><legend>${this.t("notify_scripts")}</legend>${scripts.map(id => html`<label>${this.friendly(id)}
          <input type="checkbox" name=${id} .checked=${((settings.scripts ?? []) as string[]).includes(id)}></label>`)}</fieldset>` : nothing}
        <label>${this.t("grouped")}<input type="checkbox" name="grouped" .checked=${Boolean(settings.grouped)}></label>
        ${[["price_threshold","price",20,1000],["spending_threshold","spending",100,1000],["repeat_days","repeat_days",4,90],["coupon_days","coupon_days",1,30]].map(
          ([name,key,fallback,max]) => html`<label>${this.t(String(name))}<input name=${name} type="number" min="1" max=${max}
            .value=${String(thresholds[String(key)] ?? fallback)} required></label>`)}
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
        ${this.select("ai",entities.map(id => ({id,name:this.friendly(id)})),"",false)}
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
        return html`${dashboard(this,result??{})}
          ${this.view==="analytics"?html`<details><summary>${this.t("details")}</summary>
          ${this.table((result?.currency_totals ?? []) as Row[], ["currency","actual_paid","known_savings","receipts","average_basket","median_basket","incomplete"], {money:true,run:() => {}})}
          ${this.table((result?.expenditure ?? []) as Row[], ["currency","product_expenditure","analyzed_expenditure","excluded_expenditure","returns","unknown_lines"], {money:true,run:() => {}})}
          ${this.table((result?.reconciliation ?? []) as Row[], ["currency","reconciled","unreconciled"])}
          ${this.view === "analytics" ? this.aiAnalysis() : nothing}
          ${this.view === "analytics" ? html`<h3>${this.t("comparison")}</h3>
            ${this.table((result?.comparison ?? []) as Row[], ["currency","reference_start","reference_end","previous_period","current","change_percent"], {money:true,run:() => {}})}` : nothing}
          ${this.view === "analytics" ? ["daily","weekly","monthly","annual"].map(key => html`
            <details><summary>${this.t(key)}</summary>${this.table((result?.[key] ?? []) as Row[], ["period","currency","actual_paid","receipts"], {money:true,run:() => {}})}</details>`) : nothing}
          ${this.view === "analytics" ? ["category","retailer","member","product","adjustments"].map(key => html`
            <h3>${this.t(key)}</h3>${this.table(rows(result?.[key]).map(r=>({...r,target:this.lookup(key,r.target)})), [key === "adjustments" ? "kind" : "target","currency","amount"], {money:true,run:() => {}})}`) : nothing}</details>`:nothing}`;
      case "receipts": return receiptView(this);
      case "products":return html`${products(this,data)}${this.splitForm()}<details><summary>${this.t("mappings")}</summary>${this.mapping(data,true)}</details>`;
      case "product_detail":return html`<section><h3>${this.selected?.canonical_name||this.selected?.name}</h3><small>${this.selected?.name}</small>
        <div class="actions"><button @click=${()=>this.assign(this.selected!)}>${this.t("mapping")}</button>
        ${this.selected?.canonical?html`<button @click=${()=>{this.scope="product";this.view="settings";this.editor={target:this.selected?.canonical};void this.load()}}>${this.t("rules")}</button>`:nothing}
        ${this.directory.accounts?.some(r=>r.retailer==="biedronka"&&r.enabled)?html`<button @click=${()=>{this.priceBarcode=String(this.selected?.gtin??"");this.navigate("prices",this.filters)}}>${this.t("current_price")}</button>`:nothing}</div></section>
        ${priceCharts(this,data)}${!data.length?html`<p>${this.t("insufficient_evidence")}</p>`:nothing}
        ${this.splitForm()}<h3>${this.t("receipts")}</h3>${receiptList(this,rows(this.extra.purchases))}`;
      case "mapping": return this.mapping(data);
      case "categories": return html`
        <details><summary>${this.t("merge_category")}</summary>
          <form @submit=${(event: SubmitEvent) => {const data=this.formData(event);if(confirm(this.t("merge_category")+"?"))void this.edit("merge_category",data)}}>
            ${this.select("source",this.directory.categories ?? [],"",false)}
            ${this.select("destination",this.directory.categories ?? [],"",false)}
            <button>${this.t("merge_category")}</button>
          </form>
        </details>
        ${this.catalogEditor("category")}
        ${categoryTree(this)}
        ${this.catalogEditor("group")}
        ${this.table(this.directory.groups ?? [], ["name"], {action:"edit",run:row => {this.editor = {...row,kind:"group"};}})}`;
      case "coupons": return html`${couponCards(this,data)}${this.couponFilter()}
        ${this.editor ? html`<dialog id="coupon" @close=${()=>this.editor=null}><button @click=${()=>this.editor=null}>${this.t("close")}</button><h3>${this.editor.title}</h3>${this.error?html`<p role="alert" class="error">${this.t("failed")}</p>`:nothing}
          ${this.table(rows(this.editor.matches).map(r=>({...r,key:r.target,target:this.lookup(String(r.scope),r.target)})), ["scope","target"], {
            action:"remove",run:row => void this.edit("coupon_link",{coupon:this.editor?.id,scope:row.scope,target:row.key,enabled:false})
          })}
          ${Object.entries({product:"products",group:"groups",category:"categories"}).map(([scope, key]) => html`
            <form @submit=${(event: SubmitEvent) => {
              const values = this.formData(event);
              void this.edit("coupon_link",{coupon:this.editor?.id,scope,target:values[scope],enabled:true});
            }}>
              ${this.select(scope,this.directory[key] ?? [],"",false)}<button>${this.t("coupon_link")}</button>
            </form>`)}
        </dialog>` : nothing}`;
      case "loyalty":return result?html`${this.table([result],["card","balance"])}${this.table(rows(result.opening_hours),["date","opening_time","closing_time"])}<h3>${this.t("campaigns")}</h3>
      <div class="cards">${rows(result.campaigns).map(r=>html`<section><h3>${r.name}</h3><p>${r.headline}</p>${this.t("balance")} · ${this.value(r.balance)}<small>${this.date(r.end_on)}</small>${this.table([r],["available_rewards","remaining"])}</section>`)}</div>`:html`<p>${this.t("empty")}</p>`;
      case "prices": return priceView(this,data);
      case "budgets": return this.budget(data);
      case "predictions": return html`<p>${this.t("model")}</p>
        ${this.table(data, ["name","unit","last_purchase","last_quantity","typical_interval_days","daily_consumption_estimate","next_purchase","suggested_quantity","status","confidence","purchase_days","seasonal_years"],
          {action:"stock_override",run:row => {if(row.status!=="occurrence_only")this.editor = row;}})}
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
      case "shopping_items":return this.owned(result??{});
      case "suggestions": return suggestionsView(this,data);
      case "accounts":case "diagnostics":return accountCards(this);
      case "database":return html`<section><button @click=${()=>void this.action("export")}>${this.t("export")}</button><p><a style="color:var(--link)" href="/config/integrations/integration/basketiq">${this.t("settings_ha")} →</a></p></section>`;
      case "notifications":return this.notificationForm();
      case "lists":return html`${this.todoForm()}${this.automationForm()}`;
      case "intelligence":return Object.keys(this.hass.states).some(k=>k.startsWith("ai_task."))?html`${this.aiAnalysis()}${this.imageForm()}${this.mapping(data)}`:html`<p>${this.t("no_ai")}</p>`;
      case "settings":return html`<p>${this.t("receipt_rule")}</p>
        <form @submit=${(event: SubmitEvent) => {
          const { enabled, ...values } = this.formData(event);
          void this.edit("rule", {...values,enabled:enabled === "inherit" ? null : enabled === "enabled"});
        }}>
          ${this.select("scope", this.choices(["product","equivalent","category","account","retailer"]), this.scope||"category", false)}
          ${this.select("target",this.targets(this.scope||"category"),String(this.editor?.target??""),false)}
          ${this.select("purpose", this.choices(["spending","budgets","frequency","inventory","predictions","todo","prices","index","notifications","restricted","ai"]), "spending", false)}
          ${this.select("enabled", this.choices(["enabled","excluded","inherit"]), "excluded", false)}
          <button class="primary">${this.t("save")}</button>
        </form>
        ${this.table(data.map(r=>({...r,target:this.lookup(String(r.scope),r.target)})), ["scope","target","purpose","included"])}`;
    }
  }

  render() {
    const pageable = ["receipts","products","product_detail","mapping","coupons","prices","predictions","suggestions","settings","intelligence","shopping_items"].includes(this.view) && !this.detail;
    const top=sectionOf(this.view);
    return html`<header><div><ha-menu-button .hass=${this.hass} .narrow=${this.narrow}></ha-menu-button><img src="/basketiq_static/icon.png" alt=""><h1>BasketIQ</h1>
      <nav aria-label="BasketIQ">${sections.map(view=>nav(this,view,true))}</nav>
      <button title=${this.t("reload")} aria-label=${this.t("reload")} @click=${()=>void this.load(true)} ?disabled=${this.busy}>${icon("reload")}</button></div></header>
      <main aria-busy=${this.busy}>
        <div class="title"><h2>${this.t(top)}</h2>${["overview","analytics"].includes(this.view)?this.toolbar():nothing}
        ${["overview","products"].includes(this.view)?this.quick():nothing}</div>
        ${subnav(this)}
        ${["receipts","products","mapping","prices","predictions"].includes(this.view)&&!this.detail?html`<details><summary>${this.t("filters")} · ${this.filters.start?this.date(this.filters.start):this.t("all_time")} ${this.filters.end?this.date(this.filters.end):""} ${this.filters.retailer?retailer(this.filters.retailer):""} ${this.filters.category?this.lookup("category",this.filters.category):""} ${this.filters.account?this.lookup("account",this.filters.account):""}</summary>${this.filtersForm()}</details>`:nothing}
        ${this.mappingDialog()}
        ${this.notice?html`<p role="status">${this.notice}</p>`:nothing}
        ${["coupons","loyalty"].includes(this.view) ? html`<form @change=${(event: Event) => {
          this.account = (event.target as HTMLSelectElement).value; this.offset = 0; void this.load();
        }}>${this.select("account", (this.directory.accounts ?? []).filter(r=>r.retailer!=="manual"),this.account,false)}</form>` : nothing}
        ${this.error ? html`<p class="error" role="alert">${this.t("failed")}</p>` : nothing}
        ${this.busy ? html`<p role="status">${this.t("loading")}</p>` : nothing}
        ${this.aiPending ? html`<button @click=${() => void this.hass.callWS({type:"basketiq/edit",operation:"cancel_ai",data:{}})}>${this.t("cancel_ai")}</button>` : nothing}
        ${!this.busy || this.result ? this.content() : nothing}
        ${pageable && (this.offset>0||rows(this.result).length>=25||rows(this.extra.purchases).length>=25||rows((this.result as Row)?.items).length>=25) ? html`<div class="actions">
          <button ?disabled=${!this.offset || this.busy} @click=${() => {this.offset -= 25; void this.load();}}>${this.t("previous")}</button>
          <button ?disabled=${(this.view==="product_detail"?rows(this.extra.purchases):rows(this.result)).length < 25 && rows((this.result as Row)?.items).length<25 || this.busy} @click=${() => {this.offset += 25; void this.load();}}>${this.t("next")}</button>
        </div>` : nothing}
      </main>`;
  }
}
customElements.define("basketiq-panel", BasketPanel);
