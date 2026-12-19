/* ==========================================================================
   Basij Isfahan MPA — Core Utilities, Theme Toggle, Session Store & Modals
   Behavior only: NO HTML generation, NO innerHTML, NO CSS-in-JS.
   ========================================================================== */
(function () {
  "use strict";

  var PERSIAN_DIGITS = ["۰", "۱", "۲", "۳", "۴", "۵", "۶", "۷", "۸", "۹"];
  var LATIN_FROM_PERSIAN = {
    "۰": "0", "۱": "1", "۲": "2", "۳": "3", "۴": "4",
    "۵": "5", "۶": "6", "۷": "7", "۸": "8", "۹": "9",
    "٠": "0", "١": "1", "٢": "2", "٣": "3", "٤": "4",
    "٥": "5", "٦": "6", "٧": "7", "٨": "8", "٩": "9"
  };

  function toPersianDigits(input) {
    return String(input == null ? "" : input).replace(/\d/g, function (d) {
      return PERSIAN_DIGITS[Number(d)] || d;
    });
  }

  function toLatinDigits(input) {
    return String(input == null ? "" : input).replace(/[۰-۹٠-٩]/g, function (ch) {
      return LATIN_FROM_PERSIAN[ch] || ch;
    });
  }

  function normalizePersian(value) {
    return toLatinDigits(String(value == null ? "" : value))
      .replace(/ي/g, "ی")
      .replace(/ك/g, "ک")
      .replace(/\u200c/g, " ")
      .replace(/\s+/g, " ")
      .trim()
      .toLowerCase();
  }

  function formatJalaliDate(isoDate) {
    if (!isoDate) return "";
    try {
      var date = new Date(isoDate);
      if (Number.isNaN(date.getTime())) return String(isoDate);
      return new Intl.DateTimeFormat("fa-IR-u-ca-persian", {
        year: "numeric",
        month: "long",
        day: "numeric"
      }).format(date);
    } catch (_e) {
      return toPersianDigits(isoDate);
    }
  }

  function getDaysRemaining(isoDate) {
    if (!isoDate) return null;
    var target = new Date(isoDate).getTime();
    if (Number.isNaN(target)) return null;
    var diff = target - Date.now();
    return Math.ceil(diff / (1000 * 60 * 60 * 24));
  }

  function formatDeadlineCountdown(isoDate) {
    var days = getDaysRemaining(isoDate);
    if (days === null) return "نامشخص";
    if (days < 0) return "مهلت تمام شده";
    if (days === 0) return "آخرین روز";
    return toPersianDigits(days) + " روز باقی‌مانده";
  }

  function escapeCsvCell(value) {
    var text = String(value == null ? "" : value).replace(/"/g, '""');
    if (/[",\r\n]/.test(text)) {
      return '"' + text + '"';
    }
    return text;
  }

  function buildCsvDocument(headers, rows) {
    var lines = [headers.map(escapeCsvCell).join(",")];
    rows.forEach(function (row) {
      lines.push(row.map(escapeCsvCell).join(","));
    });
    return "\uFEFF" + lines.join("\r\n");
  }

  function generateTrackingCode(prefix) {
    var p = prefix || "BSJ";
    var num = Math.floor(100000 + Math.random() * 899999);
    return p + "-" + toLatinDigits(num);
  }

  function validateIranianPhone(value) {
    var digits = toLatinDigits(value).replace(/[\s\-]/g, "");
    return /^09\d{9}$/.test(digits);
  }

  function validateStudentId(value) {
    var digits = toLatinDigits(value).replace(/\s/g, "");
    return /^\d{7,12}$/.test(digits);
  }

  /* Toast Notification */
  var toastTimer = null;
  function showToast(message) {
    var el = document.getElementById("global-toast");
    if (!el) return;
    el.textContent = message;
    el.classList.add("is-visible");
    if (toastTimer) window.clearTimeout(toastTimer);
    toastTimer = window.setTimeout(function () {
      el.classList.remove("is-visible");
    }, 3200);
  }

  /* Session Storage Helpers (shared across multi-page navigation) */
  function readSessionJson(key, fallback) {
    try {
      var raw = window.sessionStorage.getItem(key);
      if (!raw) return fallback;
      return JSON.parse(raw);
    } catch (_e) {
      return fallback;
    }
  }

  function writeSessionJson(key, value) {
    try {
      window.sessionStorage.setItem(key, JSON.stringify(value));
      return true;
    } catch (_e) {
      return false;
    }
  }

  /* Modal Manager */
  function openModal(id) {
    var el = document.getElementById(id);
    if (!el) return;
    el.classList.add("is-open");
    el.setAttribute("aria-hidden", "false");
    document.body.style.overflow = "hidden";
    var focusTarget = el.querySelector("[data-autofocus], input, button");
    if (focusTarget && typeof focusTarget.focus === "function") {
      window.setTimeout(function () { focusTarget.focus(); }, 60);
    }
  }

  function closeModal(id) {
    var el = document.getElementById(id);
    if (!el) return;
    el.classList.remove("is-open");
    el.setAttribute("aria-hidden", "true");
    if (!document.querySelector(".modal-backdrop.is-open, .drawer-backdrop.is-open")) {
      document.body.style.overflow = "";
    }
  }

  function closeAllModals() {
    var open = document.querySelectorAll(".modal-backdrop.is-open, .drawer-backdrop.is-open");
    open.forEach(function (node) {
      node.classList.remove("is-open");
      node.setAttribute("aria-hidden", "true");
    });
    document.body.style.overflow = "";
  }

  /* Light & Dark Mode Toggle (dark is default) */
  function getTheme() {
    return document.documentElement.getAttribute("data-theme") === "light" ? "light" : "dark";
  }

  function syncThemeButtons(theme) {
    var buttons = document.querySelectorAll("[data-theme-toggle]");
    var isLight = theme === "light";
    buttons.forEach(function (btn) {
      btn.setAttribute("aria-pressed", isLight ? "true" : "false");
      btn.setAttribute(
        "aria-label",
        isLight ? "تغییر به حالت تیره" : "تغییر به حالت روشن"
      );
      btn.setAttribute(
        "title",
        isLight ? "تغییر به حالت تیره" : "تغییر به حالت روشن"
      );
      var label = btn.querySelector("[data-theme-label]");
      if (label) {
        label.textContent = isLight ? "حالت تیره" : "حالت روشن";
      }
    });
  }

  function setTheme(theme) {
    var next = theme === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    try {
      window.localStorage.setItem("basij-theme", next);
    } catch (_e) {
      // ignore storage errors
    }
    syncThemeButtons(next);
  }

  function toggleTheme() {
    setTheme(getTheme() === "light" ? "dark" : "light");
  }

  function initGlobalCore() {
    syncThemeButtons(getTheme());

    document.querySelectorAll("[data-theme-toggle]").forEach(function (btn) {
      btn.addEventListener("click", toggleTheme);
    });

    document.querySelectorAll("[data-modal-close]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var targetId = btn.getAttribute("data-modal-close");
        if (targetId) closeModal(targetId);
      });
    });

    document.querySelectorAll(".modal-backdrop").forEach(function (backdrop) {
      backdrop.addEventListener("click", function (e) {
        if (e.target === backdrop && backdrop.id) {
          closeModal(backdrop.id);
        }
      });
    });

    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") {
        closeAllModals();
      }
    });
  }

  window.BasijCore = {
    toPersianDigits: toPersianDigits,
    toLatinDigits: toLatinDigits,
    normalizePersian: normalizePersian,
    formatJalaliDate: formatJalaliDate,
    getDaysRemaining: getDaysRemaining,
    formatDeadlineCountdown: formatDeadlineCountdown,
    escapeCsvCell: escapeCsvCell,
    buildCsvDocument: buildCsvDocument,
    generateTrackingCode: generateTrackingCode,
    validateIranianPhone: validateIranianPhone,
    validateStudentId: validateStudentId,
    showToast: showToast,
    readSessionJson: readSessionJson,
    writeSessionJson: writeSessionJson,
    openModal: openModal,
    closeModal: closeModal,
    closeAllModals: closeAllModals,
    getTheme: getTheme,
    setTheme: setTheme,
    toggleTheme: toggleTheme
  };

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initGlobalCore);
  } else {
    initGlobalCore();
  }
})();
