# RC2 installation evidence

Ubuntu 24.04 arm64, separate system libraries, Xvfb and session bus. Run `PYTHONPATH=src python3 scripts/upgrade-test.py` from a full checkout with the historical tag. The script installs the original snapshots in fresh homes with separate runtime and data roots. Only the respective daemon writes the synthetic records.

| Check | Result |
|---|---|
| 0.1 RC1 tag → current local install | Passed original removal, migration, paused consent and retained interval |
| bffa3e0 RC1 → current local install | Passed manifest upgrade, quick check and retained interval |
| Both histories after removal and reinstall | Passed daemon startup, pause and retained history |
| GTK launch, synthetic switching, GJS lifecycle | Passed Xvfb and injected doubles |
| Package-manager install, removal and reinstall | Passed Fedora 44 and Ubuntu 26.04 x86_64 containers with default pause and daemon health checks |
| Native systemd login, restart and Shell discovery | Pending |
| Native package upgrades from prior RPM | Pending, previous binaries lack verified build provenance |

On each target test a fresh account and a separately backed-up old profile. Confirm no new history before consent. Restart with `systemctl --user restart daytrace.service`. Confirm paused state or prior consent as appropriate, extension reconnect, no fabricated interval across the outage and unchanged earlier dates. Check panel enable/disable, launcher icons, lock, idle, suspend, optional hooks and removal. Record exact distro, architecture and Shell version separately. See [desktop gates](fedora-acceptance.md).
