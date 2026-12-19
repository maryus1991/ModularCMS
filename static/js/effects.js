/* ==========================================================================
   Basij Isfahan MPA — Motion & Atmospheric Effects Controller
   PenCursor, OpeningCurtain (reversible scroll expansion), Tilt3DCard,
   MagneticButton, ScrollReveal, KineticHeading, AnimatedCounter,
   RotatingPhraseSlot, and Interactive Si-o-se-pol Footer Glow.
   ========================================================================== */
(function () {
  "use strict";

  var prefersReducedMotion =
    window.matchMedia &&
    window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  function initPenCursor() {
    var cursor = document.getElementById("pen-cursor");
    if (!cursor) return;
    var isFine =
      window.matchMedia &&
      window.matchMedia("(pointer: fine) and (min-width: 1024px)").matches;
    if (!isFine || prefersReducedMotion) return;

    var x = -100;
    var y = -100;
    var tx = -100;
    var ty = -100;
    var raf = null;

    document.body.classList.add("has-pen-cursor");

    function tick() {
      x += (tx - x) * 0.24;
      y += (ty - y) * 0.24;
      cursor.style.transform =
        "translate3d(" + x.toFixed(1) + "px," + y.toFixed(1) + "px,0)";
      raf = window.requestAnimationFrame(tick);
    }

    document.addEventListener(
      "pointermove",
      function (e) {
        tx = e.clientX;
        ty = e.clientY;
        cursor.classList.add("is-visible");
        var interactive =
          e.target && e.target.closest &&
          e.target.closest("a, button, input, select, textarea, [role='button'], .news-card, .archive-card, .martyr-card");
        cursor.classList.toggle("is-hovering", Boolean(interactive));
      },
      { passive: true }
    );

    document.addEventListener("pointerdown", function () {
      cursor.classList.add("is-pressed");
    });

    document.addEventListener("pointerup", function () {
      cursor.classList.remove("is-pressed");
    });

    document.addEventListener("pointerleave", function () {
      cursor.classList.remove("is-visible");
    });

    tick();
    window.addEventListener("pagehide", function () {
      if (raf) window.cancelAnimationFrame(raf);
    });
  }

  function initOpeningCurtain() {
    var spacer = document.getElementById("opening-curtain-spacer");
    var stage = document.getElementById("opening-stage");
    if (!spacer || !stage) return;

    var layer1 = document.getElementById("opening-layer1");
    var portal = document.getElementById("opening-layer2-portal");
    var preview = document.getElementById("opening-layer2-preview");
    var cue = document.getElementById("opening-scroll-cue");
    var header = document.getElementById("site-header");
    var dock = document.getElementById("mobile-dock");
    var replayBtn = document.getElementById("replay-opening-btn");
    var enterBtn = document.getElementById("opening-enter-btn");

    function updateChrome(revealed) {
      if (header) header.classList.toggle("is-hidden-opening", !revealed);
      if (dock) dock.classList.toggle("is-hidden-opening", !revealed);
    }

    function updateCurtain() {
      var rect = spacer.getBoundingClientRect();
      var scrollable = Math.max(1, spacer.offsetHeight - window.innerHeight);
      var raw = Math.min(1, Math.max(0, -rect.top / scrollable));
      var isDesktop = window.innerWidth >= 1024;

      if (prefersReducedMotion) {
        updateChrome(true);
        if (cue) cue.style.opacity = "0";
        return;
      }

      if (layer1) {
        var fadeOut = Math.min(1, raw * 1.85);
        layer1.style.opacity = String((1 - fadeOut * 0.92).toFixed(3));
        layer1.style.transform =
          "translate3d(0," + (-raw * 52).toFixed(1) + "px,0) scale(" + (1 - raw * 0.06).toFixed(3) + ")";
      }

      if (cue) {
        cue.style.opacity = raw > 0.08 ? "0" : "1";
      }

      if (portal && isDesktop) {
        var p = Math.min(1, Math.max(0, (raw - 0.14) / 0.72));
        var eased = 1 - Math.pow(1 - p, 3);
        var topPct = (38 * (1 - eased)).toFixed(2);
        var sidePct = (34 * (1 - eased)).toFixed(2);
        var radPx = (28 * (1 - eased)).toFixed(1);
        portal.style.opacity = p > 0.02 ? String(Math.min(1, p * 2.2).toFixed(3)) : "0";
        portal.style.clipPath =
          "inset(" + topPct + "% " + sidePct + "% " + topPct + "% " + sidePct + "% round " + radPx + "px)";
        portal.classList.toggle("is-active", p > 0.85);

        if (preview) {
          var prevP = Math.min(1, Math.max(0, (p - 0.38) / 0.55));
          preview.style.opacity = String(prevP.toFixed(3));
          preview.style.transform = "translate3d(0," + ((1 - prevP) * 24).toFixed(1) + "px,0)";
        }
      }

      updateChrome(raw > (isDesktop ? 0.62 : 0.38));
    }

    stage.addEventListener(
      "pointermove",
      function (e) {
        var px = (e.clientX / Math.max(1, window.innerWidth) - 0.5) * 2;
        var py = (e.clientY / Math.max(1, window.innerHeight) - 0.5) * 2;
        stage.style.setProperty("--px", px.toFixed(3));
        stage.style.setProperty("--py", py.toFixed(3));
      },
      { passive: true }
    );

    if (enterBtn) {
      enterBtn.addEventListener("click", function () {
        var hero = document.getElementById("home-hero-section");
        if (hero) {
          hero.scrollIntoView({ behavior: "smooth" });
        }
      });
    }

    if (replayBtn) {
      replayBtn.addEventListener("click", function () {
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
    }

    window.addEventListener("scroll", updateCurtain, { passive: true });
    window.addEventListener("resize", updateCurtain, { passive: true });

    if (window.location.search.indexOf("skipIntro=1") !== -1) {
      var hero = document.getElementById("home-hero-section");
      if (hero) {
        window.scrollTo(0, hero.offsetTop);
      }
    }

    updateCurtain();
  }

  function initTilt3DCards() {
    if (prefersReducedMotion) return;
    var cards = document.querySelectorAll("[data-tilt-card]");
    cards.forEach(function (card) {
      card.addEventListener("pointermove", function (e) {
        var rect = card.getBoundingClientRect();
        var x = (e.clientX - rect.left) / Math.max(1, rect.width) - 0.5;
        var y = (e.clientY - rect.top) / Math.max(1, rect.height) - 0.5;
        card.style.transform =
          "perspective(900px) rotateX(" + (-y * 5).toFixed(2) + "deg) rotateY(" + (x * 6).toFixed(2) + "deg) translateY(-2px)";
      });
      card.addEventListener("pointerleave", function () {
        card.style.transform = "";
      });
    });
  }

  function initMagneticButtons() {
    if (prefersReducedMotion) return;
    document.querySelectorAll("[data-magnetic]").forEach(function (btn) {
      btn.addEventListener("pointermove", function (e) {
        var rect = btn.getBoundingClientRect();
        var dx = (e.clientX - (rect.left + rect.width / 2)) * 0.16;
        var dy = (e.clientY - (rect.top + rect.height / 2)) * 0.16;
        btn.style.transform =
          "translate3d(" + dx.toFixed(1) + "px," + dy.toFixed(1) + "px,0)";
      });
      btn.addEventListener("pointerleave", function () {
        btn.style.transform = "";
      });
    });
  }

  function initScrollReveal() {
    var targets = document.querySelectorAll("[data-reveal], .kinetic-heading");
    if (!targets.length) return;

    if (prefersReducedMotion || !("IntersectionObserver" in window)) {
      targets.forEach(function (el) {
        el.classList.add("is-revealed");
      });
      return;
    }

    var io = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-revealed");
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.12 }
    );

    targets.forEach(function (el) {
      io.observe(el);
    });
  }

  function initAnimatedCounters() {
    var Core = window.BasijCore;
    var counters = document.querySelectorAll("[data-counter-target]");
    if (!counters.length) return;

    function runCounter(el) {
      var target = Number(el.getAttribute("data-counter-target") || "0");
      var suffix = el.getAttribute("data-counter-suffix") || "";
      if (prefersReducedMotion) {
        el.textContent = (Core ? Core.toPersianDigits(target) : String(target)) + suffix;
        return;
      }
      var start = performance.now();
      var duration = 950;
      function frame(now) {
        var t = Math.min(1, (now - start) / duration);
        var eased = 1 - Math.pow(1 - t, 3);
        var val = Math.round(target * eased);
        el.textContent = (Core ? Core.toPersianDigits(val) : String(val)) + suffix;
        if (t < 1) window.requestAnimationFrame(frame);
      }
      window.requestAnimationFrame(frame);
    }

    if (!("IntersectionObserver" in window)) {
      counters.forEach(runCounter);
      return;
    }

    var io = new IntersectionObserver(
      function (entries) {
        entries.forEach(function (entry) {
          if (entry.isIntersecting) {
            runCounter(entry.target);
            io.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.25 }
    );
    counters.forEach(function (el) { io.observe(el); });
  }

  function initRotatingPhrase() {
    var slot = document.getElementById("rotating-phrase-slot");
    if (!slot) return;
    var raw = slot.getAttribute("data-phrases") || "";
    var phrases = raw.split("|").map(function (p) { return p.trim(); }).filter(Boolean);
    if (phrases.length < 2) return;

    var idx = 0;
    window.setInterval(function () {
      idx = (idx + 1) % phrases.length;
      slot.classList.add("is-swapping");
      window.setTimeout(function () {
        slot.textContent = phrases[idx];
        slot.classList.remove("is-swapping");
      }, 220);
    }, 3400);
  }

  function initFooterBridgeGlow() {
    var bridges = document.querySelectorAll(".si-o-se-pol");
    bridges.forEach(function (bridge) {
      bridge.addEventListener(
        "pointermove",
        function (e) {
          var rect = bridge.getBoundingClientRect();
          var x = e.clientX - rect.left;
          var y = e.clientY - rect.top;
          bridge.style.setProperty("--mx", x.toFixed(1) + "px");
          bridge.style.setProperty("--my", y.toFixed(1) + "px");
        },
        { passive: true }
      );
      bridge.addEventListener("pointerleave", function () {
        bridge.style.setProperty("--mx", "-420px");
        bridge.style.setProperty("--my", "-420px");
      });
    });
  }

  function initEffects() {
    initPenCursor();
    initOpeningCurtain();
    initTilt3DCards();
    initMagneticButtons();
    initScrollReveal();
    initAnimatedCounters();
    initRotatingPhrase();
    initFooterBridgeGlow();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initEffects);
  } else {
    initEffects();
  }
})();
