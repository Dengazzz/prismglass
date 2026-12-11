#!/bin/bash
# PrismGlass: runs after login (autostart).
# KWin 6.8 switches SVG Aurorae themes to the v2 engine at startup, which
# swaps the active/inactive shadow instantly. Switch back to the QML engine:
# the shadow then changes smoothly, together with the depth animation.
sleep 3
[ "$(kreadconfig6 --file prismglassrc --group Windows --key Decoration --default prismglass)" = prismglass ] || exit 0
THEME="$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme)"
case "$THEME" in
  __aurorae__svg__PrismGlass-*) ;;
  *) exit 0 ;;
esac
if [ "$(kreadconfig6 --file kwinrc --group org.kde.kdecoration2 --key library)" != org.kde.kwin.aurorae ]; then
  kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.kwin.aurorae
  # so apply-effects.sh does not take this for a user's decoration change
  kwriteconfig6 --file prismglassrc --group Windows --key LastDecoration "org.kde.kwin.aurorae|$THEME"
  qdbus6 org.kde.KWin /KWin reconfigure >/dev/null 2>&1
fi
