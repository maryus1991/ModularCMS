/* ==========================================================================
   Basij Isfahan MPA — Shared Navigation, Search Modal, Reader Modal & Scroll
   Behavior only: manipulates pre-rendered HTML elements via DOM APIs.
   ========================================================================== */
(function () {
  "use strict";

  var Core = window.BasijCore;

  function initHeaderScroll() {
    var header = document.getElementById("site-header");
    var progress = document.getElementById("header-progress");
    var scrollTopBtn = document.getElementById("scroll-top-btn");
    var ringProgress = document.getElementById("scroll-top-progress");
    var circumference = 113.1; // 2 * pi * 18

    function update() {
      var y = window.scrollY || document.documentElement.scrollTop || 0;
      var maxScroll = Math.max(
        1,
        document.documentElement.scrollHeight - window.innerHeight
      );
      var ratio = Math.min(1, Math.max(0, y / maxScroll));

      if (header) {
        header.classList.toggle("is-scrolled", y > 24);
      }
      if (progress) {
        progress.style.transform = "scaleX(" + ratio.toFixed(4) + ")";
      }
      if (scrollTopBtn) {
        scrollTopBtn.classList.toggle("is-visible", y > 420);
      }
      if (ringProgress) {
        ringProgress.style.strokeDashoffset = String(
          (circumference * (1 - ratio)).toFixed(2)
        );
      }
    }

    window.addEventListener("scroll", update, { passive: true });
    window.addEventListener("resize", update, { passive: true });
    update();

    if (scrollTopBtn) {
      scrollTopBtn.addEventListener("click", function () {
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
    }
  }

  function initMegaMenu() {
    var trigger = document.getElementById("deputies-mega-trigger");
    var menu = document.getElementById("deputies-mega-menu");
    if (!trigger || !menu) return;

    function setOpen(open) {
      menu.classList.toggle("is-open", open);
      trigger.setAttribute("aria-expanded", open ? "true" : "false");
    }

    trigger.addEventListener("click", function (e) {
      e.stopPropagation();
      setOpen(!menu.classList.contains("is-open"));
    });

    document.addEventListener("click", function (e) {
      if (!menu.contains(e.target) && !trigger.contains(e.target)) {
        setOpen(false);
      }
    });

    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") setOpen(false);
    });
  }

  function initMobileDrawer() {
    var btn = document.getElementById("mobile-menu-toggle");
    var drawer = document.getElementById("mobile-drawer");
    if (!btn || !drawer) return;

    function setOpen(open) {
      drawer.classList.toggle("is-open", open);
      btn.setAttribute("aria-expanded", open ? "true" : "false");
      drawer.setAttribute("aria-hidden", open ? "false" : "true");
    }

    btn.addEventListener("click", function () {
      setOpen(!drawer.classList.contains("is-open"));
    });

    drawer.querySelectorAll("a, [data-close-drawer]").forEach(function (el) {
      el.addEventListener("click", function () {
        setOpen(false);
      });
    });

    document.addEventListener("keydown", function (e) {
      if (e.key === "Escape") setOpen(false);
    });
  }

  function initQuickSearch() {
    var triggers = document.querySelectorAll("[data-open-search]");
    var modal = document.getElementById("quick-search-modal");
    var input = document.getElementById("quick-search-input");
    var emptyMsg = document.getElementById("search-empty-state");
    if (!modal || !input) return;

    var items = Array.prototype.slice.call(
      modal.querySelectorAll("[data-search-item]")
    );
    var groups = Array.prototype.slice.call(
      modal.querySelectorAll("[data-search-group]")
    );

    function filterResults() {
      var q = Core ? Core.normalizePersian(input.value) : input.value.trim().toLowerCase();
      var totalVisible = 0;

      groups.forEach(function (group) {
        var groupVisible = 0;
        group.querySelectorAll("[data-search-item]").forEach(function (item) {
          var haystack = Core
            ? Core.normalizePersian(item.getAttribute("data-search-text") || item.textContent)
            : (item.getAttribute("data-search-text") || item.textContent).toLowerCase();
          var match = !q || haystack.indexOf(q) !== -1;
          item.hidden = !match;
          if (match) {
            groupVisible += 1;
            totalVisible += 1;
          }
        });
        group.hidden = groupVisible === 0;
      });

      if (emptyMsg) {
        emptyMsg.hidden = totalVisible > 0;
      }
    }

    function openSearch() {
      if (Core) Core.openModal("quick-search-modal");
      filterResults();
    }

    triggers.forEach(function (btn) {
      btn.addEventListener("click", openSearch);
    });

    input.addEventListener("input", filterResults);

    document.addEventListener("keydown", function (e) {
      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        openSearch();
      }
    });

    items.forEach(function (item) {
      if (item.hasAttribute("data-article-trigger")) {
        item.addEventListener("click", function () {
          if (Core) Core.closeModal("quick-search-modal");
        });
      }
    });
  }

  function initArticleReader() {
    var modal = document.getElementById("article-reader-modal");
    if (!modal) return;

    var barProgress = document.getElementById("reader-scroll-progress");
    var scrollBody = document.getElementById("reader-scroll-body");
    var badgeEl = document.getElementById("reader-badge");
    var deputyEl = document.getElementById("reader-deputy");
    var dateEl = document.getElementById("reader-date");
    var readTimeEl = document.getElementById("reader-readtime");
    var titleEl = document.getElementById("reader-title");
    var excerptEl = document.getElementById("reader-excerpt");
    var mediaEl = document.getElementById("reader-media");
    var mediaTagEl = document.getElementById("reader-media-tag");
    var mediaCaptionEl = document.getElementById("reader-media-caption");
    var pContainer = document.getElementById("reader-paragraphs");
    var pNodes = pContainer
      ? Array.prototype.slice.call(pContainer.querySelectorAll("[data-reader-p]"))
      : [];
    var ctaBox = document.getElementById("reader-cta-box");
    var ctaTitle = document.getElementById("reader-cta-title");
    var ctaLink = document.getElementById("reader-cta-link");
    var copyBtn = document.getElementById("reader-copy-link");

    var currentArticleId = "";

    function openArticle(sourceEl) {
      var ds = sourceEl.dataset;
      currentArticleId = ds.id || "";

      if (badgeEl) badgeEl.textContent = ds.category || "خبر";
      if (deputyEl) deputyEl.textContent = ds.deputyName || "";
      if (dateEl) dateEl.textContent = ds.date || "";
      if (readTimeEl) readTimeEl.textContent = ds.readTime || "۳ دقیقه مطالعه";
      if (titleEl) titleEl.textContent = ds.title || "";
      if (excerptEl) excerptEl.textContent = ds.excerpt || "";
      if (mediaTagEl) mediaTagEl.textContent = ds.category || "گزارش تصویری";
      if (mediaCaptionEl) mediaCaptionEl.textContent = ds.mediaCaption || ds.title || "";

      if (mediaEl) {
        mediaEl.className = "arch-frame reader-media arch-frame--" + (ds.tone || "media");
      }

      var parts = (ds.body || ds.excerpt || "").split("||").map(function (s) {
        return s.trim();
      }).filter(Boolean);

      pNodes.forEach(function (node, idx) {
        if (idx < parts.length) {
          node.textContent = parts[idx];
          node.hidden = false;
        } else {
          node.textContent = "";
          node.hidden = true;
        }
      });

      if (ctaBox && ctaTitle && ctaLink) {
        if (ds.ctaHref) {
          ctaBox.hidden = false;
          ctaTitle.textContent = ds.ctaLabel || "تکمیل فرم یا ثبت‌نام مرتبط";
          ctaLink.setAttribute("href", ds.ctaHref);
        } else {
          ctaBox.hidden = true;
        }
      }

      if (scrollBody) scrollBody.scrollTop = 0;
      if (barProgress) barProgress.style.transform = "scaleX(0)";
      if (Core) Core.openModal("article-reader-modal");
    }

    document.querySelectorAll("[data-article-trigger]").forEach(function (el) {
      el.addEventListener("click", function () {
        openArticle(el);
      });
      el.addEventListener("keydown", function (e) {
        if (e.key === "Enter" || e.key === " ") {
          e.preventDefault();
          openArticle(el);
        }
      });
    });

    if (scrollBody && barProgress) {
      scrollBody.addEventListener("scroll", function () {
        var max = Math.max(1, scrollBody.scrollHeight - scrollBody.clientHeight);
        var ratio = Math.min(1, Math.max(0, scrollBody.scrollTop / max));
        barProgress.style.transform = "scaleX(" + ratio.toFixed(4) + ")";
      }, { passive: true });
    }

    if (copyBtn) {
      copyBtn.addEventListener("click", function () {
        var url = window.location.origin + window.location.pathname.replace(/[^/]*$/, "news.html");
        if (currentArticleId) url += "?article=" + encodeURIComponent(currentArticleId);
        if (navigator.clipboard && navigator.clipboard.writeText) {
          navigator.clipboard.writeText(url).then(function () {
            if (Core) Core.showToast("لینک خبر در حافظه کپی شد.");
          }).catch(function () {
            if (Core) Core.showToast("امکان کپی خودکار لینک نبود.");
          });
        } else if (Core) {
          Core.showToast("آدرس خبر: " + url);
        }
      });
    }

    window.BasijNav = window.BasijNav || {};
    window.BasijNav.openArticle = openArticle;
  }

  function initNavigation() {
    initHeaderScroll();
    initMegaMenu();
    initMobileDrawer();
    initQuickSearch();
    initArticleReader();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initNavigation);
  } else {
    initNavigation();
  }
})();
