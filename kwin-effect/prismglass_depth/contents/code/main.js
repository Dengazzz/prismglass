/*
 * PrismGlass: layered window depth.
 * On every monitor windows are ordered by stacking: the active one is layer 0
 * (full size), the one below it is layer 1 (ShrinkPx smaller on every side),
 * each further one is LayerStep px smaller again, up to MaxLayers.
 * All windows whose layer changed move at the same time, with one duration.
 * Maximized and fullscreen windows are left alone.
 */
/*global effect, effects, set, animate, cancel, animationTime, Effect, QEasingCurve */
"use strict";

var depth = {
    px: 2, step: 1, maxLayers: 5, duration: 250, curve: QEasingCurve.Linear,
    active: null,

    loadConfig: function () {
        depth.px = Math.max(0, Math.min(8, effect.readConfig("ShrinkPx", 2)));
        depth.step = Math.max(0, Math.min(6, effect.readConfig("LayerStep", 1)));
        depth.maxLayers = Math.max(1, Math.min(12, effect.readConfig("MaxLayers", 5)));
        depth.duration = Math.max(1, animationTime(effect.readConfig("Duration", 250)));
        // animation style: linear (even), smooth (speeds up and slows down),
        // soft (quick start, soft stop), spring (slight overshoot)
        var curves = {linear: QEasingCurve.Linear, smooth: QEasingCurve.InOutCubic,
                      soft: QEasingCurve.OutCubic, spring: QEasingCurve.OutBack};
        var c = String(effect.readConfig("Curve", "linear"));
        depth.curve = curves.hasOwnProperty(c) ? curves[c] : QEasingCurve.Linear;
    },

    eligible: function (w) {
        if (!w || !w.normalWindow || w.deleted || w.minimized || w.fullScreen || !w.visible
                || !w.onCurrentDesktop) {
            return false;
        }
        try {
            var a = effects.clientArea(2, w);   // MaximizeArea
            if (w.width >= a.width - 2 && w.height >= a.height - 2) {
                return false;
            }
        } catch (e) { /* no clientArea */ }
        return true;
    },

    pxForLayer: function (k) {
        if (k <= 0 || depth.px <= 0) {
            return 0;
        }
        k = Math.min(k, depth.maxLayers);
        return depth.px + (k - 1) * depth.step;
    },

    factor: function (w, p) {
        p = Math.min(p, Math.floor(Math.min(w.width, w.height) / 6));
        return {value1: (w.width - 2 * p) / w.width,
                value2: (w.height - 2 * p) / w.height};
    },

    // Better Blur DX does not blur transformed windows: without this flag the
    // glass turns clear during a transition (and on shrunk windows).
    // Other effects (the window open animation, for example) clear the flag,
    // so it is set again on every transition.
    keepBlur: function (w, on) {
        if (w.deleted) {
            return;
        }
        var had = w.pgBlur;
        w.pgBlur = on;
        if (on) {
            if (!w.data(Effect.WindowForceBlurRole)) {
                w.setData(Effect.WindowForceBlurRole, true);
            }
        } else if (had) {
            w.setData(Effect.WindowForceBlurRole, null);
        }
    },

    // move the window to inset p (px on every side)
    moveTo: function (w, p, instant) {
        var cur = w.pgPx || 0;
        var size = w.width + "x" + w.height;
        if (cur === p && (p === 0 || w.pgSize === size)) {
            return;
        }
        var from = depth.factor(w, (instant || w.pgSize !== size) ? p : cur);
        if (w.pgAnim) {
            cancel(w.pgAnim);
            delete w.pgAnim;
        }
        w.pgPx = p;
        w.pgSize = size;
        if (p === 0) {
            if (instant || cur === 0) {
                depth.keepBlur(w, false);
            }
            if (!instant && cur > 0) {
                depth.keepBlur(w, true);   // cleared in animationEnded
                w.pgAnim = animate({
                    window: w, duration: depth.duration, curve: depth.curve,
                    animations: [{type: Effect.Scale, from: depth.factor(w, cur), to: {value1: 1, value2: 1}}]
                });
            }
            return;
        }
        depth.keepBlur(w, true);
        w.pgAnim = set({
            window: w, duration: instant ? 1 : depth.duration, curve: depth.curve,
            keepAlive: false,
            animations: [{type: Effect.Scale, from: from, to: depth.factor(w, p)}]
        });
    },

    refresh: function (instant) {
        // the stacking order changes a moment before the activation signal
        // arrives: take the active window straight from KWin, so there are
        // no two different passes in a row (and no jerk on the new window)
        if (effects.activeWindow) {
            depth.active = effects.activeWindow;
        }
        var ws = effects.stackingOrder;          // bottom to top
        var layer = {};                          // layer counter per monitor
        for (var i = ws.length - 1; i >= 0; i--) {
            var w = ws[i];
            if (!depth.eligible(w)) {
                if (w && !w.deleted && w.pgPx) {
                    depth.moveTo(w, 0, true);
                }
                continue;
            }
            var scr = String(w.screen && w.screen.name ? w.screen.name : w.screen);
            var k;
            if (w === depth.active) {
                k = 0;
            } else {
                layer[scr] = (layer[scr] || 0) + 1;
                k = layer[scr];
            }
            depth.moveTo(w, depth.pxForLayer(k), instant);
        }
    },

    activated: function (w) {
        // skip the transient "nobody is active" state
        if (!w || w === depth.active) {
            return;
        }
        depth.active = w;
        depth.refresh(false);
    },

    windowAdded: function (w) {
        w.windowFrameGeometryChanged.connect(function () {
            if (w.pgPx && w.pgSize !== w.width + "x" + w.height) {
                depth.moveTo(w, w.pgPx, true);
            }
        });
        if (w.windowFullScreenChanged) {
            w.windowFullScreenChanged.connect(function () { depth.refresh(true); });
        }
        w.minimizedChanged.connect(function () {
            if (w.minimized) {
                depth.moveTo(w, 0, true);   // no flag: minimizing without a blur "slab"
            }
            depth.refresh(false);
        });
        if (w.windowDesktopsChanged) {
            w.windowDesktopsChanged.connect(function () { depth.refresh(true); });
        }
        if (w.windowScreenChanged) {
            w.windowScreenChanged.connect(function () { depth.refresh(false); });
        }
        depth.refresh(false);
    },

    init: function () {
        depth.loadConfig();
        depth.active = effects.activeWindow;
        effect.configChanged.connect(function () {
            depth.loadConfig();
            depth.refresh(false);
        });
        effects.windowActivated.connect(depth.activated);
        effects.windowDataChanged.connect(function (w, role) {
            if (role === Effect.WindowForceBlurRole && w && !w.deleted && w.pgBlur
                    && !w.data(Effect.WindowForceBlurRole)) {
                w.setData(Effect.WindowForceBlurRole, true);
            }
        });
        effect.animationEnded.connect(function (w, id) {
            if (w && w.pgAnim === id) {
                delete w.pgAnim;
                if (!w.pgPx) {
                    depth.keepBlur(w, false);
                }
            }
        });
        effects.windowAdded.connect(depth.windowAdded);
        effects.windowClosed.connect(function (w) {
            if (w.pgAnim) {
                cancel(w.pgAnim);
                delete w.pgAnim;
            }
            if (w === depth.active) {
                depth.active = null;
            }
            depth.refresh(false);
        });
        if (effects.stackingOrderChanged) {
            effects.stackingOrderChanged.connect(function () { depth.refresh(false); });
        }
        effects.desktopChanged.connect(function () { depth.refresh(true); });
        var ws = effects.stackingOrder;
        for (var i = 0; i < ws.length; i++) {
            // clean start: clear blur flags left from a previous run of the effect
            ws[i].setData(Effect.WindowForceBlurRole, null);
            depth.windowAdded(ws[i]);
        }
        depth.refresh(true);
    }
};
depth.init();
