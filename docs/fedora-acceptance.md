# Native acceptance record for 0.2.0rc1

All boxes are open. Use an expendable Fedora Workstation account, synthetic applications and isolated history. Record Fedora release, architecture, package hashes, GNOME major, Wayland session, GTK and Libadwaita versions, and exact observations per run.

- [ ] Build without --nodeps twice from identical sources. Compare RPM payloads and hashes, check dependencies, SELinux, AppStream and desktop metadata, install, launch and remove. Verify no activation from installation.
- [ ] Upgrade a copied v1 fixture, compare counts, timestamps and consent. Verify private directory and socket modes. Test interrupted upgrades and offline preservation.
- [ ] On each of Shell 48, 49, 50 and 51 exercise extension discovery, panel state, launcher, pause/resume, lock visibility, null focus, mapping, exclusions, title changes, idle inhibition, suspend/wake and a service restart. Repeat enable/disable 20 times. Measure idle and active Shell CPU and memory against a disabled baseline.
- [ ] Join a video call without touching input past the idle threshold and expect kept awake with the browser. Leave the desk without a call and expect idle from the last input. Suspend for at least five minutes and expect suspended.
- [ ] Test login activation across logout. Kill and restart with two overlapping synthetic children. Check unknown gaps, clipping, DST transitions, timezone change and midnight rollover after refresh.
- [ ] Run the GTK stress script on hardware rendering. Test fractional scaling, high contrast, keyboard, screen reader, light/dark appearance, notifications and suppressed delivery. Capture a native backtrace on any GDK assertion.
- [ ] Test both providers with disposable settings and explicit consent. Verify prompt and response omission, trust, terminal job control, failure and interruption. Verify removal preserves other groups.
- [ ] With a trusted SSH test host verify staged export, unavailable server, changed host key, interrupted transfer, duplicate handling and alias pinning. Browser acceptance is separate and the feature must stay disabled.
- [ ] Run overnight and repeat during disk pressure, interrupted backups and recovery. Check bounded RSS, descriptors, writes, IPC latency and service logs without collecting personal content.
