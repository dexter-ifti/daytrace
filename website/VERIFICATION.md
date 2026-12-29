# Website verification · 27 December 2026

The static build was served on loopback with Astro preview. Astro type checking returned zero errors, warnings or hints. ESLint and Prettier passed.

Playwright Chromium exercised all five routes at 375, 768, 1024, 1440 and 1920 CSS pixels. No page exceeded the viewport. Tests decoded images, opened the screenshot viewer, exercised both slider endpoints and all fourteen tour states, opened the FAQ, checked the compact menu and compared copied commands with the displayed blocks. The suite validated 46 internal link targets, including fragments and image links.

Firefox and WebKit passed additional 375-pixel smoke tests on all routes with reduced motion. These covered page width, the screenshot theme, dialog and mobile menu. WebKit used a temporary launcher with isolated system libraries.

Axe scanned all five pages at 375 and 1440. An initial mobile accessible name mismatch on the image link was fixed. The final default-state scans reported no violations. These checks do not establish full WCAG conformance. Physical hardware, assistive technology and real-user performance remain untested.

All 23 linked GitHub destinations returned HTTP 200 following redirects. The downloaded RPM, DEB, named archive, extension and SHA256SUMS matched the GitHub API digests. All share one origin and the packages are unsigned.

## Homepage lab audit

Lighthouse 13.9.1 and headless Chromium 161, one simulated mobile and one desktop run. Local preview, cold navigation, 139 KiB transferred in each. Scores can change on deployment.

| Preset | Performance | Accessibility | Best practices | SEO | FCP | LCP | CLS | TBT |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Mobile | 100 | 100 | 100 | 100 | 0.8 s | 1.5 s | 0 | 0 ms |
| Desktop | 100 | 100 | 100 | 100 | 0.2 s | 0.4 s | 0 | 0 ms |

## Release following · 29 December 2026

The release script was run against simulated GitHub replies for a new candidate, a stable release published before a newer candidate, and a release with a missing package. It chose the candidate, chose the stable release, and kept the previous manifest. The site was built as RC3 and the Chromium suite passed all five routes and widths with no findings, including the default-state Axe scans. WebKit was not repeated because its system libraries were unavailable. Lighthouse was not repeated.

## Native verification

RC2 recorded foreground activity, idle and lock periods over several days on real GNOME Wayland hardware. The history came from the maintainer and no distribution was recorded, so it does not complete the acceptance checklist for any of them. The kept awake and suspended states, Codex hooks, SSH transfer and notifications have not been confirmed on a real desktop. Repository checks use synthetic input and isolated XDG directories with D-Bus and Xvfb.
