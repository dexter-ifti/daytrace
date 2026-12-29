#!/bin/bash
# Run drive.py as a new user with private buses and settings. Disposable containers only, as root,
# with the package, gnome-shell and dbus installed.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
# Shell allows locking only when logind has created this directory.
mkdir -p /run/systemd/seats
useradd -m tester
home=$(mktemp -d)
mkdir -p "$home"/{data,config} /tmp/.X11-unix
mkdir -m700 "$home/run"
chown -R tester "$home"
chmod 1777 /tmp/.X11-unix
cat >"$home/start" <<START
export HOME=$home XDG_RUNTIME_DIR=$home/run XDG_DATA_HOME=$home/data XDG_CONFIG_HOME=$home/config
export XDG_SESSION_TYPE=wayland XDG_CURRENT_DESKTOP=GNOME XDG_SESSION_ID=c1 GSETTINGS_BACKEND=keyfile
cd "$home"
gsettings set org.gnome.shell enabled-extensions "['daytrace@daytrace.local']"
gsettings set org.gnome.shell welcome-dialog-last-shown-version 99
DBUS_SYSTEM_BUS_ADDRESS=\$(dbus-daemon --session --fork --print-address)
export DBUS_SYSTEM_BUS_ADDRESS
timeout 400 dbus-run-session -- python3 "$here/drive.py" 2>"$home/errors" || { tail -20 "$home/errors"; exit 1; }
START
runuser -u tester -- bash "$home/start"
