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

## Native verification

The final make check passed 54 tests, including the GJS simulations. Repository checks use synthetic input and isolated XDG directories with D-Bus and Xvfb. No real GNOME Wayland session, live provider, SSH transfer or package installation was tested. No user profile was enabled. RC2 remains a public beta.
