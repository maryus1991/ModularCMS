(() => {
  const NEWS_TABS = ["همه", "اخبار تشکیلاتی", "اطلاعیه‌ها", "بیانیه‌ها", "گزارش رویدادها"];
  const HERO_PHRASES = [
    "جهاد تبیین و رسانه",
    "رشد و کادرسازی تشکیلاتی",
    "سیاست‌ورزی و مطالبه‌گری",
    "خدمت جهادی و فرهنگی",
  ];
  function HomeView({ news, deputies, forms, onNavigate, onSelectArticle }) {
    const featuredSlides = (() => {
      const f = news.filter((n) => n.featured);
      return (f.length >= 3 ? f : news).slice(0, 3);
    })();
    const urgentItems = (() => news.filter((n) => n.urgent))();
    const slideIdx = initial("page", "slideIdx", 0);
    const setSlideIdx = change("page", "slideIdx");
    const urgentIdx = initial("page", "urgentIdx", 0);
    const setUrgentIdx = change("page", "urgentIdx");
    const urgentPaused = initial("page", "urgentPaused", false);
    const setUrgentPaused = change("page", "urgentPaused");
    const activeTab = initial("page", "activeTab", "همه");
    const setActiveTab = change("page", "activeTab");
    const activeUnitIdx = initial("page", "activeUnitIdx", 0);
    const setActiveUnitIdx = change("page", "activeUnitIdx");
    const activeSlide = featuredSlides[slideIdx] ?? featuredSlides[0];
    const activeSlideDeputy = deputies.find((d) => d.slug === activeSlide?.deputySlug);
    const activeUrgent = urgentItems[urgentIdx % Math.max(1, urgentItems.length)];
    const filteredNews = (() => {
      const list = activeTab === "همه" ? news : news.filter((item) => item.category === activeTab);
      return list.slice(0, 5);
    })();
    const isCongressActive = activeUnitIdx === deputies.length;
    const activeDeputy = deputies[Math.min(activeUnitIdx, deputies.length - 1)] ?? deputies[0];
    const activeDeputyLatestNews = (() =>
      isCongressActive ? void 0 : news.find((n) => n.deputySlug === activeDeputy?.slug))();
    const openForms = (() => forms.filter((f) => computePortalFormStatus(f) === "باز").slice(0, 4))();
    const stepSlide = (delta) => {
      setSlideIdx((prev) => (prev + delta + featuredSlides.length) % Math.max(1, featuredSlides.length));
    };
    const stepUrgent = (delta) => {
      if (urgentItems.length === 0) return;
      setUrgentIdx((prev) => (prev + delta + urgentItems.length) % urgentItems.length);
    };
    const featuredSpotlightCard = cloneBlock(
      "tpl-home-feature",
      [],
      [
        Tilt3DCard({
          maxTilt: 5,
          glareOpacity: 0.14,
          borderBeam: true,
          className: "group relative rounded-3xl",
          children: [
            cloneBlock(
              "tpl-home-spotlight",
              [],
              [
                [
                  activeSlide &&
                    cloneBlock(
                      "tpl-home-slide",
                      [
                        { identity: activeSlide.id },
                        { onClick: () => onSelectArticle(activeSlide) },
                        { onClick: () => stepSlide(-1) },
                        { onClick: () => stepSlide(1) },
                      ],
                      [
                        ArchMediaFrame({
                          label: activeSlide.aspectTag,
                          caption: "قالب گرافیکی آماده جایگزینی تصویر شاخص",
                          accent: activeSlideDeputy?.accentColor ?? "#3B3B85",
                          secondary: activeSlideDeputy?.secondaryColor ?? "#236535",
                          className: "h-[138px] w-full sm:h-[210px] lg:h-[245px]",
                        }),
                        activeSlideDeputy?.shortName ?? activeSlide.category,
                        formatJalaliShort(activeSlide.dateISO),
                        activeSlide.category,
                        toPersianDigits(activeSlide.readMinutes),
                        activeSlide.title,
                        activeSlide.excerpt,
                        ArrowLeft({
                          className: "h-4 w-4 transition-transform group-hover/btn:-translate-x-1",
                        }),
                        ChevronRight({ className: "h-4 w-4" }),
                        toPersianDigits(`0${slideIdx + 1}`),
                        toPersianDigits(`0${featuredSlides.length}`),
                        ChevronLeft({ className: "h-4 w-4" }),
                      ],
                    ),
                ],
              ],
            ),
          ],
        }),
      ],
    );
    const heroTextColumn = cloneBlock(
      "tpl-home-introduction",
      [],
      [
        RotatingPhraseSlot({ phrases: HERO_PHRASES, className: "font-extrabold text-[#34D399] shrink-0" }),
        MagneticButton({
          onClick: () => onNavigate({ name: "forms" }),
          className:
            "group inline-flex items-center justify-center gap-2 rounded-xl border border-white/20 bg-[linear-gradient(135deg,#3B3B85_0%,#236535_100%)] px-4 py-2.5 text-xs font-bold text-white shadow-[0_18px_40px_-14px_rgba(59,59,133,0.65)] whitespace-nowrap sm:h-12 sm:gap-2.5 sm:px-6 sm:text-sm",
          children: [
            cloneBlock("tpl-home-register-label"),
            ArrowLeft({
              className:
                "h-3.5 w-3.5 transition-transform duration-200 group-hover:-translate-x-1.5 sm:h-4 sm:w-4",
            }),
          ],
        }),
        MagneticButton({
          strength: 0.16,
          onClick: () => {
            const el = document.getElementById("deputies-showcase");
            el?.scrollIntoView({ behavior: "smooth", block: "start" });
          },
          className:
            "liquid-glass-card group inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-xs font-bold text-white transition-colors hover:border-white/30 hover:bg-white/[0.10] whitespace-nowrap sm:h-12 sm:px-6 sm:text-sm",
          children: [
            Layers({ className: "h-3.5 w-3.5 sm:h-4 sm:w-4" }),
            cloneBlock("tpl-home-deputies-label"),
          ],
        }),
        AnimatedCounter({ value: deputies.length, className: "font-black text-white" }),
        AnimatedCounter({ value: openForms.length, className: "font-black text-[#34D399]" }),
        AnimatedCounter({ value: news.length, className: "font-black text-[#7C82F8]" }),
      ],
    );
    return cloneBlock(
      "tpl-home-content",
      [
        { href: routeURL({ name: "news" }) },
        {
          onMouseEnter: () => setActiveUnitIdx(deputies.length),
          onFocus: () => setActiveUnitIdx(deputies.length),
          onClick: () => setActiveUnitIdx(deputies.length),
          class: `group relative flex flex-1 items-center justify-between gap-4 px-6 py-4 text-right transition-all duration-200 ${isCongressActive ? "bg-[#E1211C]/[0.12]" : "hover:bg-[#E1211C]/[0.06]"}`,
        },
        {
          onClick: () => setActiveUnitIdx(deputies.length),
          class: `inline-flex shrink-0 items-center gap-2 rounded-full border px-3.5 py-2 text-xs font-bold whitespace-nowrap transition-colors ${isCongressActive ? "border-[#E1211C]/55 bg-[#E1211C]/22 text-white" : "border-[#E1211C]/28 bg-[#E1211C]/[0.08] text-[#FCA5A5]"}`,
        },
        {
          class: `liquid-glass-dark rounded-2xl p-4 sm:p-5 ${isCongressActive ? "border-[#E1211C]/35" : ""}`,
        },
        { href: routeURL({ name: "fadaei" }) },
        { href: routeURL({ name: "forms" }) },
      ],
      [
        cloneBlock(
          "opening",
          [],
          [
            cloneBlock(
              "tpl-home-hero",
              [],
              [AmbientBrandBackground({}), heroTextColumn, featuredSpotlightCard],
            ),
          ],
        ),
        urgentItems.length > 0 &&
          activeUrgent &&
          cloneBlock(
            "tpl-home-urgent",
            [
              { onMouseEnter: () => setUrgentPaused(true), onMouseLeave: () => setUrgentPaused(false) },
              { href: routeURL({ name: "news", category: "اطلاعیه‌ها" }) },
            ],
            [
              [
                cloneBlock(
                  "tpl-home-urgent-item",
                  [{ identity: activeUrgent.id, onClick: () => onSelectArticle(activeUrgent) }],
                  [activeUrgent.title, formatJalaliShort(activeUrgent.dateISO)],
                ),
              ],
              urgentItems.length > 1 &&
                cloneBlock(
                  "tpl-home-urgent-controls",
                  [{ onClick: () => stepUrgent(-1) }, { onClick: () => stepUrgent(1) }],
                  [
                    ChevronRight({ className: "h-3.5 w-3.5" }),
                    toPersianDigits(`0${(urgentIdx % urgentItems.length) + 1}`),
                    toPersianDigits(`0${urgentItems.length}`),
                    ChevronLeft({ className: "h-3.5 w-3.5" }),
                  ],
                ),
              ArrowLeft({ className: "h-3.5 w-3.5 transition-transform group-hover:-translate-x-1" }),
            ],
          ),
        KineticHeading({
          className: "mt-1.5 text-[1.75rem] font-black sm:text-[2.15rem]",
          underlineWidth: 160,
          children: ["اخبار، بیانیه‌ها و اطلاعیه‌ها"],
        }),
        NEWS_TABS.map((tab) => {
          const isActive = activeTab === tab;
          return cloneBlock(
            "tpl-home-news-tab",
            [
              {
                identity: tab,
                "aria-selected": isActive,
                onClick: () => setActiveTab(tab),
                class: `relative rounded-lg px-3.5 py-2 text-[12.5px] font-semibold transition-colors whitespace-nowrap ${isActive ? "text-white" : "text-slate-300 hover:text-white"}`,
              },
            ],
            [isActive && cloneBlock("tpl-home-news-highlight"), tab],
          );
        }),
        filteredNews.length === 0
          ? cloneBlock("tpl-home-empty")
          : [
              filteredNews[0] &&
                ScrollReveal({
                  mode: "curtain",
                  className: "lg:col-span-6",
                  children: [
                    Tilt3DCard({
                      maxTilt: 5,
                      borderBeam: true,
                      className: "group h-full rounded-2xl",
                      children: [
                        cloneBlock(
                          "tpl-home-headline",
                          [{ onClick: () => onSelectArticle(filteredNews[0]) }],
                          [
                            ArchMediaFrame({
                              label: filteredNews[0].aspectTag,
                              accent: deputies.find((d) => d.slug === filteredNews[0].deputySlug)
                                ?.accentColor,
                              secondary: deputies.find((d) => d.slug === filteredNews[0].deputySlug)
                                ?.secondaryColor,
                              className: "h-[240px] w-full",
                            }),
                            filteredNews[0].category,
                            formatJalaliDate(filteredNews[0].dateISO),
                            toPersianDigits(filteredNews[0].readMinutes),
                            filteredNews[0].title,
                            filteredNews[0].excerpt,
                            ArrowLeft({
                              className: "h-4 w-4 transition-transform group-hover/link:-translate-x-1.5",
                            }),
                            filteredNews[0].linkedFormId &&
                              cloneBlock("tpl-home-linked-form", [
                                { href: routeURL({ name: "forms", formId: filteredNews[0].linkedFormId }) },
                              ]),
                          ],
                        ),
                      ],
                    }),
                  ],
                }),
              cloneBlock(
                "tpl-home-news-grid",
                [],
                [
                  filteredNews.slice(1, 5).map((item, idx) => {
                    const dep = deputies.find((d) => d.slug === item.deputySlug);
                    return ScrollReveal({
                      key: item.id,
                      delay: idx * 0.08,
                      className: "h-full",
                      children: [
                        Tilt3DCard({
                          maxTilt: 5,
                          borderBeam: true,
                          className: "group h-full rounded-2xl",
                          children: [
                            cloneBlock(
                              "tpl-home-story",
                              [
                                { accent: dep?.accentColor ?? "#7C82F8" },
                                { onClick: () => onSelectArticle(item) },
                              ],
                              [
                                item.category,
                                formatJalaliShort(item.dateISO),
                                item.title,
                                item.excerpt,
                                ArrowLeft({
                                  className:
                                    "h-3.5 w-3.5 transition-transform group-hover/link:-translate-x-1",
                                }),
                                Clock({ className: "h-3 w-3" }),
                                toPersianDigits(item.readMinutes),
                              ],
                            ),
                          ],
                        }),
                      ],
                    });
                  }),
                ],
              ),
            ],
        Newspaper({ className: "h-4 w-4" }),
        ArrowLeft({ className: "h-4 w-4 transition-transform group-hover:-translate-x-1.5" }),
        AmbientBrandBackground({}),
        BrandLogo({ className: "h-full w-auto object-contain" }),
        KineticHeading({
          center: true,
          className: "text-xl font-black sm:text-2xl lg:text-[2.3rem] text-center",
          underlineWidth: 155,
          children: ["معاونت‌ها و کنگره شهدا"],
        }),
        deputies.map((dep, idx) => {
          const isSelected = activeUnitIdx === idx;
          return cloneBlock(
            "tpl-home-unit",
            [
              {
                identity: dep.id,
                onMouseEnter: () => setActiveUnitIdx(idx),
                onFocus: () => setActiveUnitIdx(idx),
                onClick: () => setActiveUnitIdx(idx),
                class: `group relative flex flex-1 items-center justify-between gap-4 px-6 py-4 text-right transition-all duration-200 ${isSelected ? "bg-white/[0.09]" : "hover:bg-white/[0.05]"}`,
              },
              {
                class: `text-[13px] font-bold tabular-nums transition-colors ${isSelected ? "text-[#D5BC91]" : "text-slate-500"}`,
              },
              {
                class: `flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border transition-all duration-200 ${isSelected ? "border-white/35 bg-white/14 text-white" : "border-white/12 bg-white/[0.04] text-slate-300"}`,
                accent: dep.accentColor,
              },
            ],
            [
              isSelected && cloneBlock("tpl-home-highlight", [{ accent: dep.accentColor }]),
              dep.index,
              dep.name,
              dep.mission,
              DeputyIcon({ iconKey: dep.iconKey, className: "h-[18px] w-[18px]" }),
            ],
          );
        }),
        isCongressActive && cloneBlock("tpl-home-congress-highlight"),
        CONGRESS_INFO.badgeLabel,
        CONGRESS_INFO.title,
        TulipEmblem({ className: "h-5 w-5" }),
        Tilt3DCard({
          maxTilt: 5,
          borderBeam: true,
          className: "group relative h-full rounded-3xl",
          children: [
            cloneBlock(
              "tpl-home-unit-panel",
              [{ accent: isCongressActive ? "#E1211C" : activeDeputy.accentColor }],
              [
                [
                  isCongressActive
                    ? cloneBlock(
                        "tpl-home-congress",
                        [
                          { identity: "congress-preview" },
                          { href: routeURL({ name: "congress", tab: "martyrs" }) },
                        ],
                        [
                          TulipEmblem({ className: "h-8 w-8" }),
                          CONGRESS_INFO.badgeLabel,
                          CONGRESS_INFO.title,
                          CONGRESS_INFO.fullTitle,
                          CONGRESS_INFO.mission,
                          [
                            { tab: "martyrs", label: "شهدای دانشجومعلم" },
                            { tab: "about", label: "معرفی کنگره" },
                            { tab: "memorials", label: "یادواره و اجلاسیه" },
                          ].map((sub) =>
                            cloneBlock(
                              "tpl-home-congress-link",
                              [{ identity: sub.tab, href: routeURL({ name: "congress", tab: sub.tab }) }],
                              [sub.label],
                            ),
                          ),
                          ArrowLeft({ className: "h-4 w-4 transition-transform group-hover:-translate-x-1" }),
                        ],
                      )
                    : cloneBlock(
                        "tpl-home-deputy",
                        [
                          { identity: activeDeputy.id },
                          { accent: activeDeputy.accentColor },
                          { href: routeURL({ name: "deputy", slug: activeDeputy.slug }) },
                        ],
                        [
                          DeputyIcon({ iconKey: activeDeputy.iconKey, className: "h-7 w-7" }),
                          activeDeputy.index,
                          activeDeputy.name,
                          activeDeputy.description,
                          toPersianDigits(activeDeputy.activeCoursesCount),
                          toPersianDigits(activeDeputy.workingGroups.length),
                          toPersianDigits(activeDeputy.newsCount),
                          activeDeputy.slug === "scientific" &&
                            cloneBlock(
                              "tpl-home-arma-link",
                              [{ href: routeURL({ name: "course", courseId: "c-arma" }) }],
                              [
                                Sparkles({ className: "h-3.5 w-3.5" }),
                                ArrowLeft({ className: "h-3.5 w-3.5" }),
                              ],
                            ),
                          activeDeputyLatestNews &&
                            cloneBlock(
                              "tpl-home-latest",
                              [{ onClick: () => onSelectArticle(activeDeputyLatestNews) }],
                              [activeDeputyLatestNews.title],
                            ),
                          ArrowLeft({ className: "h-4 w-4 transition-transform group-hover:-translate-x-1" }),
                        ],
                      ),
                ],
              ],
            ),
          ],
        }),
        deputies.map((dep, idx) => {
          const selected = activeUnitIdx === idx;
          return cloneBlock(
            "tpl-home-mobile-unit",
            [
              {
                identity: dep.id,
                onClick: () => setActiveUnitIdx(idx),
                class: `inline-flex shrink-0 items-center gap-2 rounded-full border px-3.5 py-2 text-xs font-bold whitespace-nowrap transition-colors ${selected ? "border-white/35 bg-white/[0.14] text-white" : "border-white/12 bg-white/[0.04] text-slate-300"}`,
              },
            ],
            [DeputyIcon({ iconKey: dep.iconKey, className: "h-3.5 w-3.5" }), dep.shortName],
          );
        }),
        TulipEmblem({ className: "h-3.5 w-3.5" }),
        CONGRESS_INFO.title,
        isCongressActive
          ? cloneBlock(
              "tpl-home-mobile-congress",
              [{ href: routeURL({ name: "congress", tab: "martyrs" }) }],
              [
                TulipEmblem({ className: "h-5 w-5" }),
                CONGRESS_INFO.badgeLabel,
                CONGRESS_INFO.title,
                CONGRESS_INFO.mission,
                ArrowLeft({ className: "h-4 w-4" }),
              ],
            )
          : cloneBlock(
              "tpl-home-mobile-deputy",
              [{ href: routeURL({ name: "deputy", slug: activeDeputy.slug }) }],
              [
                DeputyIcon({ iconKey: activeDeputy.iconKey, className: "h-5 w-5" }),
                activeDeputy.index,
                activeDeputy.name,
                activeDeputy.mission,
                ArrowLeft({ className: "h-3.5 w-3.5" }),
                activeDeputy.slug === "scientific" &&
                  cloneBlock(
                    "tpl-home-mobile-arma",
                    [{ href: routeURL({ name: "course", courseId: "c-arma" }) }],
                    [Sparkles({ className: "h-3.5 w-3.5" })],
                  ),
              ],
            ),
        ArchMediaFrame({
          label: "محل تصویر شهید محمدمهدی فدایی / ۳:۴",
          accent: "#E1211C",
          secondary: "#D5BC91",
          className: "h-[250px] w-full sm:h-[300px]",
        }),
        TulipEmblem({ className: "h-4 w-4" }),
        TulipEmblem({ className: "h-3.5 w-3.5" }),
        FADAEI_PROFILE.fullName,
        FADAEI_PROFILE.spotlightIntro,
        FADAEI_PROFILE.spotlightQuote,
        ArrowLeft({ className: "h-4 w-4 transition-transform group-hover:-translate-x-1" }),
        AmbientBrandBackground({}),
        KineticHeading({
          className: "mt-2 text-[1.85rem] font-black sm:text-[2.25rem]",
          underlineWidth: 165,
          children: ["ثبت‌نام‌ها و پرسشنامه‌های فعال"],
        }),
        ArrowLeft({ className: "h-4 w-4 transition-transform group-hover:-translate-x-1" }),
        openForms.map((form, idx) => {
          const dep = deputies.find((d) => d.slug === form.deputySlug);
          const capacityPct =
            form.capacity && form.capacity > 0
              ? Math.min(100, Math.round((form.registeredCount / form.capacity) * 100))
              : null;
          return ScrollReveal({
            key: form.id,
            delay: idx * 0.08,
            className: "h-full",
            children: [
              Tilt3DCard({
                maxTilt: 5,
                borderBeam: true,
                className: "group h-full rounded-2xl",
                children: [
                  cloneBlock(
                    "tpl-home-form",
                    [{ href: routeURL({ name: "forms", formId: form.id }) }],
                    [
                      form.kind === "survey" ? "پرسشنامه" : "ثبت‌نام",
                      form.title,
                      dep?.shortName,
                      formatDeadlineCountdown(form.deadlineISO),
                      capacityPct !== null &&
                        cloneBlock(
                          "tpl-home-capacity",
                          [{ capacity: capacityPct }],
                          [toPersianDigits(capacityPct)],
                        ),
                      form.kind === "survey" ? "شروع پرسشنامه" : "ورود به ثبت‌نام",
                      ArrowLeft({ className: "h-4 w-4 transition-transform group-hover:-translate-x-1.5" }),
                    ],
                  ),
                ],
              }),
            ],
          });
        }),
      ],
    );
  }

  let current = 0,
    target = 0,
    frame = 0,
    range = 1,
    mx = 0.5,
    my = 0.5,
    tx = 0.5,
    ty = 0.5;
  const root = document.documentElement;
  const clamp = (n) => Math.min(1, Math.max(0, n));
  let stage, hero;
  function paint() {
    const p = current;
    root.style.setProperty("--intro-p", p);
    root.style.setProperty("--mx", mx);
    root.style.setProperty("--my", my);
    document.body.classList.toggle("opening", p < 0.75);
    document.body.classList.toggle("expanded", p === 1);
    document.body.classList.toggle("entered", p > 0.5);
    byId("header").inert = byId("dock").inert = p < 0.75;
    stage.querySelector(".intro-face").inert = stage.querySelector(".mini").inert = p > 0.5;
    hero.inert = p <= 0.5;
  }
  function tick() {
    current += (target - current) * 0.12;
    mx += (tx - mx) * 0.1;
    my += (ty - my) * 0.1;
    if (Math.abs(target - current) < 0.001) current = target;
    if (Math.abs(tx - mx) < 0.001) mx = tx;
    if (Math.abs(ty - my) < 0.001) my = ty;
    paint();
    frame = current !== target || mx !== tx || my !== ty ? requestAnimationFrame(tick) : 0;
  }
  function schedule() {
    if (reduced.matches) {
      current = target;
      paint();
      return;
    }
    if (!frame) frame = requestAnimationFrame(tick);
  }
  function scrollStage() {
    target = clamp((scrollY - stage.offsetTop) / range);
    if (scrollY >= range + innerHeight * 0.45) current = 1;
    schedule();
  }
  function measure() {
    const height = stage.firstElementChild.offsetHeight;
    root.style.setProperty("--page-w", stage.clientWidth + "px");
    range = Math.max(1, stage.offsetHeight - height);
    root.style.setProperty("--extra", hero.offsetHeight - height + "px");
    scrollStage();
  }
  function enter() {
    window.scrollTo({ top: range + stage.offsetTop, behavior: reduced.matches ? "instant" : "smooth" });
  }
  function prepareHome() {
    stage = byId("home-intro-stage");
    hero = byId("home-hero");
    paint();
    const phrase = hero.querySelector(".phrase");
    if (phrase) phrase.rolling = true;
  }
  mount("page", () => HomeView({ ...store, onNavigate, onSelectArticle: showArticle }), prepareHome);
  measure();
  new ResizeObserver(measure).observe(hero);
  addEventListener("resize", measure, { passive: true });
  addEventListener("scroll", scrollStage, { passive: true });
  stage.addEventListener("click", (event) => {
    if (event.target.closest("[data-enter]")) enter();
  });
  stage.addEventListener(
    "pointermove",
    (e) => {
      if (!fine.matches || e.pointerType === "touch" || reduced.matches || current === 1 || innerWidth < 1024)
        return;
      tx = clamp(e.clientX / innerWidth);
      ty = clamp(e.clientY / innerHeight);
      schedule();
    },
    { passive: true },
  );
  stage.addEventListener("pointerleave", () => {
    tx = ty = 0.5;
    schedule();
  });
  const title = byId("opening-title");
  let lastSweep = -1000;
  function shimmer() {
    if (performance.now() - lastSweep < 400) return;
    lastSweep = performance.now();
    title.classList.remove("is-shimmering");
    void title.offsetWidth;
    title.classList.add("is-shimmering");
  }
  for (const ev of ["mouseenter", "click", "touchstart"])
    title.addEventListener(ev, shimmer, { passive: true });
  title.addEventListener("animationend", () => title.classList.remove("is-shimmering"));
  document.addEventListener("click", (event) => {
    const link = event.target.closest('a[href="index.html#home-hero"]');
    if (link) {
      event.preventDefault();
      enter();
    }
  });
  function restoreHome() {
    if (location.hash === "#home-hero") {
      current = target = 1;
      paint();
      window.scrollTo({ top: range, behavior: "instant" });
    }
  }
  if (location.hash === "#home-hero" || location.hash === "#deputies-showcase") {
    current = target = 1;
    paint();
  }
  addEventListener("load", restoreHome);
  addEventListener("hashchange", restoreHome);
  new IntersectionObserver(
    (entries) => {
      for (const item of entries) change("dock", "homeSection")(item.isIntersecting ? "deputies" : "home");
    },
    { rootMargin: "-28% 0px -38% 0px" },
  ).observe(byId("deputies-showcase"));
  let phraseIndex = 0;
  setInterval(() => {
    if (document.hidden || reduced.matches || scrollY > stage.offsetHeight + hero.offsetHeight) return;
    const text = hero.querySelector(".phrase span");
    phraseIndex = (phraseIndex + 1) % HERO_PHRASES.length;
    text.classList.remove("flip-phrase");
    void text.offsetWidth;
    text.textContent = HERO_PHRASES[phraseIndex];
    text.classList.add("flip-phrase");
  }, 3000);
  setInterval(() => {
    const count = store.news.filter((item) => item.urgent).length;
    if (count > 1 && !state.page.urgentPaused && !reduced.matches && !document.hidden)
      change("page", "urgentIdx")((i) => (i + 1) % count);
  }, 5200);
  for (const el of document.querySelectorAll("[data-tilt],[data-magnet]")) {
    const tilt = Number(el.dataset.tilt),
      strength = Number(el.dataset.magnet);
    el.addEventListener("pointermove", (e) => {
      if (reduced.matches || !fine.matches || e.pointerType === "touch") return;
      const box = el.getBoundingClientRect();
      const x = (e.clientX - box.left) / box.width,
        y = (e.clientY - box.top) / box.height;
      if (tilt) {
        el.style.setProperty("--rx", (1 - y * 2) * tilt + "deg");
        el.style.setProperty("--ry", (x * 2 - 1) * tilt + "deg");
        el.style.setProperty("--gx", 100 * x + "%");
        el.style.setProperty("--gy", 100 * y + "%");
      } else {
        el.style.setProperty("--dx", (x - 0.5) * box.width * strength + "px");
        el.style.setProperty("--dy", (y - 0.5) * box.height * strength + "px");
      }
    });
    el.addEventListener("pointerleave", () => {
      for (const prop of ["--rx", "--ry", "--dx", "--dy", "--gx", "--gy"]) el.style.removeProperty(prop);
    });
  }
})();
