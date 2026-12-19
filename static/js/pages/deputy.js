/* ==========================================================================
   Basij Isfahan MPA — Deputy Detail Page Controller
   Reads ?slug= query param and switches active deputy panel & inner tabs.
   ========================================================================== */
(function () {
  "use strict";

  function initDeputyPage() {
    var panels = Array.prototype.slice.call(document.querySelectorAll("[data-deputy-panel]"));
    if (!panels.length) return;

    var params = new URLSearchParams(window.location.search);
    var requestedSlug = params.get("slug") || "media";

    var activePanel = panels.find(function (p) {
      return p.getAttribute("data-deputy-panel") === requestedSlug;
    }) || panels[0];

    var activeSlug = activePanel.getAttribute("data-deputy-panel");
    panels.forEach(function (p) {
      p.classList.toggle("is-active", p === activePanel);
    });

    document.querySelectorAll("[data-switcher-slug]").forEach(function (link) {
      link.classList.toggle(
        "is-active",
        link.getAttribute("data-switcher-slug") === activeSlug
      );
    });

    var pageTitleEl = activePanel.querySelector("h1");
    if (pageTitleEl) {
      document.title = pageTitleEl.textContent.trim() + " | بسیج دانشجویی دانشگاه اصفهان";
    }

    panels.forEach(function (panel) {
      var tabs = Array.prototype.slice.call(panel.querySelectorAll("[data-dep-tab]"));
      var panes = Array.prototype.slice.call(panel.querySelectorAll("[data-dep-pane]"));

      tabs.forEach(function (tab) {
        tab.addEventListener("click", function () {
          var target = tab.getAttribute("data-dep-tab");
          tabs.forEach(function (t) {
            var active = t === tab;
            t.classList.toggle("is-active", active);
            t.setAttribute("aria-selected", active ? "true" : "false");
          });
          panes.forEach(function (pane) {
            pane.classList.toggle("is-active", pane.getAttribute("data-dep-pane") === target);
          });
        });
      });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initDeputyPage);
  } else {
    initDeputyPage();
  }
})();
