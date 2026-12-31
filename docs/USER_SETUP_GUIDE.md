# Set up DayTrace on Linux

Use your regular login. Only package installation and removal need administrator privileges. This candidate targets Fedora Workstation 44/45, Ubuntu 26.04, Debian 13, RHEL 10 and its rebuilds, openSUSE and Arch on GNOME Wayland. RC2 recorded several days of activity on a real GNOME Wayland desktop. No distribution has finished the full desktop checklist yet. [Compatibility and evidence](https://github.com/dexter-ifti/daytrace/blob/main/docs/compatibility.md)

```sh
cat /etc/os-release
gnome-shell --version
echo "$XDG_SESSION_TYPE"
python3 --version
```

Look for Shell 48, 49, 50 or 51, wayland and Python 3.12 or newer. Stock Ubuntu 24.04 has Shell 46. It cannot use this collector. Do not override version checks. Existing users should read Updates below first.

## Download and verify

Open [RC5 assets](https://github.com/dexter-ifti/daytrace/releases/tag/v0.2.0-rc.5). In a new folder save SHA256SUMS and one of the following files. Use the named archive for a local install. GitHub's automatic source links and the Python wheel are different files.

- Fedora — daytrace-0.2.0-0.5.rc5.fc44.noarch.rpm
- Ubuntu and Debian 13 — daytrace_0.2.0rc5-1_all.deb
- RHEL 10 family — daytrace-0.2.0-0.5.rc5.el10.noarch.rpm
- openSUSE — daytrace-0.2.0-0.5.rc5.suse.noarch.rpm
- Arch — daytrace-0.2.0rc5-1-any.pkg.tar.zst
- Local — daytrace-0.2.0rc5.tar.gz

Open a terminal in that folder. This checks downloaded files for corruption. Packages are unsigned and the checksum list comes from the same release.

```sh
sha256sum --ignore-missing -c SHA256SUMS
```

Require OK for each file you chose. Stop if a filename is missing or fails. Download it again from the release. Choose just one method below.

### Fedora

```sh
sudo dnf install ./daytrace-0.2.0-0.5.rc5.fc44.noarch.rpm
```

### Ubuntu

```sh
sudo apt install ./daytrace_0.2.0rc5-1_all.deb
```

Debian 13 uses the same package and command.

### RHEL 10 family

For RHEL 10, AlmaLinux, Rocky and CentOS Stream.

```sh
sudo dnf install ./daytrace-0.2.0-0.5.rc5.el10.noarch.rpm
```

### openSUSE

For Tumbleweed and Leap 16. The flag is needed because packages are unsigned, so verify the checksum first.

```sh
sudo zypper install --allow-unsigned-rpm ./daytrace-0.2.0-0.5.rc5.suse.noarch.rpm
```

### Arch

```sh
sudo pacman -U ./daytrace-0.2.0rc5-1-any.pkg.tar.zst
```

### Local archive

Install dependencies with `sudo dnf install python3 python3-gobject python3-cairo gtk4 libadwaita gobject-introspection` on Fedora or `sudo apt install python3 python3-gi-cairo gir1.2-adw-1 gir1.2-gtk-4.0` on Ubuntu. Keep the extracted directory for removal.

```sh
tar xf daytrace-0.2.0rc5.tar.gz
cd daytrace-0.2.0rc5
/usr/bin/python3 scripts/install.py --check && /usr/bin/python3 scripts/install.py
export PATH="$HOME/.local/bin:$PATH"
```

Use the default local desktop search path. Repeat the PATH export in new terminals if needed. For a remote command-only host add --headless to both installer invocations and skip GNOME steps.

## Start the service and open the app

Save work, log out and back in for Shell discovery. In your user session run

```sh
systemctl --user daemon-reload
daytrace service start
daytrace --version
daytrace doctor
```

Check for 0.2.0rc5, running and database ok. Search Activities for DayTrace or run `daytrace ui`. Closing the window leaves the service running. The service runs until you log out. The next step makes it start at login. Fresh profiles start paused. Prior consent persists.

## Configure before recording

![Settings with synthetic data](https://raw.githubusercontent.com/dexter-ifti/daytrace/main/docs/screenshots/settings.png)

In Settings review desktop and agent sources. Leave titles off to avoid storing document names. Set the idle threshold in seconds (default 300). Review retention before reducing it. The default is 90 days and zero keeps all. In Applications use New rule to exclude an ID or set a future category. Edit an existing interval in Timeline for a historical correction.

All three desktop methods install the extension. Only a separate service setup needs the optional ZIP. See [extension lifecycle](https://github.com/dexter-ifti/daytrace/blob/main/docs/extension.md). To allow Shell to contact DayTrace run

```sh
gnome-extensions enable daytrace@daytrace.xyz
gnome-extensions info daytrace@daytrace.xyz
```

When ready to store app identifiers, durations, idle intervals and opted-in session metadata, press Enable in DayTrace or run `daytrace resume`. Then run `systemctl --user enable daytrace.service` so it starts at login. From RC6 the Enable dialog offers this. Without login start, recording stops when you log out or restart. Settings can change it later. Switch between two non-excluded applications, leave each open for 15 seconds, then run `daytrace doctor`. Expect collector connected. Open Timeline and press Ctrl+R. A heartbeat can arrive while paused. Verify actual intervals. Run `daytrace pause` to stop recording.

![Timeline example with synthetic data](https://raw.githubusercontent.com/dexter-ifti/daytrace/main/docs/screenshots/timeline-dark.png)

## Optional coding sessions

Enable agent collection and resume first. Test without a provider using `daytrace run --agent example -- sleep 15`. Check AI Agents. To measure an installed provider, set up its hooks below, or launch it through its wrapper.

```sh
daytrace run --agent claude -- claude
daytrace run --agent codex -- codex
```

Process lifetime includes waits. No transcripts, prompts or command output are inspected. Pausing or restarting can interrupt measurement while the child continues. With hooks, sessions are recorded without the wrapper. First close agents, privately back up ~/.claude/settings.json or ~/.codex/hooks.json if present, then choose only the corresponding setup command. Review provider trust prompts before approving.

```sh
daytrace integrations setup claude
daytrace integrations setup codex
daytrace integrations doctor
```

Keep the last output private. Configuration alone cannot verify delivery. Start a fresh agent session.

## Optional remote import

Use a trusted machine with DayTrace installed, service running and an existing OpenSSH alias named workbox. Verify its host key independently and configure key authentication. On the source move aside any older export, then run

```sh
daytrace sessions export "$HOME/daytrace-sessions.json"
```

On the destination register once, then pull the staged summary file over SFTP.

```sh
daytrace devices add workbox --ssh-host workbox
daytrace sync workbox
daytrace devices list
```

Verify the source identity independently. Refresh the source export before another sync. Remove the staged private file after testing. This experimental workflow has no automatic schedule. [Transfer details](https://github.com/dexter-ifti/daytrace/blob/main/docs/agents.md)

## Updates

Pause and exit the app. Disable the extension and stop the service as below. Privately copy the entire stopped data directory including SQLite sidecars before migration. With a local install the same directory can contain program files. Keep the backup outside the installation. Verify the new package and repeat the install command with its new filename. For a manifest-based local installation run `/usr/bin/python3 scripts/install.py --upgrade` inside the new extracted folder. For 0.1 remove using the old installer first. Preserve the same headless option if used. Repeat login and startup. Never downgrade a migrated database. RC5 changed the extension UUID. Coming from RC4 or older, log in again and run `gnome-extensions enable daytrace@daytrace.xyz`. If you installed the extension ZIP separately, first remove it with `gnome-extensions uninstall daytrace@daytrace.local`. To disable the older extension use its old UUID.

## Removal and data deletion

Pause first. To permanently clear activity and settings use Erase all in Settings while the service still runs. Skip erasure to keep data. Remove only hooks you configured.

```sh
daytrace pause
daytrace integrations remove claude
daytrace integrations remove codex
```

Close the app. Skip the extension command on headless hosts.

```sh
gnome-extensions disable daytrace@daytrace.xyz
systemctl --user disable --now daytrace.service
```

Choose one removal command.

- Fedora — `sudo dnf remove daytrace`
- Ubuntu — `sudo apt remove daytrace`
- Local — `/usr/bin/python3 scripts/install.py --uninstall` from the matching extracted folder

Run `systemctl --user daemon-reload` and log in again. For a separately installed ZIP use `gnome-extensions uninstall daytrace@daytrace.xyz`. Removal keeps the unencrypted database in `$XDG_DATA_HOME/daytrace` (normally ~/.local/share/daytrace). Erase all leaves snapshots, exports and remote copies. Delete these separately using Files after confirming their location. Erasure cannot guarantee forensic removal.

## If something fails

- Missing command — check local PATH and `command -v daytrace`. Avoid mixing package and local installs.
- Missing service — reload the user manager and start again without sudo. Check `systemctl --user status daytrace.service` privately.
- Missing extension — check Shell version, log in again and check Extensions. Remove stale standalone copies shadowing the package.
- Empty timeline — check consent, desktop switch, exclusions, date and collector. Missing time stays unknown.
- Database failure — stop the service and preserve the directory before seeking recovery help.

Create a new file with `daytrace doctor --export diagnostics.json`. Review it before [reporting an issue](https://github.com/dexter-ifti/daytrace/issues/new/choose). Never attach history, provider logs or credentials.
