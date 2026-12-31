# DayTrace website

This static Astro site lives under website/ and needs the enclosing repository. The build reads Markdown and GTK screenshots from the parent tree. It never starts DayTrace or its collector. There is no server-side application, analytics service or visitor-time GitHub API request.

## Develop

Use Node 24 and npm. From the repository root run

```sh
cd website
npm ci
npm run dev
```

Open the address printed by Astro. The six routes use trailing slashes. Edit the shared header and metadata in [Layout](src/Layout.astro), reading layout in [Article](src/Article.astro), and typography and colors in [base.css](src/base.css). [Design direction](DESIGN.md) and [product context](PRODUCT.md) describe the constraints.

## Build and verify

Set SITE_URL to the origin that will actually serve the site. The default is the production address, https://daytrace.xyz. The origin controls canonicals, Open Graph, structured data, robots and sitemap. Use an HTTPS domain root without a path prefix. Rebuild whenever the domain changes.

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

## Deploy to Vercel

The production site runs on Vercel. Set the root directory to website and include files outside it, because the build reads the guides and screenshots in the parent tree. Select Node 24. Set SITE_URL when the public origin is not https://daytrace.xyz.

[vercel.json](vercel.json) sets the security headers and marks hashed Astro assets immutable. HTML and release information should revalidate. After changing it check a deployment with `curl -I`. On another static host, serve dist/ at the domain root, use dist/404.html for missing pages and reproduce those headers. A GitHub Pages project under a /daytrace/ prefix would need base-path changes to absolute internal links and assets first.

## Maintain releases

The site always offers the newest published GitHub release. A stable release takes priority over a candidate. Tags must look like v0.2.0-rc.3 or v1.0.0.

[The release script](scripts/release.mjs) runs before each build. It finds that release, checks that it has exactly one Fedora RPM, DEB, source archive, extension ZIP and SHA256SUMS with a GitHub digest, adds the RHEL, openSUSE and Arch packages when present, and writes [the manifest](src/release.json). Version labels and download links come from the manifest. If GitHub is unreachable or the files are unexpected, the build keeps the checked-in manifest and warns.

Publishing a release starts the [website release workflow](../.github/workflows/website-release.yml). It commits the new manifest to main and the host redeploys. Run the workflow by hand to retry. It has write access to repository contents for this commit only.

Before publishing, move Unreleased in CHANGELOG.md under the new version. The changelog page fails to build without that section, which leaves the previous site online. Update the filenames in the setup guide, the compatibility matrix, and the testing statements on the home, download and changelog pages. To refresh by hand run

```sh
node scripts/release.mjs --refresh
git diff -- src/release.json
```

## Maintain documentation

Edit the authoritative repository setup guide, extension guide, compatibility matrix and changelog first. [The guide adapter](src/guide.ts) extracts named sections, sanitizes rendered Markdown and separates commands for different providers. Add entries to its sections array for new anchors and navigation. Update selectors if upstream headings or the desktop configuration paragraph change. Preserve the distinction between enabling the extension and consenting to recording. Review each copied command and remove any remote image references. The product tour uses both screenshot themes from docs/screenshots. Replace only with real GTK captures using synthetic data.

The home page plays src/walkthrough.mp4 and shows src/walkthrough.png until the visitor presses play. Use H.264 with AAC audio, keep it to a few megabytes, move the index to the front with ffmpeg's `-movflags +faststart` and strip metadata. If the length changes, update the wording in [Walkthrough](src/Walkthrough.astro).

The download page plays src/install.mp4 the same way, with src/install.png as the still and src/install.vtt as captions. The narration, captions and commands must match the setup guide, so replace all three together when an installation step changes. If the length changes, update the wording in [Install](src/Install.astro).

Vite may warn about /traces.svg while resolving CSS. Astro writes that SVG later during static route generation. Confirm dist/traces.svg is present in the finished output.

## Maintain the brand kit

The [brand page](src/pages/brand.astro) offers the files in public/brand/. The SVG logos and outlined wordmarks are checked in. [The brand script](scripts/brand.mjs) renders the README banner, the release image, both video stills and the PNG logo from the shared [traces](src/traces.ts). It needs Playwright Chromium. The release image uses the tag in the manifest unless you pass one.

```sh
npm run brand
npm run brand -- v0.2.0-rc.6
```

## Impeccable design checks

The Codex project hook looks for the Impeccable launcher at `.agents/skills/impeccable/scripts/impeccable` in the repository root. Install the skill there or link a trusted local installation. Keep machine-specific links and consent settings out of Git. Without the launcher the hook skips checks.

Run these from the repository root to verify the hook and the website records.

```sh
.agents/skills/impeccable/scripts/impeccable hooks status
.agents/skills/impeccable/scripts/impeccable doctor --target website
```

Reload Codex settings and review the project hook in `/hooks` before relying on automatic checks.
