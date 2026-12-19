/* ==========================================================================
   Basij Isfahan MPA — News Archive Page Controller
   Search, category tabs, deputy select, sort, grid/list toggle, pagination.
   ========================================================================== */
(function () {
  "use strict";

  var Core = window.BasijCore;
  var PAGE_SIZE = 6;

  function initNewsArchive() {
    var grid = document.getElementById("archive-news-grid");
    var searchInput = document.getElementById("archive-search-input");
    var deputySelect = document.getElementById("archive-deputy-select");
    var sortSelect = document.getElementById("archive-sort-select");
    var tabs = Array.prototype.slice.call(document.querySelectorAll("[data-archive-tab]"));
    var viewBtns = Array.prototype.slice.call(document.querySelectorAll("[data-view-mode]"));
    var countEl = document.getElementById("archive-result-count");
    var emptyEl = document.getElementById("archive-empty-state");
    var pagWrap = document.getElementById("archive-pagination");
    var prevBtn = document.getElementById("pag-prev");
    var nextBtn = document.getElementById("pag-next");
    var pageInfo = document.getElementById("pag-info");
    if (!grid) return;

    var cards = Array.prototype.slice.call(grid.querySelectorAll(".archive-card"));
    var activeCategory = "all";
    var page = 1;

    var params = new URLSearchParams(window.location.search);
    var paramCat = params.get("category");
    if (paramCat) {
      activeCategory = paramCat;
      tabs.forEach(function (t) {
        t.classList.toggle("is-active", t.getAttribute("data-archive-tab") === activeCategory);
      });
    }

    function apply() {
      var q = Core && searchInput ? Core.normalizePersian(searchInput.value) : "";
      var dep = deputySelect ? deputySelect.value : "all";
      var sort = sortSelect ? sortSelect.value : "newest";

      var matched = cards.filter(function (card) {
        var cat = card.getAttribute("data-category") || "";
        var cardDep = card.getAttribute("data-deputy") || "";
        var text = Core
          ? Core.normalizePersian(card.getAttribute("data-search") || card.textContent)
          : card.textContent.toLowerCase();

        var okCat = activeCategory === "all" || cat === activeCategory;
        var okDep = dep === "all" || cardDep === dep;
        var okQ = !q || text.indexOf(q) !== -1;
        return okCat && okDep && okQ;
      });

      matched.sort(function (a, b) {
        if (sort === "important") {
          var ia = a.getAttribute("data-important") === "true" ? 1 : 0;
          var ib = b.getAttribute("data-important") === "true" ? 1 : 0;
          if (ia !== ib) return ib - ia;
        }
        return (b.getAttribute("data-iso-date") || "").localeCompare(
          a.getAttribute("data-iso-date") || ""
        );
      });

      var totalPages = Math.max(1, Math.ceil(matched.length / PAGE_SIZE));
      if (page > totalPages) page = totalPages;
      var start = (page - 1) * PAGE_SIZE;
      var end = start + PAGE_SIZE;

      cards.forEach(function (c) { c.hidden = true; });
      matched.forEach(function (card, idx) {
        grid.appendChild(card);
        card.hidden = idx < start || idx >= end;
      });

      if (countEl) {
        var num = Core ? Core.toPersianDigits(matched.length) : String(matched.length);
        countEl.textContent = num + " خبر و گزارش یافت شد";
      }
      if (emptyEl) emptyEl.hidden = matched.length > 0;

      if (pagWrap) {
        pagWrap.hidden = totalPages <= 1;
        if (prevBtn) prevBtn.disabled = page <= 1;
        if (nextBtn) nextBtn.disabled = page >= totalPages;
        if (pageInfo && Core) {
          pageInfo.textContent =
            "صفحه " + Core.toPersianDigits(page) + " از " + Core.toPersianDigits(totalPages);
        }
      }
    }

    tabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        activeCategory = tab.getAttribute("data-archive-tab") || "all";
        page = 1;
        tabs.forEach(function (t) {
          t.classList.toggle("is-active", t === tab);
        });
        apply();
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", function () {
        page = 1;
        apply();
      });
    }
    if (deputySelect) {
      deputySelect.addEventListener("change", function () {
        page = 1;
        apply();
      });
    }
    if (sortSelect) {
      sortSelect.addEventListener("change", apply);
    }

    viewBtns.forEach(function (btn) {
      btn.addEventListener("click", function () {
        var mode = btn.getAttribute("data-view-mode") || "grid";
        grid.classList.toggle("is-list", mode === "list");
        viewBtns.forEach(function (b) {
          b.classList.toggle("is-active", b === btn);
        });
      });
    });

    if (prevBtn) {
      prevBtn.addEventListener("click", function () {
        if (page > 1) {
          page -= 1;
          apply();
          window.scrollTo({ top: 180, behavior: "smooth" });
        }
      });
    }
    if (nextBtn) {
      nextBtn.addEventListener("click", function () {
        page += 1;
        apply();
        window.scrollTo({ top: 180, behavior: "smooth" });
      });
    }

    apply();

    var articleParam = params.get("article");
    if (articleParam && window.BasijNav && typeof window.BasijNav.openArticle === "function") {
      var targetCard = cards.find(function (c) {
        return c.getAttribute("data-id") === articleParam;
      });
      if (targetCard) window.BasijNav.openArticle(targetCard);
    }
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initNewsArchive);
  } else {
    initNewsArchive();
  }
})();
