import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import { once } from "node:events";
import { mkdtemp, readFile, rm } from "node:fs/promises";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { createServer } from "node:http";
import { test } from "node:test";
import { setTimeout as delay } from "node:timers/promises";

async function waitFor(probe) {
  for (let attempt = 0; attempt < 200; attempt++) {
    try {
      const result = await probe();
      if (result) return result;
    } catch (error) {
      if (error.code !== "ENOENT") throw error;
    }
    await delay(100);
  }
  throw new Error("Timed out waiting for the browser");
}
function receiptPdf() {
  const objects = [
    "<< /Type /Catalog /Pages 2 0 R >>",
    "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
    "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 100 200] /Contents 4 0 R >>",
    "<< /Length 16 >>\nstream\n10 10 30 30 re f\nendstream",
  ];
  let pdf = "%PDF-1.4\n";
  const offsets = [];
  for (const [index, object] of objects.entries()) {
    offsets.push(pdf.length);
    pdf += `${index + 1} 0 obj\n${object}\nendobj\n`;
  }
  const xref = pdf.length;
  pdf += "xref\n0 5\n0000000000 65535 f \n";
  for (const offset of offsets) pdf += `${String(offset).padStart(10,"0")} 00000 n \n`;
  pdf += `trailer\n<< /Size 5 /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  return Buffer.from(pdf).toString("base64");
}

const fixture = `<!doctype html><meta charset="utf-8"><body><script type="module">
import "/basketiq_static/panel.js";
const panel = document.createElement("basketiq-panel");
const seen = [];
panel.hass = {
  language: "pl",
  states: {},
  callWS: async message => {
    seen.push(message);
    if (message.view === "directory") return {
      accounts: [{id:"account",name:"Test",retailer:"biedronka"},{id:"store",name:"Action",retailer:"action",enabled:true,weekly:{current:[{name:"Tea"}],upcoming:[{name:"Coffee"}]}},{id:"lidl",name:"Lidl Plus",retailer:"lidl_plus",enabled:true,gift:[{id:"x"}],scratch:[],actions:[{kind:"gift",state:"pending",external:"x"}]}],
      products: [{id:"old",name:"Herbata"},{id:"new",name:"Zielona herbata"}],
    };
    if (["price_index","prices","shrinkflation","products","split_history"].includes(message.view)) return [];
    if (message.view === "split_items") return [{id:"line",name:"Zielona herbata",quantity:"1",unit:"piece",total:123,currency:"PLN"}];
    if (message.operation === "split") return {operation:"split1",lines:1};
    if (message.operation === "current_price") return {currency:"PLN",current:499,store:"123",observed:"2026-01-01",available:true};
    if (message.view === "receipts") {
      return Array.from({length:25}, (_, i) => ({purchased:"2026-01-01",account_name:"Test",
        currency:"PLN",total:i === 0 ? 123 : 200,complete:true, account:"account", external:String(i)}));
    }
    if (message.view === "receipt") return {purchased:"2026-01-01",currency:"PLN",total:123,
      coverage:{quantities:false,known_unit_prices:false,amount_known:true},complete:true,document_pdf:"${receiptPdf()}",
      document_html:"<table><tr><td>Bezpieczny paragon</td></tr></table>",items:[{name:"<svg onload=alert(1)>",quantity:"1",unit:"l",total:123}]};
    return {currency_totals: []};
  },
};
document.body.append(panel);
const tick = () => new Promise(resolve => setTimeout(resolve, 20));
await tick();
const root = panel.shadowRoot;
const click = text => [...root.querySelectorAll("button")].find(button => button.textContent.trim() === text).click();
click("Paragony");
await tick();
click("Następna");
await tick();
click("Paragon");
await tick();
root.querySelector("#receipt-pdf").closest("details").open = true;
click("Wyświetl stronę PDF");
for (let index = 0; index < 150 && root.querySelector("#receipt-pdf").hidden && !panel.error; index++) await tick();
const checks = [
  seen.some(msg => msg.type === "basketiq/query" && msg.view === "receipts" && msg.offset === 25),
  seen.some(msg => msg.view === "receipt" && msg.account === "account" && msg.external === "0"),
  root.textContent.includes("<svg onload=alert(1)>"),
  !root.querySelector("td svg"),
  root.textContent.includes("Zamknij"),
  root.querySelector("iframe").hasAttribute("sandbox"),
  root.querySelector("iframe").style.colorScheme==="light",
  root.textContent.includes("Znane ilości · Nie"),
  !root.querySelector("#receipt-pdf").hidden,
  root.querySelector("#receipt-pdf").getContext("2d").getImageData(25,340,1,1).data[0] === 0,
];
click("Produkty");
await tick();
click("Ceny");
await tick();
const lookup = root.querySelector('input[name="ean"]').form;
lookup.closest("details").open = true;
lookup.elements.store.value = "123";
lookup.elements.ean.value = "5900000000000";
lookup.requestSubmit();
await tick();
checks.push(seen.some(msg => msg.operation === "current_price" && msg.data.ean === "5900000000000"));
checks.push(root.textContent.includes("4,99"));
click("Produkty");
await tick();
const split = [...root.querySelectorAll("details")].find(node => node.querySelector("summary").textContent === "Rozdziel produkt");
split.open = true;
split.querySelector("select").value = "old";
split.querySelector("form").requestSubmit();
await tick();
split.querySelector('input[type="checkbox"]').click();
await tick();
const destination = split.querySelector('select[name="destination"]');
destination.value = "new";
destination.form.requestSubmit();
await tick();
checks.push(seen.some(msg => msg.operation === "split" && msg.data.destination === "new" && msg.data.items[0] === "line"));
panel.navigate("accounts");await tick();
checks.push(root.textContent.includes("W tym tygodniu"),root.textContent.includes("W przyszłym tygodniu"));
checks.push(root.textContent.includes("Oczekuje na potwierdzenie"));
checks.push([...root.querySelectorAll("button")].some(b=>b.disabled && b.textContent.trim()==="Otwórz bezpłatny prezent"));
checks.push(!seen.some(m=>["open_gift","reveal_scratch"].includes(m.operation)));
checks.push(document.documentElement.scrollWidth<=innerWidth);
document.body.dataset.result = checks.every(Boolean) ? "pass" : JSON.stringify(checks);
</script>`;

test("Responsive bilingual dashboard, filters, charts, receipt PDF, prices, budget and splitting", async () => {
  const assetDir = new URL("../custom_components/basketiq/frontend/", import.meta.url);
  const server = createServer(async (request, response) => {
    if(request.url==="/preview.js"){
      response.setHeader("Content-Type","text/javascript");
      response.end(await readFile(new URL("preview.js",import.meta.url)));return;
    }
    if(request.url==="/visual"){
      response.setHeader("Content-Type","text/html");
      response.end(`<!doctype html><meta charset="utf-8"><body style="margin:0"><script type=module>
        import "/basketiq_static/panel.js";import {preview} from "/preview.js";
        window.p=document.createElement("basketiq-panel");window.seen=preview(p);p.updateComplete.then(()=>window.root=p.shadowRoot);
      </script>`);return;
    }
    const asset = /^\/basketiq_static\/((?:assets\/)?[\w.-]+\.js)$/.exec(request.url)?.[1];
    if (asset) {
      try {
        response.setHeader("Content-Type","text/javascript");
        response.end(await readFile(new URL(asset, assetDir)));
      } catch {
        response.writeHead(404).end();
      }
    } else {
      response.setHeader("Content-Type","text/html");
      response.end(fixture);
    }
  });
  await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
  const profile = await mkdtemp(join(tmpdir(), "basketiq-browser-"));
  const browser = spawn(process.env.CHROMIUM || "chromium", [
    "--headless", "--no-sandbox", "--disable-gpu", "--no-proxy-server",
    "--disable-dev-shm-usage", "--remote-debugging-port=0",
    `--user-data-dir=${profile}`, "about:blank",
  ], {stdio:"ignore"});
  const browserClosed = new Promise(resolve => browser.once("close", resolve));
  let socket;
  try {
    const portFile = await waitFor(() => readFile(join(profile, "DevToolsActivePort"), "utf8"));
    const port = portFile.split("\n")[0];
    const pages = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    socket = new WebSocket(pages.find(page => page.type === "page").webSocketDebuggerUrl);
    await once(socket, "open");
    let id = 0;
    async function command(method, params) {
      const request = ++id;
      const response = new Promise((resolve, reject) => {
        const listener = event => {
          const message = JSON.parse(event.data);
          if (message.id !== request) return;
          socket.removeEventListener("message", listener);
          if (message.error) reject(message.error);
          else resolve(message.result);
        };
        socket.addEventListener("message", listener);
      });
      socket.send(JSON.stringify({id:request, method, params}));
      return response;
    }
    await command("Emulation.setDeviceMetricsOverride", { width:390, height:844, deviceScaleFactor:1, mobile:true });
    await command("Page.navigate", { url:`http://127.0.0.1:${server.address().port}/` });
    const result = await waitFor(async () => (await command("Runtime.evaluate", {
      expression:"document.body?.dataset.result", returnByValue:true,
    })).result.value);
    assert.equal(result, "pass");
    await command("Page.navigate",{url:`http://127.0.0.1:${server.address().port}/visual`});
    const evaluate=async expression=>{
      const response=await command("Runtime.evaluate",{expression,returnByValue:true,awaitPromise:true});
      if(response.exceptionDetails)throw Error(response.exceptionDetails.exception?.description);
      return response.result.value;
    };
    await waitFor(()=>evaluate("window.p?.shadowRoot?.querySelector('.kpi')?.textContent"));
    for(const width of [390,768,1440]){
      await command("Emulation.setDeviceMetricsOverride",{width,height:900,deviceScaleFactor:1,mobile:false});
      for(const darkMode of [true,false]){
        assert.equal(await evaluate(`(async()=>{
          p.hass={...p.hass,themes:{darkMode:${darkMode}}};
          await p.updateComplete;
          return p.hasAttribute("dark")===${darkMode}&&document.documentElement.scrollWidth<=innerWidth&&root.querySelectorAll("nav button").length===7;
        })()`),true);
      }
    }
    await command("Emulation.setDeviceMetricsOverride",{width:390,height:844,deviceScaleFactor:1,mobile:false});
    const checks=await evaluate(`(async()=>{
      const tick=()=>new Promise(resolve=>setTimeout(resolve,30));
      const checks=[root.textContent.includes("983,92"),root.textContent.includes("75,69")];
      const period=root.querySelector(".tools select");
      period.value="last30";period.dispatchEvent(new Event("change"));await tick();
      checks.push(seen.filter(m=>m.view==="directory").length===1);
      const option=root.querySelectorAll(".tools select")[1];
      option.value="biedronka";option.dispatchEvent(new Event("change"));await tick();
      checks.push(seen.some(m=>m.view==="overview"&&m.filters.retailer==="biedronka"));
      root.querySelector(".bars button").click();await tick();
      checks.push(p.view==="receipts"&&p.filters.start===p.filters.end&&p.filters.currency==="PLN");
      root.querySelector("tbody button").click();await tick();
      checks.push(p.detail.total===10212);
      const first=root.querySelector("td button.link");first.click();await tick();
      checks.push(p.view==="product_detail",root.querySelectorAll(".pricechart polyline").length===2);
      root.querySelector("section button").click();await tick();
      checks.push(root.querySelector("dialog").open);
      root.querySelector("dialog").close();await tick();
      p.navigate("products");await tick();
      const input=root.querySelector(".quick input");
      for(const value of ["ml","mle","mleko"]){input.value=value;input.dispatchEvent(new Event("input"))}
      await new Promise(resolve=>setTimeout(resolve,400));
      checks.push(seen.filter(m=>m.view==="products"&&m.filters.search).length===1);
      p.navigate("mapping");await tick();
      checks.push(seen.some(m=>m.view==="name_mappings"),root.textContent.includes(p.t("reclassify")));
      p.navigate("categories");await tick();
      checks.push(root.textContent.includes(p.t("find_category")));
      p.navigate("suggestions");await tick();
      checks.push(root.querySelector(".shop span:last-of-type").getBoundingClientRect().width>100);
      root.querySelector(".shop .row button:last-child").click();await tick();
      checks.push(root.querySelector("#suggestion").open);
      root.querySelector("#suggestion").close();await tick();
      p.navigate("budgets");await tick();
      const amount=root.querySelector('input[name="amount"]');amount.value="123.45";
      amount.form.requestSubmit();await tick();
      checks.push(seen.some(m=>m.operation==="budget"&&m.data.amount===12345));
      p.hass={...p.hass,language:"en"};p.navigate("overview");await tick();
      checks.push(root.textContent.includes("Overview"),root.textContent.includes("Nabiał i jaja"));
      return checks;
    })()`);
    assert.ok(checks.every(Boolean),JSON.stringify(checks));

  } finally {
    socket?.close();
    browser.kill();
    await browserClosed;
    await new Promise(resolve => server.close(resolve));
    await rm(profile, {recursive:true, force:true, maxRetries:5, retryDelay:100});
  }
});
