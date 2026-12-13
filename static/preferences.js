// Display preferences bootstrap: runs synchronously in <head> before first paint
// to avoid theme/palette/font flash and gracefully handle blocked or corrupted storage.
(function () {
  var THEMES = ["system", "classic", "light", "dark"];
  var PALETTES = ["teal", "ocean", "jade", "plum", "persimmon"];
  var FONT_FAMILIES = ["plex", "sarabun", "noto", "system"];
  var FONT_SCALES = ["sm", "md", "lg", "xl"];
  var DEFAULT_THEME = "system";
  var DEFAULT_PALETTE = "teal";
  var DEFAULT_FONT_FAMILY = "plex";
  var DEFAULT_FONT_SCALE = "md";
  var THEME_KEY = "cats_next_theme";
  var PALETTE_KEY = "cats_next_palette";
  var FONT_FAMILY_KEY = "cats_next_font_family";
  var FONT_KEY = "cats_next_font_scale";

  var root = document.documentElement;
  root.classList.add("js");

  function safeRead(key) {
    try {
      return window.localStorage.getItem(key);
    } catch (_err) {
      return null;
    }
  }

  function safeWrite(key, value) {
    try {
      window.localStorage.setItem(key, value);
      return true;
    } catch (_err) {
      return false;
    }
  }

  function safeRemove(key) {
    try {
      window.localStorage.removeItem(key);
      return true;
    } catch (_err) {
      return false;
    }
  }

  function pick(list, value, fallback) {
    return list.indexOf(value) !== -1 ? value : fallback;
  }

  function applyTheme(value) {
    var theme = pick(THEMES, value, DEFAULT_THEME);
    root.dataset.theme = theme;
    return theme;
  }

  function applyPalette(value) {
    var palette = pick(PALETTES, value, DEFAULT_PALETTE);
    root.dataset.palette = palette;
    return palette;
  }

  function applyFontFamily(value) {
    var family = pick(FONT_FAMILIES, value, DEFAULT_FONT_FAMILY);
    root.dataset.fontFamily = family;
    return family;
  }

  function applyFontScale(value) {
    var scale = pick(FONT_SCALES, value, DEFAULT_FONT_SCALE);
    root.dataset.fontScale = scale;
    return scale;
  }

  applyTheme(safeRead(THEME_KEY));
  applyPalette(safeRead(PALETTE_KEY));
  applyFontFamily(safeRead(FONT_FAMILY_KEY));
  applyFontScale(safeRead(FONT_KEY));

  window.CATSPreferences = {
    THEMES: THEMES,
    PALETTES: PALETTES,
    FONT_FAMILIES: FONT_FAMILIES,
    FONT_SCALES: FONT_SCALES,
    DEFAULT_THEME: DEFAULT_THEME,
    DEFAULT_PALETTE: DEFAULT_PALETTE,
    DEFAULT_FONT_FAMILY: DEFAULT_FONT_FAMILY,
    DEFAULT_FONT_SCALE: DEFAULT_FONT_SCALE,
    THEME_KEY: THEME_KEY,
    PALETTE_KEY: PALETTE_KEY,
    FONT_FAMILY_KEY: FONT_FAMILY_KEY,
    FONT_KEY: FONT_KEY,
    getTheme: function () {
      return pick(THEMES, root.dataset.theme, DEFAULT_THEME);
    },
    getPalette: function () {
      return pick(PALETTES, root.dataset.palette, DEFAULT_PALETTE);
    },
    getFontFamily: function () {
      return pick(FONT_FAMILIES, root.dataset.fontFamily, DEFAULT_FONT_FAMILY);
    },
    getFontScale: function () {
      return pick(FONT_SCALES, root.dataset.fontScale, DEFAULT_FONT_SCALE);
    },
    setTheme: function (value) {
      var theme = applyTheme(value);
      safeWrite(THEME_KEY, theme);
      return theme;
    },
    setPalette: function (value) {
      var palette = applyPalette(value);
      safeWrite(PALETTE_KEY, palette);
      return palette;
    },
    setFontFamily: function (value) {
      var family = applyFontFamily(value);
      safeWrite(FONT_FAMILY_KEY, family);
      return family;
    },
    setFontScale: function (value) {
      var scale = applyFontScale(value);
      safeWrite(FONT_KEY, scale);
      return scale;
    },
    reset: function () {
      applyTheme(DEFAULT_THEME);
      applyPalette(DEFAULT_PALETTE);
      applyFontFamily(DEFAULT_FONT_FAMILY);
      applyFontScale(DEFAULT_FONT_SCALE);
      safeRemove(THEME_KEY);
      safeRemove(PALETTE_KEY);
      safeRemove(FONT_FAMILY_KEY);
      safeRemove(FONT_KEY);
      return {
        theme: DEFAULT_THEME,
        palette: DEFAULT_PALETTE,
        fontFamily: DEFAULT_FONT_FAMILY,
        fontScale: DEFAULT_FONT_SCALE,
      };
    },
    syncFromStorage: function () {
      applyTheme(safeRead(THEME_KEY));
      applyPalette(safeRead(PALETTE_KEY));
      applyFontFamily(safeRead(FONT_FAMILY_KEY));
      applyFontScale(safeRead(FONT_KEY));
    },
  };
})();
