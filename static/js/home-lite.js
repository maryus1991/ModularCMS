(() => {
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)");
  const fine = window.matchMedia("(hover: hover) and (pointer: fine)");
  const stage = document.getElementById("home-intro-stage");
  const hero = document.getElementById("home-hero");
  let introEndY = 0;

  // Apply CSS custom property lengths for reveal underlines.
  document.querySelectorAll("[data-line]").forEach((el) => {
    const val = Number(el.dataset.line);
    if (val > 0) el.style.setProperty("--line", `${val}px`);
  });

  // 1) Opening intro scroll expansion stage.
  if (stage && hero) {
    let current = 0;
    let target = 0;
    let frame = 0;
    let range = 1;
    let stageTop = 0;
    let viewportH = window.innerHeight;
    let mx = 0.5;
    let my = 0.5;
    let tx = 0.5;
    let ty = 0.5;
    let lastP = null;
    let lastMx = null;
    let lastMy = null;
    let lastOpening = null;
    let lastExpanded = null;
    let lastEntered = null;
    const clamp = (n) => Math.min(1, Math.max(0, n));
    const introFace = stage.querySelector(".intro-face");
    const mini = stage.querySelector(".mini");
    const headerWrap = document.getElementById("header");
    const dockWrap = document.getElementById("dock");
    const useDesktopEffects = () => fine.matches && !reduced.matches && window.innerWidth >= 1024;

    const paint = () => {
      const p = current;
      // Scope intro CSS vars to #home-intro-stage instead of :root to avoid full-DOM style recalcs.
      if (p !== lastP) {
        lastP = p;
        stage.style.setProperty("--intro-p", p);
      }
      if (useDesktopEffects()) {
        if (mx !== lastMx) {
          lastMx = mx;
          stage.style.setProperty("--mx", mx);
        }
        if (my !== lastMy) {
          lastMy = my;
          stage.style.setProperty("--my", my);
        }
      }
      const isOpening = p < 0.75;
      const isExpanded = p === 1;
      const isEntered = p > 0.5;
      if (isOpening !== lastOpening) {
        lastOpening = isOpening;
        document.body.classList.toggle("opening", isOpening);
        if (headerWrap) headerWrap.inert = isOpening;
        if (dockWrap) dockWrap.inert = isOpening;
      }
      if (isExpanded !== lastExpanded) {
        lastExpanded = isExpanded;
        document.body.classList.toggle("expanded", isExpanded);
      }
      if (isEntered !== lastEntered) {
        lastEntered = isEntered;
        document.body.classList.toggle("entered", isEntered);
        if (introFace) introFace.inert = isEntered;
        if (mini) mini.inert = isEntered;
        hero.inert = !isEntered;
      }
    };

    const tick = () => {
      if (useDesktopEffects()) {
        current += (target - current) * 0.12;
        mx += (tx - mx) * 0.1;
        my += (ty - my) * 0.1;
        if (Math.abs(target - current) < 0.001) current = target;
        if (Math.abs(tx - mx) < 0.001) mx = tx;
        if (Math.abs(ty - my) < 0.001) my = ty;
        paint();
        frame = current !== target || mx !== tx || my !== ty ? requestAnimationFrame(tick) : 0;
      } else {
        // Track native touch/mobile scroll 1:1 with zero trailing rAF lerp lag.
        frame = 0;
        current = target;
        paint();
      }
    };

    const schedule = () => {
      if (reduced.matches) {
        current = target;
        mx = tx;
        my = ty;
        paint();
        return;
      }
      if (!frame) frame = requestAnimationFrame(tick);
    };

    const scrollStage = () => {
      const y = window.scrollY;
      const nextTarget = clamp((y - stageTop) / range);
      let snapped = false;
      if (y >= range + viewportH * 0.45 && current !== 1) {
        current = 1;
        snapped = true;
      }
      if (!snapped && nextTarget === target && current === target && mx === tx && my === ty) return;
      target = nextTarget;
      schedule();
    };

    const measure = () => {
      const h = stage.firstElementChild.offsetHeight;
      const heroH = hero.offsetHeight;
      viewportH = h;
      stageTop = stage.offsetTop;
      introEndY = stageTop + stage.offsetHeight + heroH;
      stage.style.setProperty("--page-w", `${stage.clientWidth}px`);
      range = Math.max(1, stage.offsetHeight - h);
      stage.style.setProperty("--extra", `${heroH - h}px`);
      scrollStage();
    };

    const enter = () => {
      window.scrollTo({
        top: range + stageTop,
        behavior: reduced.matches ? "instant" : "smooth",
      });
    };

    const skipHashes = new Set([
      "#home-hero",
      "#urgent-strip",
      "#news-showcase",
      "#deputies-showcase",
      "#events-showcase",
      "#forms-showcase",
    ]);

    const restoreHash = () => {
      if (skipHashes.has(location.hash)) {
        current = 1;
        target = 1;
        paint();
        if (location.hash === "#home-hero") {
          window.scrollTo({ top: range + stageTop, behavior: "instant" });
        }
      }
    };

    paint();
    measure();
    if ("ResizeObserver" in window) new ResizeObserver(measure).observe(hero);
    window.addEventListener("resize", measure, { passive: true });
    window.addEventListener("scroll", scrollStage, { passive: true });
    stage.addEventListener("click", (e) => {
      if (e.target.closest("[data-enter]")) enter();
    });
    stage.addEventListener(
      "pointermove",
      (e) => {
        if (!useDesktopEffects() || e.pointerType === "touch" || current === 1) {
          return;
        }
        tx = clamp(e.clientX / window.innerWidth);
        ty = clamp(e.clientY / window.innerHeight);
        schedule();
      },
      { passive: true },
    );
    stage.addEventListener("pointerleave", () => {
      if (!useDesktopEffects()) return;
      tx = 0.5;
      ty = 0.5;
      schedule();
    });

    const title = document.getElementById("opening-title");
    if (title) {
      let lastSweep = -1000;
      const shimmer = () => {
        if (reduced.matches || performance.now() - lastSweep < 400) return;
        lastSweep = performance.now();
        title.classList.remove("is-shimmering");
        void title.offsetWidth;
        title.classList.add("is-shimmering");
      };
      ["mouseenter", "click", "touchstart"].forEach((ev) =>
        title.addEventListener(ev, shimmer, { passive: true }),
      );
      title.addEventListener("animationend", () => title.classList.remove("is-shimmering"));
    }

    restoreHash();
    window.addEventListener("hashchange", restoreHash);
  }

  // 2) Hero rotating phrase.
  const phraseEl = document.getElementById("hero-phrase");
  if (phraseEl) {
    const phrases = [
      "جهاد تبیین و رسانه",
      "رشد و کادرسازی تشکیلاتی",
      "سیاست‌ورزی و مطالبه‌گری",
      "خدمت جهادی و فرهنگی",
    ];
    let pIdx = 0;
    window.setInterval(() => {
      if (document.hidden || reduced.matches || document.body.classList.contains("opening")) return;
      if (introEndY && window.scrollY > introEndY) return;
      pIdx = (pIdx + 1) % phrases.length;
      phraseEl.classList.remove("flip-phrase");
      void phraseEl.offsetWidth;
      phraseEl.textContent = phrases[pIdx];
      phraseEl.classList.add("flip-phrase");
    }, 3000);
  }

  // 3) Hero spotlight slider over SSR-rendered slides.
  const heroSlider = document.querySelector("[data-hero-slider]");
  if (heroSlider) {
    const slides = Array.from(heroSlider.querySelectorAll("[data-hero-slide]"));
    if (slides.length > 1) {
      let sIdx = 0;
      const showSlide = (next) => {
        sIdx = (next + slides.length) % slides.length;
        slides.forEach((el, i) => el.classList.toggle("hidden", i !== sIdx));
      };
      heroSlider.addEventListener("click", (e) => {
        if (e.target.closest("[data-hero-prev]")) showSlide(sIdx - 1);
        else if (e.target.closest("[data-hero-next]")) showSlide(sIdx + 1);
      });
    }
  }

  // 4) Latest news ticker strip over SSR items.
  const ticker = document.querySelector("[data-ticker]");
  if (ticker) {
    const items = Array.from(ticker.querySelectorAll("[data-ticker-item]"));
    if (items.length > 1) {
      let tIdx = 0;
      let paused = false;
      const showItem = (next) => {
        tIdx = (next + items.length) % items.length;
        items.forEach((el, i) => el.classList.toggle("hidden", i !== tIdx));
      };
      ticker.addEventListener("click", (e) => {
        if (e.target.closest("[data-ticker-prev]")) showItem(tIdx - 1);
        else if (e.target.closest("[data-ticker-next]")) showItem(tIdx + 1);
      });
      ticker.addEventListener("mouseenter", () => { paused = true; });
      ticker.addEventListener("mouseleave", () => { paused = false; });
      ticker.addEventListener("focusin", () => { paused = true; });
      ticker.addEventListener("focusout", () => { paused = false; });
      let tickerVisible = true;
      if ("IntersectionObserver" in window) {
        new IntersectionObserver((entries) => {
          tickerVisible = entries[0].isIntersecting;
        }).observe(ticker);
      }
      window.setInterval(() => {
        if (!paused && tickerVisible && !document.hidden && !reduced.matches && !document.body.classList.contains("opening")) {
          showItem(tIdx + 1);
        }
      }, 5200);
    }
  }

  // 5) News category filter tabs over SSR-rendered cards.
  const newsRoot = document.querySelector("[data-news-filter-root]");
  if (newsRoot) {
    const tabs = Array.from(newsRoot.querySelectorAll("[data-news-tab]"));
    const cards = Array.from(newsRoot.querySelectorAll("[data-news-card]"));
    const headlineWrap = newsRoot.querySelector("[data-news-headline-wrap]");
    const gridWrap = newsRoot.querySelector("[data-news-grid]");

    const applyFilter = (cat) => {
      tabs.forEach((tab) => {
        const active = tab.dataset.newsTab === cat;
        tab.setAttribute("aria-selected", String(active));
        tab.classList.toggle("text-white", active);
        tab.classList.toggle("text-slate-300", !active);
        tab.classList.toggle("hover:text-white", !active);
        const bg = tab.querySelector("[data-news-tab-bg]");
        if (bg) bg.classList.toggle("hidden", !active);
      });

      if (cat === "all") {
        cards.forEach((card) => {
          card.classList.toggle("hidden", card.dataset.defaultVisible !== "1");
        });
        if (gridWrap) {
          gridWrap.classList.remove("lg:col-span-12", "lg:grid-cols-3");
          gridWrap.classList.add("lg:col-span-6", "sm:grid-cols-2");
        }
        return;
      }

      let shown = 0;
      cards.forEach((card) => {
        const match = card.dataset.cat === cat && shown < 5;
        card.classList.toggle("hidden", !match);
        if (match) shown += 1;
      });
      if (gridWrap && headlineWrap) {
        const headlineHidden = headlineWrap.classList.contains("hidden");
        gridWrap.classList.toggle("lg:col-span-12", headlineHidden);
        gridWrap.classList.toggle("lg:grid-cols-3", headlineHidden);
        gridWrap.classList.toggle("lg:col-span-6", !headlineHidden);
      }
    };

    tabs.forEach((tab) => tab.addEventListener("click", () => applyFilter(tab.dataset.newsTab)));
  }

  // 6) Departments showcase tab switching (desktop + mobile).
  const deptRoot = document.querySelector("[data-dept-root]");
  if (deptRoot) {
    const deskTabs = Array.from(deptRoot.querySelectorAll("[data-dept-tab]"));
    const deskPanels = Array.from(deptRoot.querySelectorAll("[data-dept-panel]"));
    const mobTabs = Array.from(deptRoot.querySelectorAll("[data-dept-mobile-tab]"));
    const mobPanels = Array.from(deptRoot.querySelectorAll("[data-dept-mobile-panel]"));

    const selectDept = (pk) => {
      deskTabs.forEach((btn) => {
        const active = btn.dataset.deptTab === pk;
        btn.setAttribute("aria-selected", String(active));
        btn.classList.toggle("bg-white/[0.09]", active);
        btn.classList.toggle("hover:bg-white/[0.04]", !active);
        const bar = btn.querySelector("[data-dept-bar]");
        if (bar) bar.classList.toggle("hidden", !active);
        const num = btn.querySelector("[data-dept-num]");
        if (num) {
          num.classList.toggle("text-[#D5BC91]", active);
          num.classList.toggle("text-slate-400", !active);
        }
      });
      deskPanels.forEach((p) => p.classList.toggle("hidden", p.dataset.deptPanel !== pk));
      mobTabs.forEach((btn) => {
        const active = btn.dataset.deptMobileTab === pk;
        btn.setAttribute("aria-pressed", String(active));
        btn.classList.toggle("border-[#34D399]/55", active);
        btn.classList.toggle("bg-[#236535]/55", active);
        btn.classList.toggle("text-white", active);
        btn.classList.toggle("border-white/15", !active);
        btn.classList.toggle("bg-white/[0.06]", !active);
        btn.classList.toggle("text-slate-300", !active);
      });
      mobPanels.forEach((p) => p.classList.toggle("hidden", p.dataset.deptMobilePanel !== pk));
    };

    deskTabs.forEach((btn) => btn.addEventListener("click", () => selectDept(btn.dataset.deptTab)));
    mobTabs.forEach((btn) => btn.addEventListener("click", () => selectDept(btn.dataset.deptMobileTab)));
  }

  // 7) Subtle pointer tilt/magnetic effects on fine-pointer desktop devices only.
  if (fine.matches && !reduced.matches) {
    document.querySelectorAll("[data-tilt],[data-magnet]").forEach((el) => {
      const tilt = Number(el.dataset.tilt);
      const strength = Number(el.dataset.magnet);
      el.addEventListener("pointermove", (e) => {
        if (e.pointerType === "touch") return;
        const box = el.getBoundingClientRect();
        const x = (e.clientX - box.left) / box.width;
        const y = (e.clientY - box.top) / box.height;
        if (tilt) {
          el.style.setProperty("--rx", `${(1 - y * 2) * tilt}deg`);
          el.style.setProperty("--ry", `${(x * 2 - 1) * tilt}deg`);
          el.style.setProperty("--gx", `${100 * x}%`);
          el.style.setProperty("--gy", `${100 * y}%`);
        } else if (strength) {
          el.style.setProperty("--dx", `${(x - 0.5) * box.width * strength}px`);
          el.style.setProperty("--dy", `${(y - 0.5) * box.height * strength}px`);
        }
      });
      el.addEventListener("pointerleave", () => {
        ["--rx", "--ry", "--dx", "--dy", "--gx", "--gy"].forEach((p) => el.style.removeProperty(p));
      });
    });
  }
})();
