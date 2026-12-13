// Top navigation, display preferences UI (theme, palette, font family, font scale),
// and sticky header offset synchronization. Progressive enhancement only.
(function () {
  var dropdowns = Array.prototype.slice.call(document.querySelectorAll("[data-nav-dropdown]"));

  for (var i = 0; i < dropdowns.length; i++) {
    (function (current) {
      current.addEventListener("toggle", function () {
        if (!current.open) return;
        for (var j = 0; j < dropdowns.length; j++) {
          if (dropdowns[j] !== current && dropdowns[j].open) {
            dropdowns[j].open = false;
          }
        }
      });
    })(dropdowns[i]);
  }

  document.addEventListener("click", function (event) {
    for (var k = 0; k < dropdowns.length; k++) {
      if (dropdowns[k].open && !dropdowns[k].contains(event.target)) {
        dropdowns[k].open = false;
      }
    }
  });

  document.addEventListener("keydown", function (event) {
    if (event.key !== "Escape") return;
    for (var k = 0; k < dropdowns.length; k++) {
      if (dropdowns[k].open) {
        dropdowns[k].open = false;
        var summary = dropdowns[k].querySelector("summary");
        if (summary) summary.focus();
      }
    }
  });

  // Synchronize sticky sidebar offset with the unified sticky .topbar height.
  function syncNavOffset() {
    var header = document.querySelector(".topbar") || document.querySelector(".primary-nav");
    if (!header) return;
    var height = Math.ceil(header.getBoundingClientRect().height);
    if (height > 0) {
      document.documentElement.style.setProperty("--nav-offset", height + 14 + "px");
    }
  }

  syncNavOffset();
  window.addEventListener("resize", syncNavOffset);
  if (typeof ResizeObserver === "function") {
    var headerEl = document.querySelector(".topbar");
    if (headerEl) {
      new ResizeObserver(syncNavOffset).observe(headerEl);
    }
  }

  // Wire up theme, palette, font family, and font size controls.
  var prefs = window.CATSPreferences;
  var panel = document.querySelector("[data-display-prefs]");
  if (!prefs || !panel) return;

  var themeButtons = Array.prototype.slice.call(panel.querySelectorAll("[data-theme-choice]"));
  var paletteButtons = Array.prototype.slice.call(panel.querySelectorAll("[data-palette-choice]"));
  var familyButtons = Array.prototype.slice.call(panel.querySelectorAll("[data-font-family-choice]"));
  var fontButtons = Array.prototype.slice.call(panel.querySelectorAll("[data-font-choice]"));
  var resetButton = panel.querySelector("[data-prefs-reset]");
  var statusEl = panel.querySelector("[data-prefs-status]");

  var THEME_LABELS = {
    system: "ตามระบบ",
    classic: "สว่างโทนเดิม",
    light: "สว่างโทนใหม่",
    dark: "มืด",
  };

  var PALETTE_LABELS = {
    teal: "Teal เดิม",
    ocean: "Ocean Blue",
    jade: "Jade Green",
    plum: "Plum",
    persimmon: "Warm Persimmon",
  };

  var FAMILY_LABELS = {
    plex: "IBM Plex Thai",
    sarabun: "Sarabun",
    noto: "Noto Sans Thai",
    system: "ฟอนต์ระบบ",
  };

  var FONT_LABELS = {
    sm: "เล็ก",
    md: "ปกติ",
    lg: "ใหญ่",
    xl: "ใหญ่มาก",
  };

  function announce(message) {
    if (!statusEl) return;
    statusEl.textContent = "";
    statusEl.textContent = message;
  }

  function renderState() {
    var activeTheme = prefs.getTheme();
    var activePalette = prefs.getPalette();
    var activeFamily = prefs.getFontFamily();
    var activeFont = prefs.getFontScale();
    for (var t = 0; t < themeButtons.length; t++) {
      themeButtons[t].setAttribute("aria-pressed", themeButtons[t].getAttribute("data-theme-choice") === activeTheme ? "true" : "false");
    }
    for (var p = 0; p < paletteButtons.length; p++) {
      paletteButtons[p].setAttribute("aria-pressed", paletteButtons[p].getAttribute("data-palette-choice") === activePalette ? "true" : "false");
    }
    for (var fm = 0; fm < familyButtons.length; fm++) {
      familyButtons[fm].setAttribute("aria-pressed", familyButtons[fm].getAttribute("data-font-family-choice") === activeFamily ? "true" : "false");
    }
    for (var f = 0; f < fontButtons.length; f++) {
      fontButtons[f].setAttribute("aria-pressed", fontButtons[f].getAttribute("data-font-choice") === activeFont ? "true" : "false");
    }
    syncNavOffset();
  }

  for (var tIdx = 0; tIdx < themeButtons.length; tIdx++) {
    themeButtons[tIdx].addEventListener("click", function () {
      var chosen = prefs.setTheme(this.getAttribute("data-theme-choice"));
      renderState();
      announce("เปลี่ยนธีมสีเป็น " + (THEME_LABELS[chosen] || chosen));
    });
  }

  for (var pIdx = 0; pIdx < paletteButtons.length; pIdx++) {
    paletteButtons[pIdx].addEventListener("click", function () {
      var chosen = prefs.setPalette(this.getAttribute("data-palette-choice"));
      renderState();
      announce("เปลี่ยนพาเลทสีเป็น " + (PALETTE_LABELS[chosen] || chosen));
    });
  }

  for (var fmIdx = 0; fmIdx < familyButtons.length; fmIdx++) {
    familyButtons[fmIdx].addEventListener("click", function () {
      var chosen = prefs.setFontFamily(this.getAttribute("data-font-family-choice"));
      renderState();
      announce("เปลี่ยนรูปแบบฟอนต์เป็น " + (FAMILY_LABELS[chosen] || chosen));
    });
  }

  for (var fIdx = 0; fIdx < fontButtons.length; fIdx++) {
    fontButtons[fIdx].addEventListener("click", function () {
      var chosen = prefs.setFontScale(this.getAttribute("data-font-choice"));
      renderState();
      announce("เปลี่ยนขนาดตัวอักษรเป็น " + (FONT_LABELS[chosen] || chosen));
    });
  }

  if (resetButton) {
    resetButton.addEventListener("click", function () {
      prefs.reset();
      renderState();
      announce("คืนค่าธีมสี พาเลทสี ฟอนต์ และขนาดตัวอักษรเป็นค่าเริ่มต้นแล้ว");
    });
  }

  window.addEventListener("storage", function (event) {
    if (
      event.key === prefs.THEME_KEY ||
      event.key === prefs.PALETTE_KEY ||
      event.key === prefs.FONT_FAMILY_KEY ||
      event.key === prefs.FONT_KEY ||
      event.key === null
    ) {
      prefs.syncFromStorage();
      renderState();
    }
  });

  renderState();
})();
