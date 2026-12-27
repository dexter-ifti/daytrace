# DayTrace website

This static Astro site lives under website/ and needs the enclosing repository. The build reads Markdown and GTK screenshots from the parent tree. It never starts DayTrace or its collector. There is no server-side application, analytics service or visitor-time GitHub API request.

## Develop

Use Node 24 and npm. From the repository root run

```sh
cd website
npm ci
npm run dev
```

Open the address printed by Astro. The five routes use trailing slashes. Edit the shared header and metadata in [Layout](src/Layout.astro), reading layout in [Article](src/Article.astro), and typography and colors in [base.css](src/base.css). [Design direction](DESIGN.md) and [product context](PRODUCT.md) describe the constraints.

## Build and verify

Set SITE_URL to the origin that will actually serve the site. The default https://dexter-ifti.github.io is an unverified development placeholder. The origin controls canonicals, Open Graph, structured data, robots and sitemap. Use an HTTPS domain root without a path prefix. Rebuild whenever the domain changes.

```sh
npm run check
npm run lint
SITE_URL=https://example.org npm run build
npm run preview -- --host 127.0.0.1
```

Replace the example origin before deploying. The static output is dist/. Use an HTTP server with directory index support. Opening HTML directly from disk bypasses routing and clipboard requirements.

With the preview running on port 4321, run the following in website/. Playwright browsers need their Linux system dependencies. The Lighthouse script is for an isolated local preview in a disposable test environment.

```sh
npx playwright install chromium firefox webkit
npm run qa
node scripts/engines.mjs
bash scripts/audit.sh
npx astro preview stop
```

Set TEST_URL without a trailing slash for a different local port. Generated full-page screenshots, link lists and JSON reports are under artifacts/ and ignored by Git. See [verification](VERIFICATION.md) for the measured run and native testing boundary. Before commits also run the root make check as described in the repository README.

## Deploy to Cloudflare Pages

Use the full repository checkout and leave the project root at the repository root. Select Node 24, set SITE_URL to the intended public origin, and use this build command.

```sh
cd website && npm ci && npm run build
```

Set the output directory to website/dist. The included public/_headers file marks hashed Astro assets immutable. HTML and release information should revalidate. On other static hosts, serve the same directory at the domain root and reproduce those headers. A GitHub Pages project under a /daytrace/ prefix would need base-path changes to absolute internal links and assets first. No publishing workflow or DNS changes are included.

## Maintain releases

The approved candidate is intentionally pinned. The prebuild script fetches its GitHub release metadata once and checks the expected tag, prerelease status, asset names, URLs and SHA256 digests against [the local manifest](src/release.json). Offline, rate-limited or changed responses leave the reviewed manifest in use with a warning. Review unexpected differences before publishing.

For a new candidate, update the tag and expected files in [the release script](scripts/release.mjs) and [links](src/links.ts). Keep the package order aligned with [download options](src/pages/download.astro). Then run

```sh
node scripts/release.mjs --refresh
git diff -- src/release.json
```

Validate the digests and release notes, synchronize exact commands and version references, update compatibility and FAQ copy, and move published history into [the changelog](src/pages/changelog.astro). A stable release requires an explicit status change in the validator and copy. Check the GitHub targets listed by npm run qa and repeat the build and browser tests before committing.

## Maintain documentation

Edit the authoritative repository setup guide, extension guide, compatibility matrix and changelog first. [The guide adapter](src/guide.ts) extracts named sections, sanitizes rendered Markdown and separates commands for different providers. Add entries to its sections array for new anchors and navigation. Update selectors if upstream headings or the desktop configuration paragraph change. Preserve the distinction between enabling the extension and consenting to recording. Review each copied command and remove any remote image references. The product tour uses both screenshot themes from docs/screenshots. Replace only with real GTK captures using synthetic data.

Vite may warn about /traces.svg while resolving CSS. Astro writes that SVG later during static route generation. Confirm dist/traces.svg is present in the finished output.

## Impeccable design checks

The Codex project hook looks for the Impeccable launcher at `.agents/skills/impeccable/scripts/impeccable` in the repository root. Install the skill there or link a trusted local installation. Keep machine-specific links and consent settings out of Git. Without the launcher the hook skips checks.

Run these from the repository root to verify the hook and the website records.

```sh
.agents/skills/impeccable/scripts/impeccable hooks status
.agents/skills/impeccable/scripts/impeccable doctor --target website
```

Reload Codex settings and review the project hook in `/hooks` before relying on automatic checks.
