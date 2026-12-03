/*
 * Theme + customization. Loaded in <head> of every page so the saved look is
 * applied before the first paint (no flash of the default theme).
 *
 * Everything is stored in localStorage, like the existing felt / sound /
 * brightness settings:
 *   themePreset       velvet | midnight | emerald | crimson | graphite | custom
 *   themeHue          0-360, surface hue (only used by "custom")
 *   themeAccent       #rrggbb, accent color (only used by "custom")
 *   themeRadius       sharp | soft | round
 *   sidebarCollapsed  true | false
 *   feltColor         theme | green | red | blue
 */
(function () {
    var root = document.documentElement;

    var DEFAULTS = { preset: 'velvet', hue: '265', accent: '#ffb84d', radius: 'soft' };
    var PRESETS = ['velvet', 'midnight', 'emerald', 'crimson', 'graphite'];
    var RADII = ['sharp', 'soft', 'round'];

    function read(key, fallback) {
        try {
            var v = localStorage.getItem(key);
            return v === null ? fallback : v;
        } catch (e) {
            return fallback;
        }
    }

    function write(key, value) {
        try { localStorage.setItem(key, value); } catch (e) { /* private mode */ }
    }

    // Dark or light text for a given accent color, whichever reads better.
    function inkFor(hex) {
        var m = /^#?([0-9a-f]{6})$/i.exec(hex || '');
        if (!m) return '#16110a';
        var n = parseInt(m[1], 16);
        var lin = function (c) {
            c = c / 255;
            return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4);
        };
        var L = 0.2126 * lin((n >> 16) & 255) + 0.7152 * lin((n >> 8) & 255) + 0.0722 * lin(n & 255);
        return L > 0.18 ? '#16110a' : '#ffffff';
    }

    function applyTheme() {
        var preset = read('themePreset', DEFAULTS.preset);
        var radius = read('themeRadius', DEFAULTS.radius);
        if (PRESETS.indexOf(preset) === -1 && preset !== 'custom') preset = DEFAULTS.preset;
        if (RADII.indexOf(radius) === -1) radius = DEFAULTS.radius;

        root.setAttribute('data-theme', preset);
        root.setAttribute('data-radius', radius);

        if (preset === 'custom') {
            var hue = parseInt(read('themeHue', DEFAULTS.hue), 10);
            var accent = read('themeAccent', DEFAULTS.accent);
            if (isNaN(hue)) hue = parseInt(DEFAULTS.hue, 10);
            root.style.setProperty('--h', String(Math.max(0, Math.min(360, hue))));
            root.style.setProperty('--accent', accent);
            root.style.setProperty('--accent-ink', inkFor(accent));
        } else {
            root.style.removeProperty('--h');
            root.style.removeProperty('--accent');
            root.style.removeProperty('--accent-ink');
        }

        try { window.dispatchEvent(new Event('themechange')); } catch (e) { /* old browsers */ }
    }

    function setCollapsed(collapsed) {
        root.classList.toggle('sb-collapsed', !!collapsed);
        write('sidebarCollapsed', collapsed ? 'true' : 'false');
    }

    applyTheme();
    if (read('sidebarCollapsed', 'false') === 'true') root.classList.add('sb-collapsed');

    window.CasinoTheme = {
        DEFAULTS: DEFAULTS,
        PRESETS: PRESETS,
        read: read,
        write: write,
        inkFor: inkFor,
        apply: applyTheme,
        setCollapsed: setCollapsed
    };
})();

// Applies the saved felt color theme on every page load
document.addEventListener('DOMContentLoaded', function () {
    const savedFelt = window.CasinoTheme.read('feltColor', 'theme');
    document.body.classList.add('felt-' + savedFelt);
});
