/* Applies persisted light/dark preference before first paint (dark is default) */
(function () {
  "use strict";
  try {
    var saved = window.localStorage.getItem("basij-theme");
    var theme = saved === "light" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", theme);
  } catch (_err) {
    document.documentElement.setAttribute("data-theme", "dark");
  }
})();
