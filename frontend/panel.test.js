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
  for (let attempt = 0; attempt < 50; attempt++) {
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
const fixture = `<!doctype html><meta charset="utf-8"><body><script type="module">
import "/panel.js";
const panel = document.createElement("basketiq-panel");
const seen = [];
panel.hass = {
  language: "pl",
  states: {},
  callWS: async message => {
    seen.push(message);
    if (message.view === "directory") return {accounts: [{id:"account",name:"Test"}]};
    if (message.view === "receipts") {
      return Array.from({length:25}, (_, i) => ({purchased:"2026-01-01",account_name:"Test",
        currency:"PLN",total:i === 0 ? 123 : 200,complete:true, account:"account", external:String(i)}));
    }
    if (message.view === "receipt") return {purchased:"2026-01-01",currency:"PLN",total:123,
      complete:true,items:[{name:"<svg onload=alert(1)>",quantity:"1",unit:"l",total:123}]};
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
const checks = [
  seen.some(msg => msg.type === "basketiq/query" && msg.view === "receipts" && msg.offset === 25),
  seen.some(msg => msg.view === "receipt" && msg.account === "account" && msg.external === "0"),
  root.textContent.includes("<svg onload=alert(1)>"),
  !root.querySelector("td svg"),
  root.textContent.includes("Zamknij"),
];
document.body.dataset.result = checks.every(Boolean) ? "pass" : JSON.stringify(checks);
</script>`;

test("Polish navigation, receipt pagination, and escaped source text", async () => {
  const bundle = await readFile(new URL("../custom_components/basketiq/frontend/panel.js", import.meta.url));
  const server = createServer((request, response) => {
    response.setHeader("Content-Type", request.url === "/panel.js" ? "text/javascript" : "text/html");
    response.end(request.url === "/panel.js" ? bundle : fixture);
  });
  await new Promise(resolve => server.listen(0, "127.0.0.1", resolve));
  const profile = await mkdtemp(join(tmpdir(), "basketiq-browser-"));
  const browser = spawn(process.env.CHROMIUM || "chromium", [
    "--headless", "--no-sandbox", "--disable-gpu", "--no-proxy-server",
    "--disable-dev-shm-usage", "--remote-debugging-port=0",
    `--user-data-dir=${profile}`, "about:blank",
  ], {stdio:"ignore"});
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
    await command("Page.navigate", { url:`http://127.0.0.1:${server.address().port}/` });
    const result = await waitFor(async () => (await command("Runtime.evaluate", {
      expression:"document.body?.dataset.result", returnByValue:true,
    })).result.value);
    assert.equal(result, "pass");
  } finally {
    socket?.close();
    browser.kill();
    await new Promise(resolve => server.close(resolve));
    await rm(profile, {recursive:true, force:true});
  }
});
