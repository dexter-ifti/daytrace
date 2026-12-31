// Renders the README banner, release card, video stills and PNG logo.
// Run by hand from website/. An optional tag sets the release card version.
import { chromium } from "playwright";
import { Buffer } from "node:buffer";
import { readFile } from "node:fs/promises";
import sharp from "sharp";
import { traces } from "../src/traces.ts";

const manifest = JSON.parse(await readFile("src/release.json", "utf8"));
const tag = process.argv[2] || manifest.tag;
if (!/^v\d+\.\d+\.\d+(-rc\.\d+)?$/.test(tag))
  throw new Error("Expected a tag like v0.2.0-rc.3");
const version = tag.slice(1).replace("-rc.", " RC");
const data = async (type, path) =>
  `data:${type};base64,` + (await readFile(path)).toString("base64");
const font = await data(
  "font/woff2",
  "node_modules/@fontsource-variable/instrument-sans/files/instrument-sans-latin-wght-normal.woff2",
);
const logo = await data("image/svg+xml", "public/logo.svg");
const lines =
  "data:image/svg+xml;base64," + Buffer.from(traces).toString("base64");

// File, width, height, headline size, headline, line below.
const tagline = "Your day, <b>in parallel.</b>";
const cards = [
  [
    "../docs/brand/banner.png",
    1600,
    500,
    108,
    tagline,
    "Desktop, projects and AI coding agents on one Linux timeline",
  ],
  [
    "../docs/brand/release.png",
    1200,
    630,
    116,
    "DayTrace " + version,
    "Your day, in parallel.",
  ],
  [
    "src/install.png",
    1920,
    1080,
    150,
    "Install DayTrace",
    "on Linux with GNOME",
  ],
  [
    "src/walkthrough.png",
    720,
    720,
    84,
    "One day in DayTrace",
    "74 seconds, demo data",
  ],
];
const browser = await chromium.launch();
try {
  const page = await browser.newPage();
  for (const [path, width, height, size, title, text] of cards) {
    await page.setViewportSize({ width, height });
    await page.setContent(`<style>
      @font-face { font-family: Brand; src: url(${font}); font-weight: 400 700 }
      body { margin: 0; height: 100vh; display: grid; place-content: center; justify-items: center; text-align: center; background: #090b10; color: #f6f6f7; font-family: Brand }
      .lines { position: absolute; inset: 0; background: url(${lines}) center/100% 100%; mask: radial-gradient(ellipse 62% 56%, #0002 45%, #000 85%) }
      img, h1, p { position: relative }
      img { width: ${size * 0.9}px }
      h1 { font-size: ${size}px; font-weight: 620; letter-spacing: -.04em; line-height: 1.05; margin: ${size * 0.22}px 0 ${size * 0.2}px; max-width: 92vw; text-wrap: balance }
      b { font-weight: inherit; color: #8abaff }
      p { font-size: ${size * 0.3}px; margin: 0; color: #c5cad4 }
    </style><div class="lines"></div><img src="${logo}"><h1>${title}</h1><p>${text}</p>`);
    await page.evaluate(() => document.fonts.ready);
    await sharp(await page.screenshot())
      .png({ palette: true, quality: 95 })
      .toFile(path);
    console.log(path);
  }
} finally {
  await browser.close();
}
await sharp("public/logo.svg", { density: 288 })
  .resize(512)
  .png()
  .toFile("public/brand/daytrace-logo-512.png");
