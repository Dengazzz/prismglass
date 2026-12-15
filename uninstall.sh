#!/usr/bin/env bash
# PrismGlass uninstaller: switches back to Breeze and removes what install.sh added.
# Your ~/.config/prismglassrc settings are kept (delete it by hand if you like).
set -e
say() { printf '\033[1m==>\033[0m %s\n' "$*"; }

say "Switching back to Breeze"
kwriteconfig6 --file kdeglobals --group KDE --key AutomaticLookAndFeel --type bool false
case "$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)" in
  *Dark*) plasma-apply-lookandfeel -a org.kde.breezedark.desktop >/dev/null 2>&1 || true ;;
  *)      plasma-apply-lookandfeel -a org.kde.breeze.desktop >/dev/null 2>&1 || true ;;
esac
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.breeze
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme Breeze

say "Turning off the PrismGlass effect and window rules"
qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.unloadEffect prismglass_depth >/dev/null 2>&1 || true
kwriteconfig6 --file kwinrc --group Plugins --key prismglass_depthEnabled false
kwriteconfig6 --file kwinrc --group Plugins --key blurEnabled true
kwriteconfig6 --file kwinrc --group Plugins --key better_blur_dxEnabled false
kwriteconfig6 --file kwinrc --group Plugins --key kwin4_effect_shapecornersEnabled false
for ID in a7e1c0de-9f15-4b6a-8c11-5a2b9e0c0001 a7e1c0de-9f15-4b6a-8c11-5a2b9e0c0002; do
  python3 -I - "$ID" <<'EOF'
import configparser, sys
from pathlib import Path
p = Path.home() / ".config/kwinrulesrc"
if p.exists():
    cp = configparser.ConfigParser(interpolation=None, strict=False)
    cp.optionxform = str
    cp.read(p)
    rid = sys.argv[1]
    if cp.has_section(rid):
        cp.remove_section(rid)
    if cp.has_section("General"):
        order = [x for x in cp.get("General", "Order", fallback="").split(",") if x and x != rid]
        cp.set("General", "Order", ",".join(order))
        cp.set("General", "count", str(len(order)))
    with open(p, "w") as f:
        cp.write(f, space_around_delimiters=False)
EOF
done
qdbus6 org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true

say "Removing the generated themes"
S="$HOME/.local/share"
rm -rf "$S"/plasma/desktoptheme/PrismGlass* "$S"/color-schemes/PrismGlass* \
       "$S"/aurorae/themes/PrismGlass* "$S"/plasma/look-and-feel/org.prismglass.* \
       "$S"/icons/PrismGlass-* "$S"/kwin/effects/prismglass_depth \
       "$HOME"/.config/Kvantum/PrismGlass* "$S"/konsole/PrismGlass*
KV="$HOME/.config/Kvantum/kvantum.kvconfig"
if [ -f "$KV.before-prismglass" ]; then
  mv "$KV.before-prismglass" "$KV"          # the Kvantum theme chosen before PrismGlass
elif grep -q '^theme=PrismGlass' "$KV" 2>/dev/null; then
  rm -f "$KV"
fi
for v in gtk-3.0 gtk-4.0; do
  d="$HOME/.config/$v"
  if [ -f "$d/gtk.css.before-prismglass" ]; then
    mv "$d/gtk.css.before-prismglass" "$d/gtk.css"
  elif grep -q PrismGlass "$d/gtk.css" 2>/dev/null; then
    rm -f "$d/gtk.css"
  fi
done

[ "$(kreadconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile)" = PrismGlass.profile ] \
  && kwriteconfig6 --file konsolerc --group 'Desktop Entry' --key DefaultProfile --delete
say "Removing the settings app, autostart and System Settings page"
rm -f "$HOME/.local/share/applications/prismglass-settings.desktop" \
      "$HOME/.config/autostart/prismglass-login.desktop" \
      "$HOME/.local/lib/qt6/plugins/plasma/kcms/systemsettings/kcm_prismglass.so" \
      "$HOME/.config/plasma-workspace/env/prismglass-kcm.sh"
rm -rf "$HOME/.local/share/prismglass"
rm -rf "$HOME"/.cache/ksvg-elements* "$HOME"/.cache/plasma_theme_*
systemctl --user restart plasma-plasmashell 2>/dev/null || true

say "PrismGlass is removed. Log out and back in to finish."
