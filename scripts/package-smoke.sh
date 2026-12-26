#!/bin/bash
# Run only inside a disposable package test container, after package installation.
set -euo pipefail
export HOME=$(mktemp -d)
export XDG_RUNTIME_DIR="$HOME/run" XDG_DATA_HOME="$HOME/data" XDG_CONFIG_HOME="$HOME/config"
mkdir -m700 "$XDG_RUNTIME_DIR"
test -f /usr/lib/systemd/user/daytrace.service
test -f /usr/share/gnome-shell/extensions/daytrace@daytrace.local/metadata.json
test -f /usr/share/icons/hicolor/scalable/apps/io.github.daytrace.DayTrace.svg
desktop-file-validate /usr/share/applications/io.github.daytrace.DayTrace.desktop
test ! -e "$XDG_DATA_HOME/daytrace/history.sqlite"
daytrace --version
daytrace-daemon &
pid=$!
trap 'kill "$pid" 2>/dev/null || true' EXIT
for _ in {1..100}; do
    if test -S "$XDG_RUNTIME_DIR/daytrace/service.sock"; then break; fi
    sleep .05
done
daytrace status | python3 -c 'import json,sys; assert json.load(sys.stdin)["settings"]["enabled"] is False'
daytrace doctor | python3 -c 'import json,sys; d=json.load(sys.stdin); assert d["gtk4_adwaita"] and d["database"]=="ok" and d["extension_installed"]'
kill "$pid"
wait "$pid"
trap - EXIT
