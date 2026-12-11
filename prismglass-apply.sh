#!/usr/bin/env bash
# PrismGlass: apply the settings from ~/.config/prismglassrc
#   prismglass-apply.sh quick  — KWin effects only (frost, grain,
#                                refraction, app window transparency)
#   prismglass-apply.sh deco   — window decoration only
#   prismglass-apply.sh full   — plus a theme rebuild (panel, menus,
#                                title bars, Kvantum) and a panel restart
set -e
DIR="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
MODE="${1:-full}"

bash "$DIR/apply-effects.sh"
[ "$MODE" = "panel" ] && { bash "$DIR/prismglass-panel.sh"; exit 0; }
[ "$MODE" = "quick" ] && exit 0
if [ "$MODE" = "deco" ]; then
  # window decoration only (shadow, buttons, title): no panel restart
  python3 -I "$DIR/gen.py" >/dev/null
  cur=$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme)
  case "$cur" in
    *PrismGlass-Dark)  other=__aurorae__svg__PrismGlass-Light ;;
    *PrismGlass-Light) other=__aurorae__svg__PrismGlass-Dark ;;
    *) other="" ;;
  esac
  if [ -n "$other" ]; then
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme "$other"
    qdbus6 org.kde.KWin /KWin reconfigure >/dev/null; sleep 1
    kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme "$cur"
    qdbus6 org.kde.KWin /KWin reconfigure >/dev/null
  fi
  echo "PrismGlass: window decoration updated"; exit 0
fi

python3 -I "$DIR/gen.py"

# --- theme mode: light / dark / auto ([Color] Mode) ---
MODE_T=$(kreadconfig6 --file prismglassrc --group Color --key Mode --default keep)
CUR_LNF=$(kreadconfig6 --file kdeglobals --group KDE --key LookAndFeelPackage)
case "$MODE_T" in
  dark|light)
    kwriteconfig6 --file kdeglobals --group KDE --key AutomaticLookAndFeel --type bool false
    [ "$CUR_LNF" = "org.prismglass.$MODE_T" ] || plasma-apply-lookandfeel -a "org.prismglass.$MODE_T" >/dev/null ;;
  auto)
    kwriteconfig6 --file kdeglobals --group KDE --key DefaultDarkLookAndFeel org.prismglass.dark
    kwriteconfig6 --file kdeglobals --group KDE --key DefaultLightLookAndFeel org.prismglass.light
    kwriteconfig6 --file kdeglobals --group KDE --key AutomaticLookAndFeel --type bool true ;;
esac

# --- reload the color scheme (accent color): Plasma does not re-apply
# the same scheme, so switch to the sibling scheme and back
CS=$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)
case "$CS" in
  PrismGlassDark)  plasma-apply-colorscheme PrismGlassLight >/dev/null; plasma-apply-colorscheme PrismGlassDark >/dev/null ;;
  PrismGlassLight) plasma-apply-colorscheme PrismGlassDark >/dev/null; plasma-apply-colorscheme PrismGlassLight >/dev/null ;;
esac
# window buttons: plasma-apply-lookandfeel may have reset them to defaults
bash "$DIR/apply-effects.sh" >/dev/null

# reload the window decoration: KWin caches the SVG, so switch to
# the sibling variant and back
cur=$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme)
case "$cur" in
  *PrismGlass-Dark)  other=__aurorae__svg__PrismGlass-Light ;;
  *PrismGlass-Light) other=__aurorae__svg__PrismGlass-Dark ;;
  *) other="" ;;
esac
if [ -n "$other" ]; then
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme "$other"
  qdbus6 org.kde.KWin /KWin reconfigure >/dev/null; sleep 1
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme "$cur"
  qdbus6 org.kde.KWin /KWin reconfigure >/dev/null
fi

# panel and menus: drop the SVG cache and restart plasmashell
rm -rf "$HOME"/.cache/ksvg-elements* "$HOME"/.cache/plasma_theme_*
systemctl --user reset-failed plasma-plasmashell 2>/dev/null || true   # many Applies in a row must not hit the restart limit
systemctl --user restart plasma-plasmashell
sleep 6
bash "$DIR/prismglass-panel.sh" >/dev/null 2>&1 || true
echo "PrismGlass: theme rebuilt and applied"
