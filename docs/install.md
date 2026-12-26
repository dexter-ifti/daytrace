# Installation on Fedora Workstation

Use a normal user account. Target GNOME Shell 49–51 on Wayland, awaiting native acceptance. Check `gnome-shell --version` and `echo "$XDG_SESSION_TYPE"`. Do not override the extension version check. The desktop requires GTK4, Libadwaita 1.4+, PyGObject with Cairo and systemd. The daemon and CLI need Python 3.12+ on Linux. If missing, have the distribution packages installed with `dnf install python3 python3-gobject python3-cairo gtk4 libadwaita`.

## Local install

From the checkout run the following as your user. Keep the matching source for removal. Use the standard ~/.local user prefix and default data search path.

```
python3 scripts/install.py
export PATH="$HOME/.local/bin:$PATH"
systemctl --user daemon-reload
daytrace --version
daytrace doctor
daytrace service start
daytrace ui
```

For a server use `python3 scripts/install.py --headless` and skip the desktop steps. The Python wheel installs client code only, without system integration. Use the installer or RPM for the desktop.

## RPM alternative

Build from the checkout with git, rpm-build, tar, gzip and Python installed. Run `bash scripts/rpm.sh` then install the noarch file via Fedora Software or `dnf install ./dist/daytrace-*.noarch.rpm` as a system administrator. Do not mix local and RPM installations. Reload the user manager, start the service and open the desktop as above. No script enables collection. Local builds are unsigned.

## Consent and activation

A fresh installation starts paused. The service remains independent of the UI. Enabling records application IDs and durations, idle intervals and explicitly wrapped agent session metadata. Titles default off. Review [privacy](privacy.md), set exclusions and configure retention first. An existing database keeps earlier consent. Log out and back in so Shell discovers the extension. When ready run the following.

```
gnome-extensions enable daytrace@daytrace.local
daytrace resume
daytrace doctor
```

Check that collector becomes connected within 15 seconds. Enable automatic service startup separately through Settings or `systemctl --user enable daytrace.service`. Opening the application alone never enables collection.

## Removal and upgrades

Optionally erase history in Settings first. Close the UI. For desktop installs disable the extension. Stop the service before removing or upgrading files.

```
gnome-extensions disable daytrace@daytrace.local
systemctl --user disable --now daytrace.service
python3 scripts/install.py --uninstall
systemctl --user daemon-reload
```

For headless installations skip the first command and use the same --headless option on removal. For RPM installations replace the Python removal step with `dnf remove daytrace`. Log out and back in. Uninstallation preserves data. For a local upgrade uninstall from the original checkout before installing a newer version. A different file at a target path stops installation or removal to protect local changes.
