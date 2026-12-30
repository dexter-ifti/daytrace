# Desktop collection on GNOME Wayland

Check [compatibility](compatibility.md). Install the matching DayTrace service first. RPM, DEB and the normal local installer already include the extension, inactive on fresh profiles. They copy files without changing GNOME preferences. Skip the ZIP for these installations. A user copy shadows a system copy.

For a separate user installation with a local headless service, verify the ZIP against SHA256SUMS. The panel launcher also needs the desktop application.

```sh
gnome-shell --version
gnome-extensions install ./daytrace-0.2.0rc5.shell-extension.zip
```

Save work, log out and back in after installing or replacing files so Shell discovers them. On Wayland use a new login, never a Shell restart or version override. Start the service and enable only when ready. An existing profile may already have consent.

```sh
daytrace service start
gnome-extensions enable daytrace@daytrace.xyz
gnome-extensions info daytrace@daytrace.xyz
daytrace doctor
```

Versions through 0.2.0rc4 used the UUID daytrace@daytrace.local. Coming from RC4 or older, log in again and run `gnome-extensions enable daytrace@daytrace.xyz`. If you installed the extension ZIP separately, first remove it with `gnome-extensions uninstall daytrace@daytrace.local`.

Alternatively toggle DayTrace in Extensions. Review exclusions, title permission and idle threshold in DayTrace Settings. Resume explicitly. Switch apps and wait 15 seconds. The extension retries on a ten-second timer. A recent collector heartbeat alone does not prove history was recorded. Check Timeline. A disconnected service leaves unknown time.

Pause before maintenance. Disable disconnects watches, signals and timers. For a separately installed ZIP only, remove the user copy with the second command. For an update reinstall the verified ZIP after removal, then log in again. Remove bundled files through their installer.

```sh
gnome-extensions disable daytrace@daytrace.xyz
gnome-extensions uninstall daytrace@daytrace.xyz
```
