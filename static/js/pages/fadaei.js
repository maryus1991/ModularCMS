/* ==========================================================================
   Basij Isfahan MPA — Martyr Fadaei Dedicated Memorial Page Controller
   Switches bio/memories/quotes/album tabs and opens album lightbox.
   ========================================================================== */
(function () {
  "use strict";

  var Core = window.BasijCore;

  function initFadaeiPage() {
    var tabs = Array.prototype.slice.call(document.querySelectorAll("[data-fadaei-tab]"));
    var panes = Array.prototype.slice.call(document.querySelectorAll("[data-fadaei-pane]"));

    tabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        var name = tab.getAttribute("data-fadaei-tab") || "bio";
        tabs.forEach(function (t) {
          var active = t === tab;
          t.classList.toggle("is-active", active);
          t.setAttribute("aria-selected", active ? "true" : "false");
        });
        panes.forEach(function (pane) {
          pane.classList.toggle("is-active", pane.getAttribute("data-fadaei-pane") === name);
        });
      });
    });

    var lbTitle = document.getElementById("fadaei-lb-title");
    var lbTag = document.getElementById("fadaei-lb-tag");
    var lbCaption = document.getElementById("fadaei-lb-caption");

    document.querySelectorAll("[data-fadaei-lb]").forEach(function (tile) {
      tile.addEventListener("click", function () {
        if (lbTitle) lbTitle.textContent = tile.getAttribute("data-lb-title") || "";
        if (lbTag) lbTag.textContent = tile.getAttribute("data-lb-tag") || "آرشیو شهید فدایی";
        if (lbCaption) lbCaption.textContent = tile.getAttribute("data-lb-caption") || "";
        if (Core) Core.openModal("fadaei-lightbox-modal");
      });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initFadaeiPage);
  } else {
    initFadaeiPage();
  }
})();
