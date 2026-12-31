# Install RC5

Use one method only. From [Releases](https://github.com/dexter-ifti/daytrace/releases/tag/v0.2.0-rc.5) save your package and SHA256SUMS together in a new directory. Run commands there. Confirm [compatibility](compatibility.md) with `gnome-shell --version` (48–51) and `echo "$XDG_SESSION_TYPE"` (wayland). Check for exactly one OK per downloaded artifact.

```sh
sha256sum --ignore-missing -c SHA256SUMS
```

Fedora 44 target, unsigned local package

```sh
sudo dnf install ./daytrace-0.2.0-0.5.rc5.fc44.noarch.rpm
```

Ubuntu 26.04 target

```sh
sudo apt install ./daytrace_0.2.0rc5-1_all.deb
```

Debian 13 uses the same DEB. Other targets

- RHEL 10, AlmaLinux, Rocky or CentOS Stream `sudo dnf install ./daytrace-0.2.0-0.5.rc5.el10.noarch.rpm`
- openSUSE Tumbleweed or Leap 16 `sudo zypper install --allow-unsigned-rpm ./daytrace-0.2.0-0.5.rc5.suse.noarch.rpm`
- Arch `sudo pacman -U ./daytrace-0.2.0rc5-1-any.pkg.tar.zst`

For local installation use the Python source distribution. Install prerequisites on Fedora with `sudo dnf install python3 python3-gobject python3-cairo gtk4 libadwaita gobject-introspection` or Ubuntu with `sudo apt install python3 python3-gi-cairo gir1.2-adw-1 gir1.2-gtk-4.0`. Use the default desktop data search path.

```sh
tar xf daytrace-0.2.0rc5.tar.gz
cd daytrace-0.2.0rc5
/usr/bin/python3 scripts/install.py --check && /usr/bin/python3 scripts/install.py
export PATH="$HOME/.local/bin:$PATH"
```

Keep the extracted directory. For a server add --headless to both commands and removal. The wheel alone lacks desktop integration.

Save work and log out and back in for [extension discovery](extension.md). For local installs repeat the PATH export after login.

```sh
systemctl --user daemon-reload
daytrace --version
daytrace service start
daytrace doctor
daytrace ui
```

Alternatively open DayTrace in Activities. Check service running and database ok. A fresh profile stays paused. Existing consent persists. Review privacy before enabling the extension and resuming. Run `systemctl --user enable daytrace.service` or, from RC6, tick the login option when you enable tracking. Otherwise recording stops when you log out or restart. If dependencies fail use the distribution packages above. For file conflicts use the matching installer to remove the old version. Never overwrite edited files.

## Build packages

With Docker or Podman, build every package from a Git checkout. Each one is installed, smoke tested, driven in a real headless GNOME Shell and removed in a disposable container. Results land in dist. Nothing is installed on the host.

```sh
make packages
bash scripts/packages.sh arch
```

The second form builds selected targets from fedora, el, opensuse, deb and arch. The official Arch image is x86_64 only, so set ARCH_IMAGE elsewhere. The packages contain no compiled code and one build serves every architecture. On Arch itself `bash scripts/arch.sh` builds without a container.

## Maintenance

Pause, remove any hooks you installed, exit DayTrace, disable the extension and stop the service.

```sh
daytrace pause
gnome-extensions disable daytrace@daytrace.xyz
systemctl --user disable --now daytrace.service
```

Before upgrading privately copy the stopped data directory including sidecars. Repeat the package install with the newer file. For local manifest installs use `/usr/bin/python3 scripts/install.py --upgrade` from the new tree in the same mode. Remove pre-manifest 0.1 with its original installer first. Never open migrated data with an older version. RC5 changed the extension UUID. Coming from RC4 or older, log in again and run `gnome-extensions enable daytrace@daytrace.xyz`. If you installed the extension ZIP separately, first remove it with `gnome-extensions uninstall daytrace@daytrace.local`.

For removal choose only your method. Run the local command from the matching source folder.

- Fedora `sudo dnf remove daytrace`
- Ubuntu or Debian `sudo apt remove daytrace`
- openSUSE `sudo zypper remove daytrace`
- Arch `sudo pacman -R daytrace`
- Local `/usr/bin/python3 scripts/install.py --uninstall`

Run `systemctl --user daemon-reload` and log in again. Removal retains history. For permanent deletion use Settings → Erase all before removal and delete private backups and exports separately. See [privacy](privacy.md).
