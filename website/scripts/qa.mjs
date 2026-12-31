import { chromium } from "playwright";
import { AxeBuilder } from "@axe-core/playwright";
import assert from "node:assert/strict";
import { mkdir, writeFile } from "node:fs/promises";
const base = process.env.TEST_URL || "http://127.0.0.1:4321";
const browser = await chromium.launch();
const dir = "artifacts";
await mkdir(dir, { recursive: true });
const errors = [],
  links = new Set(),
  external = new Set();
try {
  for (const width of [375, 768, 1024, 1440, 1920]) {
    const context = await browser.newContext({
      viewport: { width, height: width === 375 ? 812 : 960 },
      hasTouch: width <= 768,
      permissions: ["clipboard-read", "clipboard-write"],
    });
    const page = await context.newPage();
    page.setDefaultTimeout(4500);
    page.on("pageerror", (e) => errors.push(String(e)));
    page.on("response", (r) => {
      if (r.status() >= 400) errors.push(r.url());
    });
    for (const route of [
      "/",
      "/download/",
      "/docs/",
      "/privacy/",
      "/changelog/",
      "/brand/",
    ]) {
      const url = base + route;
      await page.goto(url);
      await page.evaluate(async () => {
        await document.fonts.ready;
        await Promise.all(
          Array.from(document.images)
            .filter((i) => i.src)
            .map((i) => {
              i.loading = "eager";
              return i.decode();
            }),
        );
      });
      const name = (route.split("/")[1] || "home") + "-" + width;
      if (
        await page.evaluate(
          () => document.documentElement.scrollWidth > window.innerWidth,
        )
      )
        errors.push(name + " overflow");
      await page.screenshot({
        path: dir + "/" + name + ".png",
        fullPage: true,
      });
      if (route === "/")
        await page.screenshot({ path: dir + "/hero-" + width + ".png" });
      if (width === 375 || width === 1440) {
        const { violations } = await new AxeBuilder({ page }).analyze();
        for (const v of violations)
          errors.push([
            name,
            v.id,
            v.nodes.map((n) => n.target),
            v.nodes[0].failureSummary,
          ]);
      }
      if (width === 1440) {
        for (const href of await page
          .locator("a")
          .evaluateAll((as) => as.map((a) => a.href))) {
          if (href.startsWith(base + "/")) links.add(href);
          else external.add(href);
        }
      }
      if (route === "/") {
        if (width <= 768) {
          await page.locator(".menu").tap();
          assert(await page.locator("#nav").isVisible());
          await page.keyboard.press("Escape");
          assert(!(await page.locator("#nav").isVisible()));
        }
        await page.locator(".dashboard").click();
        assert(await page.locator("dialog").isVisible());
        await page.keyboard.press("Escape");
        await page.locator("#shift").press("End");
        assert.equal(
          await page.locator(".totals strong").last().innerText(),
          "0 min",
        );
        await page.locator("#shift").press("Home");
        assert.equal(
          await page.locator(".totals strong").last().innerText(),
          "60 min",
        );
        const seen = new Set();
        for (let mode = 0; mode < 2; mode++) {
          for (const b of await page.locator(".views button").all()) {
            if (width <= 768) await b.tap();
            else await b.press("Enter");
            seen.add(
              await page.locator("#screen").evaluate(async (i) => {
                await i.decode();
                return i.src;
              }),
            );
          }
          await page.locator("#theme").click();
        }
        assert.equal(seen.size, 14);
        await page.locator("summary").first().click();
        assert(await page.locator("details[open]").first().isVisible());
      }
      if (route === "/docs/" || route === "/download/") {
        for (const pre of await page.locator("article pre").all()) {
          await pre.locator("button").click();
          assert.equal(
            await page.evaluate(() => navigator.clipboard.readText()),
            (await pre.locator("code").textContent()).trim(),
          );
        }
      }
    }
    console.log(width, "complete", errors.length, "findings");
    await context.close();
  }
  const page = await browser.newPage();
  for (const href of links) {
    const u = new URL(href);
    const response = await page.request.get(href);
    if (
      !response.ok() ||
      (u.hash &&
        !(await response.text()).includes('id="' + u.hash.slice(1) + '"'))
    )
      errors.push(href);
  }
  await writeFile(dir + "/links.txt", [...external].sort().join("\n") + "\n");
  console.log(links.size, "internal links", external.size, "external links");
  await writeFile(dir + "/findings.json", JSON.stringify(errors, null, 2));
  assert.deepEqual(errors, []);
} finally {
  await browser.close();
}
