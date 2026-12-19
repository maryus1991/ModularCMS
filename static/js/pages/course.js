/* ==========================================================================
   Basij Isfahan MPA — Course Detail Page Controller
   Reads ?id= query param, switches course panel, tabs, and detail modals.
   ========================================================================== */
(function () {
  "use strict";

  var Core = window.BasijCore;

  function initCoursePage() {
    var panels = Array.prototype.slice.call(document.querySelectorAll("[data-course-panel]"));
    if (!panels.length) return;

    var params = new URLSearchParams(window.location.search);
    var requestedId = params.get("id") || "c-arma";

    var activePanel = panels.find(function (p) {
      return p.getAttribute("data-course-panel") === requestedId;
    }) || panels[0];

    panels.forEach(function (p) {
      p.classList.toggle("is-active", p === activePanel);
    });

    var h1 = activePanel.querySelector("h1");
    if (h1) {
      document.title = h1.textContent.trim() + " | بسیج دانشجویی دانشگاه اصفهان";
    }

    panels.forEach(function (panel) {
      var tabs = Array.prototype.slice.call(panel.querySelectorAll("[data-course-tab]"));
      var panes = Array.prototype.slice.call(panel.querySelectorAll("[data-course-pane]"));
      tabs.forEach(function (tab) {
        tab.addEventListener("click", function () {
          var target = tab.getAttribute("data-course-tab");
          tabs.forEach(function (t) {
            var active = t === tab;
            t.classList.toggle("is-active", active);
            t.setAttribute("aria-selected", active ? "true" : "false");
          });
          panes.forEach(function (pane) {
            pane.classList.toggle("is-active", pane.getAttribute("data-course-pane") === target);
          });
        });
      });
    });

    /* Announcement & Story Reader Modal */
    var noticeTitle = document.getElementById("detail-modal-title");
    var noticeMeta = document.getElementById("detail-modal-meta");
    var noticeBody = document.getElementById("detail-modal-body");

    document.querySelectorAll("[data-detail-trigger]").forEach(function (item) {
      item.addEventListener("click", function () {
        if (noticeTitle) noticeTitle.textContent = item.getAttribute("data-detail-title") || "";
        if (noticeMeta) noticeMeta.textContent = item.getAttribute("data-detail-meta") || "";
        if (noticeBody) noticeBody.textContent = item.getAttribute("data-detail-body") || "";
        if (Core) Core.openModal("course-detail-modal");
      });
    });
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initCoursePage);
  } else {
    initCoursePage();
  }
})();
