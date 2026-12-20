function HorizontalNavbar({
  route,
  deputies,
  openFormsCount,
  onNavigate,
  onOpenSearch,
  onReplayCurtain,
  hidden = false,
}) {
  const scrolled = initial("header", "scrolled", false);
  const setScrolled = change("header", "scrolled");
  const megaOpen = initial("header", "megaOpen", false);
  const setMegaOpen = change("header", "megaOpen");
  const mobileOpen = initial("header", "mobileOpen", false);
  const setMobileOpen = change("header", "mobileOpen");
  const navGo = (next) => {
    setMegaOpen(false);
    setMobileOpen(false);
    onNavigate(next);
  };
  return cloneBlock(
    "horizontal-navbar-9",
    [
      {
        class: `fixed top-0 inset-x-0 z-40 w-full bg-[#0B0E18]/55 backdrop-blur-2xl border-b border-white/15 shadow-[0_14px_38px_-18px_rgba(0,0,0,0.65)] transition-all duration-500 ${scrolled ? "lg:py-2.5" : "lg:py-3.5"} ${hidden ? "opacity-0 -translate-y-4 pointer-events-none" : "opacity-100 translate-y-0"}`,
      },
      { href: routeURL({ name: "home" }) },
      {
        class: `relative px-3.5 py-2 text-[13.5px] font-medium whitespace-nowrap shrink-0 transition-colors ${route.name === "home" ? "text-white font-bold" : "text-slate-300 hover:text-white"}`,
        href: routeURL({ name: "home" }),
      },
      {
        class: `relative px-3.5 py-2 text-[13.5px] font-medium whitespace-nowrap shrink-0 transition-colors ${route.name === "news" ? "text-white font-bold" : "text-slate-300 hover:text-white"}`,
        href: routeURL({ name: "news" }),
      },
      {
        "aria-expanded": megaOpen,
        onClick: () => setMegaOpen((v) => !v),
        class: `relative inline-flex items-center gap-1.5 px-3.5 py-2 text-[13.5px] font-medium whitespace-nowrap shrink-0 transition-colors ${route.name === "deputy" || route.name === "course" || route.name === "congress" || route.name === "fadaei" ? "text-white font-bold" : "text-slate-300 hover:text-white"}`,
      },
      {
        class: `kinetic-sheen-btn mr-1 inline-flex items-center gap-2 rounded-full border px-4 py-1.5 text-[13px] font-bold backdrop-blur-xl whitespace-nowrap shrink-0 transition-all ${route.name === "forms" ? "border-[#34D399]/70 bg-[#236535]/75 text-white shadow-[0_0_20px_rgba(52,211,153,0.28)]" : "border-white/20 bg-white/[0.07] text-[#6EE7B7] hover:border-[#34D399]/60 hover:bg-[#236535]/70 hover:text-white"}`,
        href: routeURL({ name: "forms" }),
      },
      { onClick: onOpenSearch },
      { href: routeURL({ name: "admin" }) },
      {
        onClick: () => setMobileOpen((v) => !v),
        "aria-label": mobileOpen ? "بستن منو" : "باز کردن منو",
        "aria-expanded": mobileOpen,
      },
    ],
    [
      BrandLogo({
        className: "h-full w-auto object-contain transition-transform duration-200 group-hover:scale-[1.04]",
      }),
      route.name === "home" && cloneBlock("horizontal-navbar-1"),
      route.name === "news" && cloneBlock("horizontal-navbar-2"),
      ChevronDown({
        className: `h-3.5 w-3.5 transition-transform duration-200 ${megaOpen ? "rotate-180" : ""}`,
      }),
      (route.name === "deputy" ||
        route.name === "course" ||
        route.name === "congress" ||
        route.name === "fadaei") &&
        cloneBlock("horizontal-navbar-3"),
      [
        megaOpen &&
          cloneBlock(
            "horizontal-navbar-5",
            [{ href: routeURL({ name: "congress", tab: "martyrs" }) }],
            [
              deputies.map((dep) =>
                cloneBlock(
                  "horizontal-navbar-4",
                  [
                    { identity: dep.id, href: routeURL({ name: "deputy", slug: dep.slug }) },
                    { accent: dep.accentColor },
                  ],
                  [
                    DeputyIcon({ iconKey: dep.iconKey, className: "h-4 w-4" }),
                    dep.index,
                    dep.shortName,
                    dep.mission,
                  ],
                ),
              ),
              TulipEmblem({ className: "h-4.5 w-4.5" }),
            ],
          ),
      ],
      toPersianDigits(openFormsCount),
      SocialIconLinks({ variant: "dark", className: "hidden xl:flex pl-2 border-l border-white/15" }),
      onReplayCurtain &&
        cloneBlock(
          "horizontal-navbar-6",
          [{ onClick: onReplayCurtain }],
          [Sparkles({ className: "h-4 w-4" })],
        ),
      Search({ className: "h-4 w-4" }),
      ShieldCheck({ className: "h-3.5 w-3.5" }),
      mobileOpen ? X({ className: "h-4 w-4" }) : Menu({ className: "h-4 w-4" }),
      [
        mobileOpen &&
          cloneBlock(
            "horizontal-navbar-8",
            [
              { href: routeURL({ name: "home" }) },
              { href: routeURL({ name: "news" }) },
              { href: routeURL({ name: "forms" }) },
              { href: routeURL({ name: "admin" }) },
              { href: routeURL({ name: "congress", tab: "martyrs" }) },
              { href: routeURL({ name: "fadaei" }) },
            ],
            [
              toPersianDigits(openFormsCount),
              deputies.map((dep) =>
                cloneBlock(
                  "horizontal-navbar-7",
                  [{ identity: dep.id, href: routeURL({ name: "deputy", slug: dep.slug }) }],
                  [DeputyIcon({ iconKey: dep.iconKey, className: "h-3.5 w-3.5 shrink-0" }), dep.shortName],
                ),
              ),
              TulipEmblem({ className: "h-3.5 w-3.5 shrink-0 text-[#F87171]" }),
              TulipEmblem({ className: "h-3.5 w-3.5 shrink-0 text-[#D5BC91]" }),
              SocialIconLinks({ variant: "dark", showLabels: true }),
            ],
          ),
      ],
    ],
  );
}

