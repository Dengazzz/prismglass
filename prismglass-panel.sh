#!/usr/bin/env bash
# PrismGlass: apply the panel settings from ~/.config/prismglassrc [Panel]
# through the Plasma scripting interface. The panel is not restarted.
set -e
gp() { kreadconfig6 --file prismglassrc --group Panel --key "$1" --default "$2"; }
POS=$(gp Position "")        # left|right|top|bottom (empty — leave as is)
TH=$(gp Thickness "")        # thickness, px
FL=$(gp Floating "")         # true|false — floating
LEN=$(gp Length "")          # fit|fill — fit content / full length
HID=$(gp Hiding "")          # dodgewindows|none|autohide|windowsgobelow
[ "$HID" = windowsbelow ] && HID=windowsgobelow   # Plasma 5 name
OP=$(gp Opacity "")          # adaptive|translucent|opaque
TS=$(gp TrayScale "")        # true|false — tray icons sized to the panel
CS=$(gp ClockSeconds "")     # true|false
CD=$(gp ClockDate "")        # true|false

js="var p=panels()[0];
var pos='$POS', th='$TH', fl='$FL', len='$LEN', hid='$HID', op='$OP', ts='$TS', cs='$CS', cd='$CD';
if (pos && p.location != pos) p.location = pos;
if (th) p.height = parseInt(th);
if (fl) p.floating = (fl=='true');
if (len) p.lengthMode = len;
if (hid) p.hiding = hid;
if (op) p.opacity = op;
var ws=p.widgets();
for (var i=0;i<ws.length;i++) { var w=ws[i];
  if (w.type=='org.kde.plasma.systemtray' && ts) { w.currentConfigGroup=['General']; w.writeConfig('scaleIconsToFit', ts); w.reloadConfig(); }
  if (w.type=='org.kde.plasma.digitalclock') { w.currentConfigGroup=['Appearance'];
    if (cs) w.writeConfig('showSeconds', cs=='true' ? 2 : 0);
    if (cd) w.writeConfig('showDate', cd);
    w.reloadConfig(); } }
print('screen='+p.screen+' location='+p.location+' height='+p.height+' hiding='+p.hiding);"
qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$js"
echo
