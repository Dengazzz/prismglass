#!/usr/bin/env bash
# PrismGlass: KWin effect settings (Better Blur DX + rounded corners)
# and the transparency rule for KDE QML apps. Run: bash apply-effects.sh
set -e

w() { kwriteconfig6 --file kwinrc --group "$1" --key "$2" "$3"; }

# --- levels from ~/.config/prismglassrc (changed by PrismGlass Settings) ---
g() { kreadconfig6 --file prismglassrc --group Glass --key "$1" --default "$2"; }
T=$(g Transparency 50)      # 0..100: glass transparency (50 is the default)
T=$(g TransparencyWindows "$T")  # separate window transparency (if set)
F=$(g Frost 13)             # 1..15: frost (blur strength)
N=$(g Noise 9)              # 0..20: grain
RF=$(g Refraction 5)        # 0..30: edge refraction
AG=$(g AppGlass true)       # glass for Telegram/Discord/VS Code
# app window opacity from level T. KDE QML apps (System Settings…) cannot have a
# translucent background, only a translucent window (text fades too), so they get
# a light glass only: 0 → 96 %, 50 → 90 %, 100 → 84 %.
# Electron apps: at 50 it is 88/80.
QA=$((96 - T * 12 / 100)); QI=$((QA - 4))
EA=$((100 - T * 24 / 100)); EI=$((EA - 8))
[ "$AG" = "true" ] || { EA=100; EI=100; }
[ $QI -lt 30 ] && QI=30; [ $EI -lt 30 ] && EI=30

# --- windows: corners, shadow, buttons ([Windows]) ---
gw() { kreadconfig6 --file prismglassrc --group Windows --key "$1" --default "$2"; }
CR=$(gw Corners 12)         # 0..24: window corner radius
SH=$(gw Shadow 100)         # 0..150: shadow strength, %
SIDE=$(gw ButtonsSide left) # left — like macOS, right — like Windows
SMIN=$(gw ShowMinimize true); SMAX=$(gw ShowMaximize true)
BTN=""; [ "$SMIN" = "true" ] && BTN="${BTN}I"; [ "$SMAX" = "true" ] && BTN="${BTN}A"
if [ "$SIDE" = "right" ]; then BL=""; BR="${BTN}X"; else BL="X${BTN}"; BR=""; fi
# --notify: GTK settings (kde-gtk-config) and the portal learn about it at once
kwriteconfig6 --notify --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnLeft "$BL"
kwriteconfig6 --notify --file kwinrc --group org.kde.kdecoration2 --key ButtonsOnRight "$BR"
# the same for apps that draw their own buttons (Telegram, GTK/libadwaita, Electron)
gtk_btns() { local o="" c; for c in $(echo "$1" | grep -o .); do
  case "$c" in X) o="$o,close";; I) o="$o,minimize";; A) o="$o,maximize";; esac; done; echo "${o#,}"; }
GL="$(gtk_btns "$BL"):$(gtk_btns "$BR")"
for f in "$HOME/.config/gtk-3.0/settings.ini" "$HOME/.config/gtk-4.0/settings.ini"; do
  [ -f "$f" ] && kwriteconfig6 --file "$f" --group Settings --key gtk-decoration-layout "$GL"
done
gsettings set org.gnome.desktop.wm.preferences button-layout "$GL" 2>/dev/null || true
XS="$HOME/.config/xsettingsd/xsettingsd.conf"
if [ -f "$XS" ] && ! grep -qF "Gtk/DecorationLayout \"$GL\"" "$XS"; then
  if grep -q '^Gtk/DecorationLayout' "$XS"; then
    sed -i "s|^Gtk/DecorationLayout .*|Gtk/DecorationLayout \"$GL\"|" "$XS"
  else
    echo "Gtk/DecorationLayout \"$GL\"" >> "$XS"
  fi
  pkill -HUP -x xsettingsd 2>/dev/null || true
fi
# window decoration:
#   prismglass — our own, for the light/dark variant (shadow, buttons, title from settings);
#   breeze     — the KDE default: takes the theme colors and accent, we tune it;
#   own        — whatever is chosen in System Settings, the theme leaves it alone.
# If another decoration was chosen in System Settings, respect it (own).
K2() { kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key "$1"; }
W2() { kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key "$1" "$2"; }
DMODE=$(gw Decoration prismglass)
CURDEC="$(K2 library)|$(K2 theme)"
LAST=$(gw LastDecoration "")
if [ -n "$LAST" ] && [ "$CURDEC" != "$LAST" ]; then
  case "$CURDEC" in
    *PrismGlass*) ;;
    "org.kde.breeze|"*) DMODE=breeze ;;
    *) DMODE=own ;;
  esac
  kwriteconfig6 --file prismglassrc --group Windows --key Decoration "$DMODE"
