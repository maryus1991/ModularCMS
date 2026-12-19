/* ==========================================================================
   Basij Isfahan MPA — Martyrs Congress Secretariat Controller
   Tabs (martyrs/about/memorials), martyr search, full profile view, lightbox.
   ========================================================================== */
(function () {
  "use strict";

  var Core = window.BasijCore;

  function initCongressPage() {
    var tabs = Array.prototype.slice.call(document.querySelectorAll("[data-congress-tab]"));
    var panes = Array.prototype.slice.call(document.querySelectorAll("[data-congress-pane]"));
    var galleryWrap = document.getElementById("martyrs-gallery-wrap");
    var profileViews = Array.prototype.slice.call(document.querySelectorAll("[data-martyr-profile]"));
    var searchInput = document.getElementById("martyr-search-input");
    var cards = Array.prototype.slice.call(document.querySelectorAll("[data-martyr-card]"));
    var emptyEl = document.getElementById("martyrs-empty-state");

    function switchTab(name) {
      tabs.forEach(function (t) {
        var active = t.getAttribute("data-congress-tab") === name;
        t.classList.toggle("is-active", active);
        t.setAttribute("aria-selected", active ? "true" : "false");
      });
      panes.forEach(function (p) {
        p.classList.toggle("is-active", p.getAttribute("data-congress-pane") === name);
      });
      if (name === "martyrs") {
        hideProfiles();
      }
    }

    function showProfile(martyrId) {
      var found = profileViews.find(function (v) {
        return v.getAttribute("data-martyr-profile") === martyrId;
      });
      if (!found) return;
      switchTab("martyrs");
      if (galleryWrap) galleryWrap.hidden = true;
      profileViews.forEach(function (v) {
        v.classList.toggle("is-active", v === found);
      });
      window.scrollTo({ top: 320, behavior: "smooth" });
    }

    function hideProfiles() {
      if (galleryWrap) galleryWrap.hidden = false;
      profileViews.forEach(function (v) {
        v.classList.remove("is-active");
      });
    }

    tabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        switchTab(tab.getAttribute("data-congress-tab") || "martyrs");
      });
    });

    document.querySelectorAll("[data-open-martyr]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        var id = btn.getAttribute("data-open-martyr");
        if (id) showProfile(id);
      });
    });

    document.querySelectorAll("[data-back-martyrs]").forEach(function (btn) {
      btn.addEventListener("click", hideProfiles);
    });

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        var q = Core ? Core.normalizePersian(searchInput.value) : searchInput.value.toLowerCase();
        var visible = 0;
        cards.forEach(function (card) {
          var hay = Core
            ? Core.normalizePersian(card.getAttribute("data-search") || card.textContent)
            : card.textContent.toLowerCase();
          var ok = !q || hay.indexOf(q) !== -1;
          card.hidden = !ok;
          if (ok) visible += 1;
        });
        if (emptyEl) emptyEl.hidden = visible > 0;
      });
    }

    /* Album Lightbox */
    var lbTitle = document.getElementById("lightbox-title");
    var lbTag = document.getElementById("lightbox-tag");
    var lbCaption = document.getElementById("lightbox-caption");

    document.querySelectorAll("[data-lightbox-trigger]").forEach(function (tile) {
      tile.addEventListener("click", function () {
        if (lbTitle) lbTitle.textContent = tile.getAttribute("data-lb-title") || "";
        if (lbTag) lbTag.textContent = tile.getAttribute("data-lb-tag") || "آرشیو تصویر";
        if (lbCaption) lbCaption.textContent = tile.getAttribute("data-lb-caption") || "";
        if (Core) Core.openModal("congress-lightbox-modal");
      });
    });

    var params = new URLSearchParams(window.location.search);
    var tabParam = params.get("tab");
    if (tabParam) switchTab(tabParam);
    var martyrParam = params.get("martyr");
    if (martyrParam) showProfile(martyrParam);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initCongressPage);
  } else {
    initCongressPage();
  }
})();
