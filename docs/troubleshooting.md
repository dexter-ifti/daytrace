# Troubleshooting

## Service unavailable

Run `daytrace doctor`, `systemctl --user status daytrace.service` and `journalctl --user -u daytrace.service -b`. After installation use `systemctl --user daemon-reload` then `daytrace service start`. Use your login session. Avoid sudo. Ensure the daytrace subdirectories under the data and runtime roots belong to you and have mode 0700. A second writer refuses to start. Database health is checked by the running service. For corruption stop it and preserve a private copy of the data directory including WAL files before attempting recovery from a known good backup.

## Missing observations

Check `gnome-shell --version`, `echo "$XDG_SESSION_TYPE"` and `gnome-extensions info daytrace@daytrace.local`. Log out and back in after installing. Check user extensions are allowed. Enable the extension, verify consent and the Desktop collection switch, then refresh after 15 seconds. Only the GNOME collector provides desktop data. Lock and exclusions have their own states. Suspend, lost contact and missing app IDs leave unknown time. Idle inhibitors and desktop mapping can affect results. There is no X11 polling fallback.

## Agent shows unknown or interrupted

Wrap the command from the start and check the service and agent permission first. Wait time requires explicit markers. Pausing, losing the wrapper or restarting the service can interrupt a measurement while the process continues. No process discovery or transcript replay occurs.

## Missing UI or export

Use the distribution Python with GTK4, python3-gobject, python3-cairo and libadwaita. A headless host can run the service and CLI. The preview is explicitly separate. Use a new writable absolute filename for exports and ISO dates, for example 2026-02-18. Shorten the range for very large histories. Login management needs the systemd user manager. Avoid attaching databases, private titles or agent transcripts to bug reports.
