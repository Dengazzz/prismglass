#!/usr/bin/env bash
# PrismGlass installer — a glass ("liquid glass") theme for KDE Plasma 6.
# Installs into your home folder only (no root needed):
#   ~/.local/share/prismglass        the theme generator and settings app
#   ~/.local/share/...               the generated Plasma/Kvantum/Aurorae themes
# Usage: ./install.sh [--no-kcm] [--dark|--light]
set -e
SRC="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
DEST="$HOME/.local/share/prismglass"
KCM=1
MODE=""
for a in "$@"; do
  case "$a" in
    --no-kcm) KCM=0 ;;
    --dark) MODE=dark ;;
    --light) MODE=light ;;
    -h|--help) sed -n 2,7p "$0"; exit 0 ;;
    *) echo "Unknown option: $a" >&2; exit 2 ;;
  esac
done

say()  { printf '\033[1m==>\033[0m %s\n' "$*"; }
warn() { printf '\033[33m  !\033[0m %s\n' "$*"; }

# --- checks -----------------------------------------------------------------
[ "$XDG_SESSION_DESKTOP" = "KDE" ] || [ "$XDG_CURRENT_DESKTOP" = "KDE" ] \
  || warn "This does not look like a KDE Plasma session; continuing anyway."

missing=0
need() { command -v "$1" >/dev/null 2>&1 || { warn "missing command: $1 ($2)"; missing=1; }; }
need python3 "python"
need kwriteconfig6 "kconfig"
need kreadconfig6 "kconfig"
need qdbus6 "qt6-tools"
need plasma-apply-lookandfeel "plasma-workspace"
python3 -I -c "import PyQt6.QtWidgets" 2>/dev/null || { warn "missing Python module PyQt6 (python-pyqt6)"; missing=1; }
[ -d /usr/share/Kvantum/KvMojave ] || { warn "missing Kvantum with the KvMojave theme (kvantum)"; missing=1; }
if [ "$missing" = 1 ]; then
  echo
  echo "Install the missing packages first. On Arch / CachyOS / Manjaro:"
  echo "  sudo pacman -S --needed python-pyqt6 kvantum qt6-tools"
  echo "On Fedora:  sudo dnf install python3-pyqt6 kvantum qt6-qttools"
  echo "On openSUSE: sudo zypper install python3-PyQt6 kvantum-qt6 qt6-tools-qdbus"
  exit 1
fi

effect_present() {
  for d in /usr/lib/qt6/plugins/kwin/effects/plugins /usr/lib64/qt6/plugins/kwin/effects/plugins \
           /usr/lib/x86_64-linux-gnu/qt6/plugins/kwin/effects/plugins; do
    [ -f "$d/$1.so" ] && return 0
  done
  return 1
}
effect_present better_blur_dx || warn "Better Blur DX is not installed — no blur behind the glass.
     Arch (AUR): kwin-effects-better-blur-dx   •   https://github.com/xarblu/kwin-effects-better-blur-dx"
effect_present kwin4_effect_shapecorners || warn "KDE Rounded Corners is not installed — square window corners.
     Arch (AUR): kwin-effect-rounded-corners-git   •   https://github.com/matinlotfali/KDE-Rounded-Corners"
[ -d "$HOME/.local/share/icons/Mkos-Big-Sur" ] || [ -d /usr/share/icons/Mkos-Big-Sur ] \
  || warn "Optional: the Mkos-Big-Sur icon theme (KDE Store) is not installed; Breeze icons are used instead."

# --- copy -------------------------------------------------------------------
say "Copying PrismGlass to $DEST"
mkdir -p "$DEST"
cp -r "$SRC/gen.py" "$SRC/icons_glass.py" "$SRC/prismglass_i18n.py" "$SRC/prismglass_restart.py" "$SRC/prismglass-settings.py" \
      "$SRC/prismglass-apply.sh" "$SRC/apply-effects.sh" "$SRC/prismglass-panel.sh" \
      "$SRC/prismglass-login.sh" "$SRC/uninstall.sh" "$SRC/kwin-effect" "$SRC/kcm" "$DEST/"
chmod +x "$DEST"/*.sh "$DEST/kcm/install.sh"

# --- launcher and autostart ---------------------------------------------------
say "Adding the PrismGlass Settings launcher"
mkdir -p "$HOME/.local/share/applications" "$HOME/.config/autostart"
cat > "$HOME/.local/share/applications/prismglass-settings.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=PrismGlass Settings
Name[ru]=Настройки PrismGlass
GenericName=Glass, windows, color and mode of the theme
GenericName[ru]=Стекло, окна, цвет и режим темы
Comment=Glass transparency, window buttons, corners, shadows, depth, accent color, light or dark mode
Comment[ru]=Прозрачность стекла, кнопки окна, углы, тени, глубина, акцентный цвет, светлая или тёмная тема
Exec=/usr/bin/env python3 -I $DEST/prismglass-settings.py
Icon=preferences-desktop-theme
Categories=Settings;DesktopSettings;Qt;KDE;
Keywords=glass;blur;transparency;theme;liquid glass;стекло;прозрачность;матовость;размытие;
StartupWMClass=prismglass-settings
EOF
cat > "$HOME/.config/autostart/prismglass-login.desktop" <<EOF
[Desktop Entry]
Type=Application
Name=PrismGlass: smooth window shadows
Name[ru]=PrismGlass: плавные тени окон
Exec=/bin/bash $DEST/prismglass-login.sh
X-KDE-autostart-phase=2
NoDisplay=true
EOF

# --- first settings -------------------------------------------------------------
RC="$HOME/.config/prismglassrc"
if [ -z "$(kreadconfig6 --file prismglassrc --group Color --key Mode)" ]; then
  if [ -z "$MODE" ]; then
    case "$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)" in
      *[Dd]ark*) MODE=dark ;; *) MODE=light ;;
    esac
  fi
  kwriteconfig6 --file prismglassrc --group Color --key Mode "$MODE"
elif [ -n "$MODE" ]; then
  kwriteconfig6 --file prismglassrc --group Color --key Mode "$MODE"
fi
[ -f "$RC" ] || touch "$RC"

# --- System Settings page (optional, needs a compiler) -------------------------
if [ "$KCM" = 1 ]; then
  if command -v cmake >/dev/null && command -v ninja >/dev/null && command -v g++ >/dev/null; then
    say "Building the System Settings page"
    if (cd "$DEST/kcm" && ./install.sh); then :; else
      warn "Could not build the System Settings page (needs extra-cmake-modules, kcmutils and Python headers)."
      warn "The standalone PrismGlass Settings app works anyway."
    fi
  else
    warn "cmake/ninja/g++ not found: skipping the System Settings page (the standalone app works)."
  fi
fi

# --- apply ----------------------------------------------------------------------
say "Generating and applying the theme (the panel restarts for a moment)"
bash "$DEST/prismglass-apply.sh" full

echo
say "PrismGlass is installed."
echo "    Open \"PrismGlass Settings\" from the app launcher to tune it."
echo "    Log out and back in once so window shadows animate smoothly."
echo "    To remove: $DEST/uninstall.sh"
