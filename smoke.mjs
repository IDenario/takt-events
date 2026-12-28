import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const browser = await chromium.launch({
  executablePath: process.env.CHROME || "/usr/bin/chromium",
  args: ["--no-sandbox", "--disable-dev-shm-usage"],
});
try {
  const context = await browser.newContext({
    viewport: { width: 390, height: 844 },
    permissions: ["geolocation", "clipboard-read", "clipboard-write"],
    geolocation: { latitude: 52.5294, longitude: 13.3978 },
  });
  const p = await context.newPage();
  p.setDefaultTimeout(15000);
  p.on("pageerror", console.error);
  const base = process.argv[2] || "https://idenario.github.io/takt-events/";
  await p.goto(base);
  await p.evaluate(()=>{localStorage.allPlaces="yes";localStorage.place="";localStorage.range=""}); await p.reload();
  await p.waitForSelector("article");
  const cards = p.locator("article");
  const click = (name) =>
    p.getByRole("button", { name, exact: true }).first().click();
  const count = await cards.count();
  assert(count > 0);
  console.log(count, "events");
  await p.screenshot({path:"__pycache__/ui.png"});
  assert(
    await p.evaluate(() => document.documentElement.scrollWidth <= innerWidth),
  );
  await click("Farbschema");
  await click("Favorit");
  await click("Favoriten");
  assert.equal(await cards.count(), 1);
  await cards.first().locator("button").first().click();
  await p.waitForSelector("dialog[open]");
  if (await p.getByText("Tickets", { exact: true }).count())
    assert.match(
      await p
        .getByText("Tickets", { exact: true })
        .first()
        .getAttribute("href"),
      /^https:/,
    );
  assert.match(
    await p.locator("dialog a").first().getAttribute("href"),
    /^https:/,
  );
  await click("Teilen");
  await p.getByText("Link kopiert").waitFor();
  await click("Schließen");
  await click("Feed");
  await p.locator("input[type=search]").fill("Gretchen");
  assert((await cards.count()) < count);
  await click("Zurücksetzen");
  await click("Filter");
  await p.getByLabel(/^Genre/).selectOption({ index: 1 });
  assert((await cards.count()) > 0);
  await click("Zurücksetzen");
  await p.getByLabel("Bis €").fill("20");
  assert((await cards.count()) < count);
  await click("Zurücksetzen");
  await click("Electronic");
  assert(await cards.count()>0);
  assert.equal(await cards.filter({hasNotText:"Electronic"}).count(),0);
  await click("Zurücksetzen");
  await click("Kalender öffnen");
  await click("Woche");
  assert.equal(await p.locator(".calgrid button").count(),7);
  await p.locator(".calgrid button:enabled").first().click();
  assert(await cards.count()>0);
  await click("Monat");
  assert(await p.locator(".calgrid button").count()>=28);
  await click("Liste öffnen");
  const sample=await p.evaluate(async()=> (await (await fetch("./events.json")).json()).events.find(e=>Object.keys(e.listen||{}).length));
  if(sample){
    await p.evaluate(id=>location.hash=id,sample.id);
    await p.getByText("Direkt hören", {exact:false}).waitFor();
    assert(await p.locator("dialog a.btn").count()>1);
  }
  console.log("mobile interactions OK");
} finally { await browser.close(); }
