/* ==========================================================================
   Basij Isfahan MPA — Home Page Controller
   Spotlight slider, urgent ticker, news bento filter tabs, deputies stage.
   ========================================================================== */
(function () {
  "use strict";

  function initSpotlightSlider() {
    var root = document.getElementById("spotlight-slider");
    if (!root) return;
    var slides = Array.prototype.slice.call(root.querySelectorAll(".spotlight-slide"));
    var dots = Array.prototype.slice.call(root.querySelectorAll(".spotlight-dot"));
    var prevBtn = document.getElementById("spotlight-prev");
    var nextBtn = document.getElementById("spotlight-next");
    if (slides.length < 2) return;

    var current = 0;
    var timer = null;

    function show(idx) {
      current = (idx + slides.length) % slides.length;
      slides.forEach(function (s, i) {
        s.classList.toggle("is-active", i === current);
      });
      dots.forEach(function (d, i) {
        d.classList.toggle("is-active", i === current);
        d.setAttribute("aria-selected", i === current ? "true" : "false");
      });
    }

    function restart() {
      if (timer) window.clearInterval(timer);
      timer = window.setInterval(function () {
        show(current + 1);
      }, 6500);
    }

    if (prevBtn) prevBtn.addEventListener("click", function () { show(current - 1); restart(); });
    if (nextBtn) nextBtn.addEventListener("click", function () { show(current + 1); restart(); });
    dots.forEach(function (dot, i) {
      dot.addEventListener("click", function () { show(i); restart(); });
    });

    show(0);
    restart();
  }

  function initUrgentTicker() {
    var ticker = document.getElementById("urgent-ticker");
    if (!ticker) return;
    var items = Array.prototype.slice.call(ticker.querySelectorAll(".urgent-item"));
    var prevBtn = document.getElementById("urgent-prev");
    var nextBtn = document.getElementById("urgent-next");
    var pauseBtn = document.getElementById("urgent-pause");
    if (items.length < 2) return;

    var current = 0;
    var paused = false;

    function show(idx) {
      current = (idx + items.length) % items.length;
      items.forEach(function (el, i) {
        el.classList.toggle("is-active", i === current);
      });
    }

    window.setInterval(function () {
      if (!paused) show(current + 1);
    }, 5000);

    if (prevBtn) prevBtn.addEventListener("click", function () { show(current - 1); });
    if (nextBtn) nextBtn.addEventListener("click", function () { show(current + 1); });
    if (pauseBtn) {
      pauseBtn.addEventListener("click", function () {
        paused = !paused;
        pauseBtn.setAttribute("aria-pressed", paused ? "true" : "false");
        pauseBtn.textContent = paused ? "پخش" : "توقف";
      });
    }
  }

  function initNewsBentoTabs() {
    var tabWrap = document.getElementById("home-news-tabs");
    var grid = document.getElementById("home-news-grid");
    if (!tabWrap || !grid) return;

    var tabs = Array.prototype.slice.call(tabWrap.querySelectorAll("[data-news-tab]"));
    var cards = Array.prototype.slice.call(grid.querySelectorAll("[data-news-cat]"));

    tabs.forEach(function (tab) {
      tab.addEventListener("click", function () {
        var cat = tab.getAttribute("data-news-tab") || "all";
        tabs.forEach(function (t) {
          var active = t === tab;
          t.classList.toggle("is-active", active);
          t.setAttribute("aria-selected", active ? "true" : "false");
        });
        cards.forEach(function (card) {
          var cardCat = card.getAttribute("data-news-cat") || "";
          card.hidden = !(cat === "all" || cardCat === cat);
        });
      });
    });
  }

  function initDeputiesStage() {
    var triggers = Array.prototype.slice.call(
      document.querySelectorAll("[data-select-unit]")
    );
    var panels = Array.prototype.slice.call(
      document.querySelectorAll("[data-unit-panel]")
    );
    if (!triggers.length || !panels.length) return;

    function select(unitId) {
      triggers.forEach(function (btn) {
        var active = btn.getAttribute("data-select-unit") === unitId;
        btn.classList.toggle("is-active", active);
        btn.setAttribute("aria-selected", active ? "true" : "false");
      });
      panels.forEach(function (panel) {
        panel.classList.toggle("is-active", panel.getAttribute("data-unit-panel") === unitId);
      });
    }

    triggers.forEach(function (btn) {
      btn.addEventListener("click", function () {
        select(btn.getAttribute("data-select-unit") || "media");
      });
    });
  }

  function initHome() {
    initSpotlightSlider();
    initUrgentTicker();
    initNewsBentoTabs();
    initDeputiesStage();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initHome);
  } else {
    initHome();
  }
})();
