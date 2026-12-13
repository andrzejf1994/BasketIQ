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
      accounts: [{id:"account",name:"Test",retailer:"biedronka"}],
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
      complete:true,document_pdf:"${receiptPdf()}",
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
  !root.querySelector("#receipt-pdf").hidden,
  root.querySelector("#receipt-pdf").getContext("2d").getImageData(25,340,1,1).data[0] === 0,
];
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
document.body.dataset.result = checks.every(Boolean) ? "pass" : JSON.stringify(checks);
</script>`;

test("Polish mobile panel, receipt rendering, current price and split submission", async () => {
  const assetDir = new URL("../custom_components/basketiq/frontend/", import.meta.url);
  const server = createServer(async (request, response) => {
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
  } finally {
    socket?.close();
    browser.kill();
    await browserClosed;
    await new Promise(resolve => server.close(resolve));
    await rm(profile, {recursive:true, force:true, maxRetries:5, retryDelay:100});
  }
});