fi
case "$DMODE" in
  prismglass)
    case "$(kreadconfig6 --file kdeglobals --group General --key ColorScheme)" in
      *Dark*) DEC=__aurorae__svg__PrismGlass-Dark ;; *) DEC=__aurorae__svg__PrismGlass-Light ;;
    esac
    # the QML Aurorae engine crossfades the frame and shadow when the active window
    # changes (the newer v2 engine switches them instantly)
    W2 library org.kde.kwin.aurorae; W2 theme "$DEC" ;;
  breeze)
    W2 library org.kde.breeze; W2 theme Breeze
    b() { kwriteconfig6 --file breezerc --group "$1" --key "$2" "$3"; }
    case "$(gw ButtonSize medium)" in small) BS=ButtonSmall ;; large) BS=ButtonLarge ;; xlarge) BS=ButtonVeryLarge ;; *) BS=ButtonDefault ;; esac
    case "$(gw TitleAlign Center)" in Left) TA=AlignLeft ;; Right) TA=AlignRight ;; *) TA=AlignCenterFullWidth ;; esac
    b Windeco ButtonSize "$BS"; b Windeco TitleAlignment "$TA"
    b Windeco DrawTitleBarSeparator false; b Windeco DrawBorderOnMaximizedWindows false
    b Common OutlineIntensity OutlineOff
    b Common ShadowSize ShadowLarge; b Common ShadowStrength $(( 160*SH/100 > 255 ? 255 : 160*SH/100 )) ;;
esac
kwriteconfig6 --file prismglassrc --group Windows --key LastDecoration "$(K2 library)|$(K2 theme)"

# --- Better Blur DX: "liquid glass" ---
B=Effect-better-blur-dx
w $B BlurStrength $F
w $B NoiseStrength $N
w $B Saturation 185           # saturation of the colors behind the glass
w $B Brightness 100
w $B Contrast 105
w $B CornerRadius $CR          # blur follows the window corner radius
w $B WindowClasses "$(printf 'systemsettings\norg.kde.discover\nplasma-systemmonitor\norg.kde.plasma-systemmonitor\nkinfocenter\norg.kde.kinfocenter\norg.telegram.desktop\nTelegramDesktop\ndiscord\nvesktop\ncode\nobsidian\noctopi-notifier')"
w $B BlurMatching true
w $B BlurNonMatching false
w $B BlurDecorations true      # glass title bars
w $B BlurMenus true
w $B BlurDocks true
w $B RefractionStrength $RF
w $B RefractionMode 0          # 0 — convex, 1 — concave (lens)
w $B RefractionEdgeSize 10
w $B RefractionNormalPow 4
w $B RefractionCornerRadius $CR
w $B RefractionRGBFringing 0   # no color fringing
w $B RefractionTextureRepeatMode 1

# --- Rounded corners + highlighted outline ---
R=Round-Corners
w $R Size $CR
w $R InactiveCornerRadius $CR
w $R UseSquircleShape false     # plain arc — matches the decoration shadow
w $R Squircleness 0.6
# soft shadow: large and light rather than dense and short
w $R UseNativeDecorationShadows true   # the PrismGlass decoration draws the shadow (along the rounded outline)
w $R ActiveShadowUseCustom true;  w $R InactiveShadowUseCustom true
w $R ActiveShadowUsePalette false; w $R InactiveShadowUsePalette false
w $R ShadowColor "0,0,0";         w $R InactiveShadowColor "0,0,0"
w $R ShadowSize $((60*SH/100));   w $R InactiveShadowSize $((38*SH/100))
w $R ActiveShadowAlpha $(( 80*SH/100 > 255 ? 255 : 80*SH/100 )); w $R InactiveShadowAlpha $((45*SH/100))
# window outline: none, subtle highlight, bright highlight
OL=$(gw Outline subtle)
case "$OL" in none) OA=0; OI=0 ;; bright) OA=70; OI=40 ;; *) OA=28; OI=14 ;; esac
w $R OutlineThickness 0;        w $R InactiveOutlineThickness 0
w $R ActiveOutlineAlpha 0;      w $R InactiveOutlineAlpha 0
T2=1; [ "$OA" = 0 ] && T2=0
w $R SecondOutlineThickness $T2;  w $R InactiveSecondOutlineThickness $T2
w $R ActiveSecondOutlineUseCustom true; w $R InactiveSecondOutlineUseCustom true
w $R ActiveSecondOutlineUsePalette false; w $R InactiveSecondOutlineUsePalette false
w $R SecondOutlineIsGradient true; w $R InactiveSecondOutlineIsGradient true
w $R SecondOutlineColor "255,255,255";  w $R SecondOutlineColor2 "255,255,255"
w $R InactiveSecondOutlineColor "255,255,255"; w $R InactiveSecondOutlineColor2 "255,255,255"
w $R SecondOutlineGradientAngle 90; w $R InactiveSecondOutlineGradientAngle 90
w $R ActiveSecondOutlineAlpha $OA;   w $R InactiveSecondOutlineAlpha $OI
w $R OuterOutlineThickness 0;   w $R InactiveOuterOutlineThickness 0

# --- no side and bottom borders (like macOS; edges can still be dragged)
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSize None
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSizeAuto false

