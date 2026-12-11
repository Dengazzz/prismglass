#!/bin/bash
# Build and install the PrismGlass page in System Settings.
# Rebuild after a Python (3.x version change) or Plasma update.
set -e
cd "$(dirname "$(readlink -f "$0")")"
cmake -S . -B build -G Ninja -DCMAKE_BUILD_TYPE=Release >/dev/null
cmake --build build >/dev/null
D="$HOME/.local/lib/qt6/plugins/plasma/kcms/systemsettings"
mkdir -p "$D" && cp build/kcm_prismglass.so "$D/"
# plugin path — for the whole session (after re-login) and for the current one
P="$HOME/.local/lib/qt6/plugins"
mkdir -p "$HOME/.config/plasma-workspace/env"
printf 'export QT_PLUGIN_PATH="%s${QT_PLUGIN_PATH:+:$QT_PLUGIN_PATH}"\n' "$P" \
  > "$HOME/.config/plasma-workspace/env/prismglass-kcm.sh"
systemctl --user set-environment QT_PLUGIN_PATH="$P"
dbus-update-activation-environment --systemd QT_PLUGIN_PATH="$P" 2>/dev/null || true
# the old "external module" shortcut is no longer needed — the page is native now
E="$HOME/.local/share/plasma/systemsettings/externalmodules/prismglass-settings.desktop"
[ -f "$E" ] && mv "$E" "$E.bak"
echo "PrismGlass: System Settings page installed"
