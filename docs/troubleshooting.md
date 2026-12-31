# Troubleshooting

## Service unavailable

Run `daytrace doctor`, `systemctl --user status daytrace.service` and `journalctl --user -u daytrace.service -b`. After installation use `systemctl --user daemon-reload` then `daytrace service start`. Use your login session. Avoid sudo. Ensure the daytrace subdirectories under the data and runtime roots belong to you and have mode 0700. A second writer refuses to start. Database health is checked by the running service. For corruption stop it and preserve a private copy of the data directory including WAL files before attempting recovery from a known good backup.

## Recording stopped after a restart

The service was not set to start at login. Turn on Start service on login in Settings or run `systemctl --user enable daytrace.service`, then `daytrace service start`. Time while it was off stays without data.

## Missing observations

Check `gnome-shell --version`, `echo "$XDG_SESSION_TYPE"` and `gnome-extensions info daytrace@daytrace.xyz`. Log out and back in after installing. Check user extensions are allowed. Enable the extension, verify consent and the Desktop collection switch, then refresh after 15 seconds. Only the GNOME collector provides desktop data. Lock and exclusions have their own states. Confirmed sleep is shown as suspended. Power off, lost contact and missing app IDs leave time with no data. With an idle inhibitor, time without input is shown as kept awake. If GNOME locks the screen before the DayTrace idle threshold, time away is recorded as locked. Set a threshold shorter than the GNOME screen blank delay to see it as idle first. There is no X11 polling fallback.

## Agent shows unknown or interrupted

Run `daytrace integrations doctor`. Outdated or absent hooks record nothing outside the wrapper, so run setup again. Check the service and agent permission, and that daytrace is on the PATH of the application that starts the agent. Wait time requires explicit markers. Pausing, losing the wrapper or restarting the service can interrupt a measurement while the process continues. Agents are followed only after one of their hooks reports in. There is no scan for processes and no transcript replay.

## Missing UI or export

Use the distribution Python with GTK4, python3-gobject, python3-cairo, libadwaita and, on Fedora without GNOME, gobject-introspection. A headless host can run the service and CLI. The preview is explicitly separate. Use a new writable absolute filename for exports and ISO dates, for example 2026-02-18. Shorten the range for very large histories. Login management needs the systemd user manager. Avoid attaching databases, private titles or agent transcripts to bug reports.
