# 0.2.0rc1 verification

Ubuntu 24.04 ARM64, Python 3.12.3, GTK 4.14, Libadwaita 1.5, Xvfb Cairo, GJS doubles and Node. No actual user service manager in the private test bus. The unavailable-manager diagnostic was expected. Tests used synthetic input and private temporary roots.

- Ruff formatting and lint passed. Mypy passed across 22 package files.
- 52 pytest cases passed without skips in make check and again under coverage. [Combined statement and branch report](coverage.md) includes child processes where instrumentation can load. It excludes JS and system-native code.
- Coverage includes deterministic replay and union oracles, migration from the original schema, SQL failure recovery, pause and reconnect, DST, project matching, lifecycle and hooks, devices, IPC and links, backups and opt-in cadence, notifications, installed workflow, GTK onboarding and range navigation.
- The final expanded UI passed another 30 window cycles with fatal GLib criticals enabled. Earlier runs and unresolved uncertainty are in [GTK stability](gtk-stability.md). Reviewed the seven demo views under both forced Libadwaita themes, including the 28-day calendar. Fixed a low-contrast selected-day style found during review.
- [Performance](benchmark.md) distinguishes the simulated year from the actual 240-second soak. [Native acceptance](fedora-acceptance.md) has no sign-off.

Reproduce with the development dependencies and commands in CONTRIBUTING.md. Use the native checklist before relying on desktop or provider integration.