function VerticalQuickRail({ route, openFormsCount, searchOpen = false, onQuickNavigate, hidden = false }) {
  const percent = 0;
  const showScrollTop = initial("dock", "showScrollTop", false);
  const setShowScrollTop = change("dock", "showScrollTop");
  const homeSection = initial("dock", "homeSection", "home");
  const setHomeSection = change("dock", "homeSection");
  const clickedHighlight = initial("dock", "clickedHighlight", null);
  const setClickedHighlight = change("dock", "clickedHighlight");
  const activeId = (() => {
    if (searchOpen) return "search";
    if (clickedHighlight && clickedHighlight !== "search") return clickedHighlight;
    if (route.name === "news") return "news";
    if (
      route.name === "deputy" ||
      route.name === "course" ||
      route.name === "congress" ||
      route.name === "fadaei"
    ) {
      return "deputies";
    }
    if (route.name === "forms") return "forms";
    if (route.name === "admin") return "admin";
    return homeSection;
  })();
  const handlePress = onQuickNavigate;
  const circumference = 2 * Math.PI * 19;
  const strokeDashoffset = circumference * (1 - percent);
  const topBtnVisible = showScrollTop && !hidden;
  const items = [
    { id: "home", label: "خانه", shortLabel: "خانه", icon: Home },
    { id: "news", label: "اخبار و اطلاعیه‌ها", shortLabel: "اخبار", icon: Newspaper },
    { id: "deputies", label: "معاونت‌ها و کنگره", shortLabel: "معاونت‌ها", icon: Layers },
    {
      id: "forms",
      label: "ثبت‌نام و پرسشنامه‌ها",
      shortLabel: "ثبت‌نام",
      icon: ClipboardCheck,
      badge: openFormsCount,
    },
    { id: "search", label: "جستجو", shortLabel: "جستجو", icon: Search },
    { id: "admin", label: "پنل مدیریت", shortLabel: "مدیریت", icon: ShieldCheck },
  ];
  return [
    cloneBlock(
      "vertical-quick-rail-1",
      [
        {
          onClick: () => window.scrollTo({ top: 0, behavior: "smooth" }),
          class: `group fixed bottom-6 left-6 z-50 hidden h-11 w-11 items-center justify-center rounded-full border border-white/25 bg-[#0B0E18]/35 text-white/90 shadow-[0_8px_28px_rgba(0,0,0,0.28),inset_0_1px_1px_rgba(255,255,255,0.45)] backdrop-blur-2xl transition-all duration-300 hover:-translate-y-0.5 hover:border-white/50 hover:bg-white/20 hover:text-white lg:flex ${topBtnVisible ? "pointer-events-auto scale-100 opacity-100" : "pointer-events-none scale-90 opacity-0"}`,
        },
        { "stroke-dasharray": circumference, "stroke-dashoffset": strokeDashoffset },
      ],
      [
        ArrowUp({
          className: "relative z-10 h-4 w-4 transition-transform duration-200 group-hover:-translate-y-0.5",
        }),
      ],
    ),
    cloneBlock(
      "vertical-quick-rail-5",
      [
        {
          class: `fixed bottom-3 inset-x-3 z-50 flex h-14 items-center justify-around gap-0.5 rounded-2xl border border-white/20 bg-[#0B0E18]/55 px-1.5 shadow-[0_12px_36px_rgba(0,0,0,0.58),inset_0_1px_1px_rgba(255,255,255,0.18)] backdrop-blur-2xl transition-all duration-500 lg:hidden ${hidden ? "opacity-0 translate-y-6 pointer-events-none" : "opacity-100 translate-y-0"}`,
        },
      ],
      [
        items.map((item) => {
          const Icon = item.icon;
          const active = activeId === item.id;
          return cloneBlock(
            "vertical-quick-rail-4",
            [
              {
                identity: `m-${item.id}`,
                "data-nav": item.id,
                onClick: () => handlePress(item.id),
                "aria-current": active ? "page" : void 0,
                class: `relative flex h-11 min-w-0 flex-1 flex-col items-center justify-center gap-0.5 rounded-xl border border-transparent px-1 text-[10px] font-semibold transition-colors ${active ? "text-white" : "text-slate-300 hover:bg-white/10 hover:text-white"}`,
              },
            ],
            [
              active && cloneBlock("vertical-quick-rail-2"),
              Icon({ className: "h-4 w-4" }),
              typeof item.badge === "number" &&
                item.badge > 0 &&
                cloneBlock("vertical-quick-rail-3", [], [toPersianDigits(item.badge)]),
              item.shortLabel,
            ],
          );
        }),
      ],
    ),
  ];
}

