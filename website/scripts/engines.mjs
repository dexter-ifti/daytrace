import { webkit, firefox } from "playwright";
import assert from "node:assert/strict";
for (const engine of [firefox, webkit]) {
  const browser = await engine.launch();
  try {
    const page = await browser.newPage({
      viewport: { width: 375, height: 812 },
      reducedMotion: "reduce",
    });
    page.setDefaultTimeout(5000);
    for (const path of [
      "/",
      "/docs/",
      "/privacy/",
      "/download/",
      "/changelog/",
      "/brand/",
    ]) {
      await page.goto((process.env.TEST_URL || "http://127.0.0.1:4321") + path);
      await page.evaluate(() => document.fonts.ready);
      assert(
        await page.evaluate(
          () => document.documentElement.scrollWidth <= window.innerWidth,
        ),
        path + " overflow",
      );
      if (path === "/") {
        await page.locator("#theme").click();
        await page.locator(".dashboard").click();
        await page.keyboard.press("Escape");
        await page.locator(".menu").click();
        await page.locator("#nav").waitFor({ state: "visible" });
      }
    }
    console.log(engine.name(), "passed");
  } finally {
    await browser.close();
  }
}
