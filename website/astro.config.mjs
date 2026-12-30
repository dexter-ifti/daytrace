import { defineConfig } from "astro/config";
import sitemap from "@astrojs/sitemap";
export default defineConfig({
  site: process.env.SITE_URL || "https://daytrace.xyz",
  integrations: [sitemap()],
  devToolbar: { enabled: false },
});
