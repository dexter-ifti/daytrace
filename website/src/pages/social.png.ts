import sharp from "sharp";
import { ribbons } from "../traces";
export async function GET() {
  const label = Buffer.from(
    `<svg xmlns="http://www.w3.org/2000/svg" width="1200" height="630"><rect width="100%" height="100%" fill="#090b10"/><defs><linearGradient id="fade"><stop offset=".68" stop-color="#000"/><stop offset=".92" stop-color="#fff"/></linearGradient><mask id="right"><rect width="1200" height="630" fill="url(#fade)"/></mask></defs><g mask="url(#right)" fill="none"><g transform="translate(0 -60) scale(.84 .85)">${ribbons}</g></g><g font-family="DejaVu Sans" fill="white"><text x="172" y="105" font-weight="bold" font-size="54">DayTrace</text><text x="65" y="200" font-size="46">Your day, <tspan fill="#8abaff">in parallel.</tspan></text><text x="65" y="264" font-size="30" fill="#b7c6dc">Linux desktop activity, projects and AI coding sessions</text></g></svg>`,
  );
  const logo = await sharp("public/logo.svg").resize(90).png().toBuffer();
  const dashboard = await sharp("../docs/screenshots/overview-dark.png")
    .extract({ left: 0, top: 0, width: 1120, height: 310 })
    .toBuffer();
  const png = await sharp(label)
    .composite([
      { input: logo, top: 36, left: 61 },
      { input: dashboard, top: 320, left: 40 },
    ])
    .png()
    .toBuffer();
  return new Response(new Uint8Array(png), {
    headers: { "Content-Type": "image/png" },
  });
}