function quickURL(target) {
  return routeURL(target === "deputies" ? { name: "home", section: "deputies-showcase" } : { name: target });
}
function quickNavigate(target) {
  if (target === "search") showSearch();
  else location.assign(quickURL(target));
}
function closeMenus() {
  change("header", "megaOpen")(false);
  change("header", "mobileOpen")(false);
}
function replay() {
  if (route.name === "home") moveToTop();
  else location.assign("index.html");
}
mount("header", () =>
  HorizontalNavbar({
    route,
    deputies: store.deputies,
    openFormsCount: openFormCount(),
    onNavigate,
    onOpenSearch: () => {
      closeMenus();
      showSearch();
    },
    onReplayCurtain: replay,
  }),
);
mount(
  "dock",
  () =>
    VerticalQuickRail({ route, openFormsCount: openFormCount(), searchOpen, onQuickNavigate: quickNavigate }),
  updateProgress,
);
document.addEventListener("pointerdown", (e) => {
  if (!e.target.closest("[data-mega]")) change("header", "megaOpen")(false);
});
document.addEventListener("keydown", (event) => {
  if (event.key === "Escape") closeMenus();
});
document.addEventListener("click", (event) => {
  if (event.target.closest("#header a")) closeMenus();
});
function updateProgress() {
  const progress = Math.max(
    0,
    Math.min(1, scrollY / Math.max(1, document.documentElement.scrollHeight - innerHeight)),
  );
  document.documentElement.style.setProperty("--scroll", progress);
  document
    .querySelector("#dock [stroke-dashoffset]")
    ?.setAttribute("stroke-dashoffset", 2 * Math.PI * 19 * (1 - progress));
}
function trackPage() {
  change("header", "scrolled")(scrollY > 36);
  change("dock", "showScrollTop")(scrollY > 240);
  updateProgress();
}
addEventListener("scroll", trackPage, { passive: true });
addEventListener("resize", trackPage, { passive: true });
trackPage();
