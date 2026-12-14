import {html,nothing,type TemplateResult} from "lit";
import type {BasketPanel} from "./src";
import {rows,retailer,type Row} from "./format";

export function categoryTree(p:BasketPanel){
  const nodes=p.directory.categories??[];
  const byParent=new Map<string,Row[]>();
  const visible=new Set<unknown>();
  for(const node of nodes){
    const key=String(node.parent??"");
    const children=byParent.get(key)??[];
    children.push(node);
    byParent.set(key,children);
    if(String(node.name).toLocaleLowerCase().includes(p.categoryTerm)){
      let current:Row|undefined=node;
      while(current&&!visible.has(current.id)){
        visible.add(current.id);
        const parent:unknown=current.parent;
        current=nodes.find(row=>row.id===parent);
      }
    }
  }
  function branch(key:string):TemplateResult{
    return html`<ul>${byParent.get(key)?.filter(n=>visible.has(n.id)).map(node=>{
      const id=String(node.id);
      const controls=html`<button @click=${()=>p.editor={...node,kind:"category"}}>${p.t("edit")}</button>
      <button @click=${()=>{if(confirm(p.t("delete_category")+" "+node.name+"?"))void p.edit("category_delete",{key:id})}}>${p.t("remove_record")}</button>`;
      return html`<li>${byParent.has(id)?html`<details ?open=${!!p.categoryTerm}><summary>${node.name}</summary>${controls}${branch(id)}</details>`:html`${node.name} ${controls}`}</li>`
    })}</ul>`;
  }
  return html`<label>${p.t("find_category")}<input type="search" .value=${p.categoryTerm}
    @input=${(event:Event)=>p.categoryTerm=(event.target as HTMLInputElement).value.toLocaleLowerCase()}></label>${branch("")}`;
}

export function nameEditor(p:BasketPanel,row:Row={}){
  const vendors=["action","biedronka","dm","kaufland","lidl_plus","rossmann","zabka","manual"].map(id=>({id,name:retailer(id)}));
  const options=Object.entries(row.candidates??{});
  return html`<form @submit=${(e:SubmitEvent)=>{
    const data=p.formData(e);
    void p.edit("name_mapping",{name:row.label??data.name,retailer:row.retailer??data.retailer,category:data.category});
  }}>
    ${row.label?html`<strong>${row.label} · ${retailer(row.retailer)}</strong>`:html`
      <label>${p.t("name")}<input name="name" required maxlength="191"></label>
      ${p.select("retailer",vendors,"",false)}`}
    ${options.map(([id,n])=>html`<span>${p.lookup("category",id)} × ${n}</span>`)}
    ${rowsOrIds(row.suggestions).map(id=>html`<span>${p.t("similarity")} · ${p.lookup("category",id)}</span>`)}
    <label>${p.t("category")}<select name="category" required>
      <option value="">${p.t("choose")}</option>
      ${(p.directory.categories??[]).filter(n=>!n.archived).map(n=>html`<option value=${n.id} ?selected=${n.id===row.category}>${n.name} ${n.parent?" · "+p.lookup("category",n.parent):""}</option>`)}
    </select></label>
    <button>${p.t("save_mapping")}</button>
  </form>`;
}

function rowsOrIds(value:unknown){return Array.isArray(value)?value:[]}

export function mappings(p:BasketPanel){
  const data=(p.extra.names??{}) as Row;
  const list=rows(data.records);
  const progress=(data.progress??{}) as Row;
  const vendors=["action","biedronka","dm","kaufland","lidl_plus","rossmann","zabka","manual"].map(id=>({id,name:retailer(id)}));
  const page=(offset:number)=>{p.nameOffset=offset;void p.load()};
  return html`<details><summary>${p.t("name_mappings")}</summary>
    <p>${Object.entries(data.migration??{}).map(([key,v])=>html`${p.t("stat_"+key)} · ${v} `)}</p>
    <button @click=${()=>void p.edit("reclassify",{})} ?disabled=${p.busy}>${p.t("reclassify")}</button>
    <button @click=${()=>void p.load()}>${p.t("refresh")}</button>
    <p>${Object.entries(progress).filter(([key])=>key!=="cursor").map(([key,v])=>html`${p.t("stat_"+key)} · ${key==="status"?p.t(String(v)):v} `)}</p>
    <details><summary>${p.t("create")}</summary>${nameEditor(p)}</details>
    <form @submit=${(event:SubmitEvent)=>{
      p.nameFilters=Object.fromEntries(Object.entries(p.formData(event)).filter(([,v])=>v));page(0)
    }}>
    <label><input type="checkbox" name="conflicts">${p.t("stat_conflicts")}</label>
    <input type="search" name="search" placeholder=${p.t("search")} maxlength="191">
    ${p.select("retailer",vendors,"")}${p.select("category",p.directory.categories??[],"")}
    <button>${p.t("search")}</button></form>
    ${list.map(row=>html`<div class="row"><span>${row.label} · ${retailer(row.retailer)}<small>${p.lookup("category",row.category)}</small></span>
       <button @click=${()=>p.editor={...row,kind:"name"}}>${p.t("edit")}</button>
       ${row.canonical?html`<button @click=${()=>{
         if(confirm(p.t("remove_record")+" "+row.label+"?"))void p.edit("name_mapping",{name:row.label,retailer:row.retailer,category:null})
       }}>${p.t("remove_record")}</button>`:nothing}</div>
       ${p.editor?.kind==="name"&&p.editor.id===row.id?nameEditor(p,row):nothing}`)}
    <button ?disabled=${p.nameOffset===0} @click=${()=>page(p.nameOffset-25)}>${p.t("previous")}</button>
    <button ?disabled=${list.length<25} @click=${()=>page(p.nameOffset+25)}>${p.t("next")}</button>
  </details>`;
}