# --- dim inactive windows (depth): 0 — off ---
DIM=$(gw DimInactive 0)
if [ "$DIM" -gt 0 ] 2>/dev/null; then
  kwriteconfig6 --file kwinrc --group Effect-diminactive --key Strength "$DIM"
  kwriteconfig6 --file kwinrc --group Effect-diminactive --key DimPanels false
  kwriteconfig6 --file kwinrc --group Effect-diminactive --key DimDesktop false
  kwriteconfig6 --file kwinrc --group Effect-diminactive --key DimByGroup true
  w Plugins diminactiveEnabled true
else
  w Plugins diminactiveEnabled false
fi

# --- inactive windows slightly smaller (own effect prismglass_depth) ---
SHR=$(gw InactiveShrink 2)
SRC="$(dirname "$(readlink -f "$0")")/kwin-effect/prismglass_depth"
DST="$HOME/.local/share/kwin/effects/prismglass_depth"
DEPTH_NEW=0
if [ -d "$SRC" ] && ! diff -rq "$SRC" "$DST" >/dev/null 2>&1; then
  mkdir -p "$DST" && cp -r "$SRC/." "$DST/" && DEPTH_NEW=1
fi
kwriteconfig6 --file kwinrc --group Effect-prismglass_depth --key ShrinkPx "$SHR"
# one duration for the shrink and the shadow change (Animation= in the decoration)
kwriteconfig6 --file kwinrc --group Effect-prismglass_depth --key Duration "$(gw DepthAnimation 250)"
kwriteconfig6 --file kwinrc --group Effect-prismglass_depth --key LayerStep "$(gw LayerStep 1)"
kwriteconfig6 --file kwinrc --group Effect-prismglass_depth --key Curve "$(gw DepthCurve linear)"
kwriteconfig6 --file kwinrc --group Effect-prismglass_depth --key MaxLayers "$(gw MaxLayers 5)"
if [ "$SHR" -gt 0 ] 2>/dev/null; then w Plugins prismglass_depthEnabled true; else w Plugins prismglass_depthEnabled false; fi

# --- enable the effects, disable the stock blur ---
w Plugins blurEnabled false
w Plugins better_blur_dxEnabled true
w Plugins kwin4_effect_shapecornersEnabled true

# --- glass for QML apps (System Settings etc.) ---
ID=a7e1c0de-9f15-4b6a-8c11-5a2b9e0c0001
r() { kwriteconfig6 --file kwinrulesrc --group $ID --key "$1" "$2"; }
r Description "PrismGlass: glass for KDE QML apps"
r wmclass '^(systemsettings|org\.kde\.discover|plasma-systemmonitor|org\.kde\.plasma-systemmonitor|kinfocenter|org\.kde\.kinfocenter)$'
r wmclassmatch 3
r wmclasscomplete false
r opacityactive $QA;   r opacityactiverule 2
r opacityinactive $QI; r opacityinactiverule 2
O=$(kreadconfig6 --file kwinrulesrc --group General --key Order)
case "$O" in *$ID*) ;; *) kwriteconfig6 --file kwinrulesrc --group General --key Order "${O:+$O,}$ID";; esac

# --- frosted glass for Electron/Chromium apps (they paint a solid background) ---
# Browsers are not included: they show video and games.
ID=a7e1c0de-9f15-4b6a-8c11-5a2b9e0c0002
r Description "PrismGlass: frosted glass for Telegram, Discord, VS Code"
# octopi-notifier: its System upgrade window is a terminal with a solid background
r wmclass '(?i)^(org\.telegram\.desktop|telegramdesktop|discord|vesktop|code|obsidian|octopi-notifier)$'
r wmclassmatch 3
r wmclasscomplete false
r opacityactive $EA;   r opacityactiverule 2
r opacityinactive $EI; r opacityinactiverule 2
O=$(kreadconfig6 --file kwinrulesrc --group General --key Order)
case "$O" in *$ID*) ;; *) kwriteconfig6 --file kwinrulesrc --group General --key Order "${O:+$O,}$ID";; esac

qdbus6 org.kde.KWin /KWin reconfigure >/dev/null
qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect better_blur_dx >/dev/null 2>&1 || true
# the rounded corners effect (shadow and outline) re-reads settings only on request
qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect kwin4_effect_shapecorners >/dev/null 2>&1 || true
if [ "$DIM" -gt 0 ] 2>/dev/null; then
  qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect diminactive >/dev/null 2>&1 || true
  qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect diminactive >/dev/null 2>&1 || true
else
  qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.unloadEffect diminactive >/dev/null 2>&1 || true
fi
if [ "$SHR" -gt 0 ] 2>/dev/null; then
  # new effect code is only read on load: reload it after an update
  [ "$DEPTH_NEW" = 1 ] && qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.unloadEffect prismglass_depth >/dev/null 2>&1
  qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.loadEffect prismglass_depth >/dev/null 2>&1 || true
  qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.reconfigureEffect prismglass_depth >/dev/null 2>&1 || true
else
  qdbus6 org.kde.KWin /Effects org.kde.kwin.Effects.unloadEffect prismglass_depth >/dev/null 2>&1 || true
fi
qdbus6 org.kde.KWin /ShapeCornersEffect org.kde.ShapeCorners.reloadConfig >/dev/null 2>&1 || true
echo "PrismGlass: effects configured (transparency $T, frost $F, grain $N, refraction $RF)"
